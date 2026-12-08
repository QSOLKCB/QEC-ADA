"""QADA-508: bounded hostile witnesses; no remote submission or donor execution."""
import argparse
import cmath
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import re
import struct
import subprocess
import tempfile
from collections import Counter
import qada500_audit as archive
import qada501_verify as algebra
import qada502_verify as oracle
import qada503_verify as nexus
import qada504_verify as seal
import qada505_verify as acoustic
import qada506_verify as info
import qada507_verify as adaptive
import qada508_mutate as compiled

ROOT=Path(__file__).resolve().parents[1]
ARCHIVE=archive.ARCHIVE
BASE="2addbe33546e5f8a7223b338c85e828721b984e5"
TREE="9b2c68b1512399ff36425606efd046c055c7b5af"
TOL=1e-12
PIN={"commit":"13d0b4330e949d3c8841607d3f2eb250cf7f6dea","tree":"f215a3591b3875c34c9dfa0742612e1acd782a2f","files":{
    "LICENSE":"d0a1fa1482eea82e19510e7920cbe3a03e41f691",
    "challenges/FUNCTIONAL-GRAPH-001/README.md":"86ca8304f62775fb0206915821e824e668b37532"}}
def require(ok,msg):
    if not ok: raise ValueError(msg)

def digest(data): return hashlib.sha256(data).hexdigest()

def reject(name,fn):
    try: fn()
    except ValueError as exc: return {"id":name,"status":"KILLED","reason":str(exc)}
    raise RuntimeError("SURVIVED: "+name)

def protected():
    # Compare every baseline blob, including raw evidence. Only roadmap prose
    # is intentionally changed by this milestone. No replacement-object lookup.
    require(archive.git(ROOT,"rev-parse",BASE+"^{tree}").decode().strip()==TREE,"baseline tree")
    raw=archive.git(ROOT,"ls-tree","-r","-z",BASE)
    count=0
    for entry in raw.split(b"\0"):
        if not entry: continue
        meta,name=entry.split(b"\t",1)
        mode,kind,sha=meta.decode().split()
        path=name.decode("utf-8")
        if path=="ROADMAP-V5.md": continue
        require(kind=="blob" and mode in ("100644","100755"),"unsupported baseline entry")
        p=ROOT/path
        require(p.is_file() and not p.is_symlink(),"missing protected file: "+path)
        data=p.read_bytes()
        require(hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest()==sha,"protected drift: "+path)
        count+=1
    return count

# Strict *bounded subset* interpreter; never eval or compile supplied text.
def eye(n): return [[complex(i==j) for j in range(n)] for i in range(n)]
def multiply(a,b):
    return [[sum(x*y for x,y in zip(row,col)) for col in zip(*b)] for row in a]
def residual(a,b):
    require(len(a)==len(b) and len(a)>0 and all(len(r)==len(a) for r in a+b),"matrix shape")
    p=sum(x.conjugate()*y for r,s in zip(b,a) for x,y in zip(r,s))/len(a)
    require(abs(p)>TOL,"no common global phase")
    p/=abs(p)
    return max(abs(x-p*y) for r,s in zip(a,b) for x,y in zip(r,s))
def unitary(a):
    n=len(a)
    require(n>0 and all(len(r)==n for r in a),"matrix shape")
    require(all(math.isfinite(z.real) and math.isfinite(z.imag) for r in a for z in r),"nonfinite matrix")
    adj=[list(r) for r in zip(*[[z.conjugate() for z in r] for r in a])]
    u=multiply(adj,a)
    require(max(abs(u[i][j]-(i==j)) for i in range(n) for j in range(n))<TOL,"nonunitary")
def same(a,b):
    unitary(a);unitary(b)
    require(residual(a,b)<TOL,"whole-unitary mismatch")

ARITY={"x":1,"h":1,"s":1,"sdg":1,"rx":1,"ry":1,"rz":1,"cx":2,"cz":2,"cp":2,"ccx":3}
ANGLES={"pi/3":math.pi/3,"-pi/3":-math.pi/3,"pi/2":math.pi/2,"-pi/2":-math.pi/2}
def gate(n,name,qs,angle=None):
    require(name in ARITY and len(qs)==ARITY[name] and len(set(qs))==len(qs)
            and all(type(q) is int and 0<=q<n for q in qs),"gate operands")
    require((angle is not None)==(name in ("rx","ry","rz","cp")),"gate angle")
    if angle is not None:require(math.isfinite(angle),"nonfinite angle")
    size=1<<n
    out=[[0j]*size for _ in range(size)]
    if name in ("cx","ccx","cz","cp"):
        for j in range(size):
            active=all(j>>q&1 for q in qs[:-1])
            if name in ("cx","ccx"): out[j^(1<<qs[-1]) if active else j][j]=1
            else: out[j][j]=cmath.exp(1j*(math.pi if name=="cz" else angle)) if active and j>>qs[-1]&1 else 1
    else:
        if name=="x": m=((0,1),(1,0))
        elif name=="h":m=((2**-.5,2**-.5),(2**-.5,-2**-.5))
        elif name in ("s","sdg"):m=((1,0),(0,1j if name=="s" else -1j))
        else:
            c,d=math.cos(angle/2),math.sin(angle/2)
            m={"rx":((c,-1j*d),(-1j*d,c)),"ry":((c,-d),(d,c)),
               "rz":((cmath.exp(-1j*angle/2),0),(0,cmath.exp(1j*angle/2)))}[name]
        q=qs[0]
        for j in range(size):
            for k in range(2):out[(j&~(1<<q))|(k<<q)][j]=m[k][j>>q&1]
    return out

def execute(n,ops):
    u=eye(1<<n)
    for name,qs,a in ops:u=multiply(gate(n,name,qs,a),u)
    unitary(u)
    return u

def qasm(data):
    require(len(data)<=8192,"QASM bound")
    lines=[s.strip() for s in data.splitlines() if s.strip()]
    require(lines[:2]==["OPENQASM 3.0;",'include "stdgates.inc";'],"QASM header")
    require(len(lines)>=6,"QASM incomplete")
    m=re.fullmatch(r"qubit\[([23])\] q;",lines[2])
    require(m is not None,"QASM qubit declaration")
    n=int(m[1]);require(lines[3]==f"bit[{n}] c;","QASM result declaration")
    ops=[];measured=[]
    for line in lines[4:]:
        m=re.fullmatch(r"c\[([0-2])\] = measure q\[([0-2])\];",line)
        if m:
            c,q=map(int,m.groups())
            require(c==q and c==len(measured) and c<n,"QASM measurement binding")
            measured.append(c);continue
        require(not measured,"QASM unitary after measurement")
        m=re.fullmatch(r"([a-z]+)(?:\(([-a-z0-9/]+)\))? (q\[[0-2]\](?:, q\[[0-2]\]){0,2});",line)
        require(m is not None,"QASM syntax")
        name,a,operands=m.groups()
        require(a is None or a in ANGLES,"QASM unsupported angle")
        qs=tuple(map(int,re.findall(r"\[([0-2])\]",operands)))
        a=ANGLES[a] if a is not None else None
        gate(n,name,qs,a);ops.append((name,qs,a))
    require(measured==list(range(n)) and 0<len(ops)<=64,"QASM incomplete corpus")
    return n,ops

def qir(data):
    # Precisely the archived static base-profile grammar, not a general LLVM parser.
    require(len(data)<=32768,"QIR bound")
    lines=[s.strip() for s in data.splitlines() if s.strip()]
    require(len(lines)>10,"QIR incomplete")
    m=re.fullmatch(r"; ModuleID = '([a-z0-9-]+)'",lines[0])
    require(m is not None,"QIR module")
    name=m[1]
    require(lines[1:7]==[f'source_filename = "{name}"',"%Qubit = type opaque","%Result = type opaque",
                       f"define void @{name}() #0 {{","entry:","call void @__quantum__rt__initialize(i8* null)"],"QIR entry")
    def ptr(token,kind):
        m=re.fullmatch(r"%"+kind+r"\* (?:null|inttoptr \(i64 ([12]) to %"+kind+r"\*\))",token)
        require(m is not None,"QIR pointer")
        return int(m[1] or 0)
    ops=[];measured=[];outputs=[]
    end=None
    for i,line in enumerate(lines[7:],7):
        if line=="ret void":
            end=i;break
        m=re.fullmatch(r"call void @__quantum__qis__([a-z]+)__body\((.*)\)",line)
        if m:
            name,args=m.groups();args=args.split(", ")
            require(not outputs,"QIR gate after output")
            if name=="mz":
                require(len(args)==2,"QIR measurement arity")
                q,r=ptr(args[0],"Qubit"),ptr(args[1],"Result")
                require(q==r==len(measured),"QIR measurement binding")
                measured.append(q);continue
            require(not measured,"QIR gate after measurement")
            name="cx" if name=="cnot" else name
            require(name in ("h","cz","rx","rz","cx","ccx","s"),"QIR unsupported gate")
            a=None
            if name in ("rx","rz"):
                require(args and re.fullmatch(r"double 0x[0-9A-F]{16}",args[0]),"QIR angle encoding")
                a=struct.unpack(">d",bytes.fromhex(args.pop(0)[9:]))[0]
            qs=tuple(ptr(x,"Qubit") for x in args)
            gate(3,name,qs,a);ops.append((name,qs,a));continue
        m=re.fullmatch(r"call void @__quantum__rt__result_record_output\((.*), i8\* null\)",line)
        require(m is not None and measured==[0,1,2],"QIR unexpected instruction")
        r=ptr(m[1],"Result");require(r==len(outputs),"QIR result order");outputs.append(r)
    require(end is not None and measured==outputs==[0,1,2] and len(ops)==45,"QIR body inventory")
    # No extra definitions, branches, attributes, or dynamic allocation.
    suffix=[
      "}", "declare void @__quantum__rt__initialize(i8*)",
      "declare void @__quantum__qis__h__body(%Qubit*)",
      "declare void @__quantum__qis__cz__body(%Qubit*, %Qubit*)",
      "declare void @__quantum__qis__rz__body(double, %Qubit*)",
      "declare void @__quantum__qis__rx__body(double, %Qubit*)",
      "declare void @__quantum__qis__cnot__body(%Qubit*, %Qubit*)",
      "declare void @__quantum__qis__ccx__body(%Qubit*, %Qubit*, %Qubit*)",
      "declare void @__quantum__qis__s__body(%Qubit*)",
      "declare void @__quantum__qis__mz__body(%Qubit*, %Result* writeonly) #1",
      "declare void @__quantum__rt__result_record_output(%Result*, i8*)",
      'attributes #0 = { "entry_point" "output_labeling_schema" "qir_profiles"="base" "required_num_qubits"="3" "required_num_results"="3" }',
      'attributes #1 = { "irreversible" }',
      "!llvm.module.flags = !{!0, !1, !2, !3}",
      '!0 = !{i32 1, !"qir_major_version", i32 1}',
      '!1 = !{i32 7, !"qir_minor_version", i32 0}',
      '!2 = !{i32 1, !"dynamic_qubit_management", i1 false}',
      '!3 = !{i32 1, !"dynamic_result_management", i1 false}']
    require(lines[end+1:]==suffix,"QIR declarations/profile")
    return 3,ops

def expected_circuit(i):
    if i==1:
        a=[[0j]*4 for _ in range(4)]
        for j in range(4):a[(j+1)%4][j]=1
        return a
    if i in (2,3): return eye(4)
    if i==4:return eye(8)
    return gate(3,"x",(2,))

def cptp(ks):
    require(bool(ks),"empty channel")
    n=len(ks[0][0]);m=len(ks[0])
    require(n>0 and m>0 and all(len(k)==m and all(len(r)==n for r in k) for k in ks),"Kraus shape")
    require(all(math.isfinite(z.real) and math.isfinite(z.imag) for k in ks for r in k for z in r),"Kraus nonfinite")
    err=max(abs(sum(k[r][i].conjugate()*k[r][j] for k in ks for r in range(m))-(i==j))
            for i in range(n) for j in range(n))
    require(err<TOL,"Kraus completeness")
    return err

def circuit_audit():
    killed=[]; positives=[]
    qasm_text=[]
    for i in range(1,6):
        p=ARCHIVE/"circuits"/f"QTIP-QBRAID-{i:03}.qasm"
        data=p.read_text();qasm_text.append(data)
        n,ops=qasm(data);u=execute(n,ops)
        same(u,expected_circuit(i))
        positives.append({"circuit":i,"source_sha256":digest(p.read_bytes()),"qubits":n,"gates":len(ops),
                          "expected_basis":max(range(1<<n),key=lambda j:abs(u[j][0]))})
    data=(ARCHIVE/"raw"/"executed.json").read_text()
    n,ops=qir(data);u=execute(n,ops)
    n5,ops5=qasm(qasm_text[4]);v=execute(n5,ops5)
    same(u,v)
    # A whole common phase is allowed; a controlled branch phase is not.
    same([[1j*z for z in row] for row in v],v)
    changed=copy.deepcopy(v)
    for r in range(8):
        for c in range(4,8):changed[r][c]*=1j
    killed.append(reject("controlled_branch_phase",lambda:same(changed,v)))
    # Same zero-state counts but wrong unitary on other input states.
    changed=copy.deepcopy(v)
    for r in range(8):changed[r][1]*=-1
    require([abs(r[0])**2 for r in changed]==[abs(r[0])**2 for r in v],"counts-only witness")
    killed.append(reject("counts_only_equivalence",lambda:same(changed,v)))
    for name,source,ref in [
        ("qasm_phase_sign",qasm_text[3].replace("cp(-pi/2)","cp(pi/2)",1),expected_circuit(4)),
        ("qasm_inverse_order",qasm_text[0].replace("cx q[0], q[1];\nx q[0];","x q[0];\ncx q[0], q[1];"),expected_circuit(1)),
        ("qasm_endianness",qasm_text[0].replace("cx q[0], q[1];","cx q[1], q[0];").replace("x q[0];","x q[1];"),expected_circuit(1)),
    ]:
        killed.append(reject(name,lambda source=source,ref=ref:same(execute(*qasm(source)),ref)))
    for name,source in [
        ("qasm_unknown_gate",qasm_text[0].replace("x q[0];","evil q[0];")),
        ("qasm_alias_operand",qasm_text[0].replace("cx q[0], q[1]","cx q[0], q[0]")),
        ("qasm_missing_measure",qasm_text[0].replace("c[1] = measure q[1];","")),
        ("qasm_after_measure",qasm_text[0]+"x q[0];\n"),
        ("qasm_wrong_result",qasm_text[0].replace("c[1] = measure q[1]","c[1] = measure q[0]")),
        ("qasm_extra_instruction",qasm_text[0].replace("x q[0];","x q[0];\nreset q[0];")),
    ]:killed.append(reject(name,lambda source=source:qasm(source)))
    for name,source in [
        ("qir_unknown_instruction",data.replace("  ret void","  br label %entry\n  ret void")),
        ("qir_bad_qubit",data.replace("i64 2 to %Qubit*","i64 3 to %Qubit*",1)),
        ("qir_nonfinite_angle",data.replace("0xBFE921FB54442D18","0x7FF8000000000000",1)),
        ("qir_missing_gate",data.replace("  call void @__quantum__qis__s__body(%Qubit* inttoptr (i64 2 to %Qubit*))\n","",1)),
        ("qir_bad_result",data.replace("%Result* inttoptr (i64 2 to %Result*)","%Result* null",1)),
        ("qir_wrong_profile",data.replace('"required_num_qubits"="3"','"required_num_qubits"="2"')),
        ("qir_extra_definition",data+"\ndefine void @extra() { ret void }\n"),
    ]:killed.append(reject(name,lambda source=source:qir(source)))
    bad=data.replace("0xBFE921FB54442D18","0x3FE921FB54442D18",1)
    killed.append(reject("qir_phase_sign",lambda:same(execute(*qir(bad)),v)))
    return {"circuits":positives,"qir_gates":len(ops),"qir_source_sha256":digest((ARCHIVE/"raw"/"executed.json").read_bytes()),
            "qir_whole_unitary":"PASS","global_phase_control":"PASS","mutations":killed}

def algebra_audit():
    rows=list(algebra.expected_rows())
    require(len(rows)==13673,"algebra inventory")
    expected="".join(" ".join(map(str,r))+"\n" for r in rows)
    def compare(x):require(x==expected,"algebra transcript mismatch")
    compare(expected)
    killed=[]
    for name,predicate,mutate in [
        ("field_ring_substitution",lambda r:r[:4]==("pair","gf4.v1",2,2),lambda r:(*r[:-1],0)),
        ("trace_dual_mapping",lambda r:r[0]=="map" and r[2]==2,lambda r:(*r[:5],(r[5]+1)%4,*r[6:])),
        ("phase_sign",lambda r:r[0]=="act" and r[1]=="z4.v1" and r[-2]==1,lambda r:(*r[:-2],3,r[-1])),
        ("packed_endianness",lambda r:r[:3]==("lane","gf4.v1",31) and r[3:5]==(1,1),lambda r:(*r[:-1],1)),
    ]:
        idx=next(i for i,r in enumerate(rows) if predicate(r))
        altered=rows.copy();altered[idx]=mutate(rows[idx])
        require(altered!=rows,"unchanged mutant")
        killed.append(reject(name,lambda:compare("".join(" ".join(map(str,r))+"\n" for r in altered))))
    killed.append(reject("incomplete_algebra_corpus",lambda:compare(expected.rsplit("\n",2)[0]+"\n")))
    return expected,killed

def logical_audit():
    words,synd,span,_,table=oracle.model()
    def rank_check(generators):
        require(len(generators)==8,"stabilizer rank count")
        basis={}
        for e in generators:
            for p,b in sorted(basis.items(),reverse=True):
                if e>>p&1:e^=b
            if e:basis[e.bit_length()-1]=e
        require(len(basis)==8,"dependent stabilizers")
    g=[oracle.encode(w)<<shift for shift in (0,10) for w in oracle.WORDS]
    rank_check(g)
    killed=[reject("wrong_stabilizer_rank",lambda:rank_check(g[:-1]+[g[0]]))]
    def correction(e,c):
        require(synd[e&1023]+16*synd[e>>10]==synd[c&1023]+16*synd[c>>10],"wrong syndrome")
        r=e^c
        require((r&1023) in span and (r>>10) in span,"logical residual")
    correction(0,0)
    killed.append(reject("zero_syndrome_logical_X",lambda:correction(0,31)))
    e=next(x for x in table.values() if x)
    correction(e,e)
    killed.append(reject("same_syndrome_wrong_coset",lambda:correction(e,e^31)))
    # CP is guaranteed by explicit finite Kraus representation; TP is checked.
    cptp([eye(4)])
    killed.append(reject("non_CPTP_missing_mass",lambda:cptp([[[z/2 for z in row] for row in eye(4)]])))
    killed.append(reject("non_CPTP_nonfinite",lambda:cptp([[[complex(float("nan"))]]])))
    return killed

def receipt_audit():
    # Complete independently reconstructed observations, not digest-only approval.
    b=next(seal.campaign())
    original=seal.simulate(b)
    def verify(x):
        require(seal.canonical(x)==seal.canonical(seal.simulate(b)),"transport replay mismatch")
    verify(original)
    killed=[]
    for name,change in [
        ("rehashed_payload",lambda x:x["admission"][0]["envelope"].update(syndrome_hex="ff")),
        ("rehashed_route",lambda x:x["allocations"][0].__setitem__(5,0)),
        ("incomplete_transport_corpus",lambda x:x["admission"].pop()),
        ("rehashed_status",lambda x:x["admission"][0].update(status="drop")),
    ]:
        x=copy.deepcopy(original);change(x)
        x["sha256"]=seal.sha({k:v for k,v in x.items() if k!="sha256"})
        killed.append(reject(name,lambda:verify(x)))
    # Full adaptive receipt, reconstructed without native claims; retain negative evidence.
    r=adaptive.report()
    changed=copy.deepcopy(r)
    changed["nexus_rows"][0]["decisions"]["guarded"]=4095
    changed["sha256"]=seal.sha({k:v for k,v in changed.items() if k!="sha256"})
    killed.append(reject("rehashed_adaptive_authority",lambda:adaptive.verify(changed)))
    require(r["nexus_counts"]["history"]["logical_failure"]==312 and r["nexus_counts"]["scalar"]["logical_failure"]==189,"negative finding drift")
    h=info.harmonic_witnesses()
    require(len(h["predecessor_substitutions"])==6,"lost coherent substitution")
    return killed

def run(path,*args,input=None,ok=True):
    p=subprocess.run([str(path.resolve()),*map(str,args)],input=input,capture_output=True,timeout=120)
    require((p.returncode==0) if ok else (p.returncode!=0 and not p.stdout),"native exit contract")
    return p.stdout

def compiler_audit(dirs,expected):
    # Actual executable outputs, not compiler-option labels as proof.
    require(sorted(label for label,_ in dirs)==["O0","O2"],"exact build labels required")
    roots=[root.resolve().parent for _,root in dirs]
    require(roots[0]==roots[1],"build manifest directory mismatch")
    manifest=json.loads((roots[0]/"build.json").read_text())
    transcripts={}
    for label,root in dirs:
        expected_names={"qec_four_state_cli","qec_ququart_oracle_cli","qec_nexus_503_cli",
                        "qec_switch_504_cli","qec_harmonic_505_cli","qec_information_506_cli","qec_adaptive_507_cli"}
        entries=manifest["builds"][label]
        require(set(entries)==expected_names,"build manifest inventory")
        for name,entry in entries.items():
            cmd=entry["command"]
            require(cmd[-2:]==["-cargs:Ada","-"+label] and cmd[:4]==["gprbuild","-f","-p","-P"],"build command identity")
            path=root/name
            require(path.is_file() and not path.is_symlink() and path.stat().st_size==entry["bytes"] and
                    digest(path.read_bytes())==entry["sha256"],"executable identity mismatch")
            log=root/(Path(cmd[4]).stem+".log")
            require(digest(log.read_bytes())==entry["log_sha256"],"build log identity mismatch")
        require(label not in transcripts,"duplicate build label")
        b=lambda name:root/name
        actual=run(b("qec_four_state_cli"),"dump")
        require(actual==expected.encode(),"native algebra parity")
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"census.bin"
            run(b("qec_ququart_oracle_cli"),"census",path)
            raw=path.read_bytes()
            require(len(raw)==5*1048576 and digest(raw)=="55a1b2792b225294e363c31f5447b8cea45eacc1492ce9a3a080c1fa0aefba0b","native census parity")
        trace=run(b("qec_nexus_503_cli"),"trace",2,4,7,0,1)
        want="".join("".join(map(str,r))+"\n" for r in nexus.trace(2,4,7,0,1)).encode()
        require(trace==want,"native inverse parity")
        switch=next(seal.campaign());sw=seal.simulate(switch,b("qec_switch_504_cli"))
        block=acoustic.template(0);pcm=acoustic.run_native(b("qec_harmonic_505_cli"),[block,block[4:]+block[:4]])
        require(pcm==[acoustic.observe(block),acoustic.observe(block[4:]+block[:4])],"native harmonic parity")
        fibre=run(b("qec_information_506_cli"),"audit")
        want_fibre="".join(" ".join(map(str,r))+"\n" for r in info.census_rows()).encode()
        require(fibre==want_fibre,"native information parity")
        policy=[]
        for p in range(2):
            rows=adaptive.native_policy(b("qec_adaptive_507_cli"),p)
            m=adaptive.static(p);_,reps,*_=adaptive.model()
            require(all(rows[s]==((-1,-1) if (c:=adaptive.choose(m,s)) is None else (c,reps[c])) for s in range(256)),"native MAP parity")
            policy.append([[s,*rows[s]] for s in range(256)])
        negatives=[
          ("qec_four_state_cli",("inverse","gf4.v1",0),None),
          ("qec_ququart_oracle_cli",("decode","packed-ququart.v1",256),None),
          ("qec_nexus_503_cli",("trace",3,1,0,0,0),None),
          ("qec_switch_504_cli",(),b"0 0 1 2 16\n0 0 0 0 256 0\n"),
          ("qec_harmonic_505_cli",(),b"16000 16 8 1\n"),
          ("qec_information_506_cli",("query",0,0,1),None),
          ("qec_adaptive_507_cli",("query",0,0,4),None),
        ]
        for name,args,stdin in negatives:run(b(name),*args,input=stdin,ok=False)
        transcripts[label]={"algebra":digest(actual),"census":digest(raw),"nexus":digest(trace),
                            "switching":sw["sha256"],"harmonic":seal.sha(pcm),"information":digest(fibre),
                            "adaptive":seal.sha(policy),"invalid_controls":len(negatives)}
    require(len(dirs)>=2 and len({seal.canonical(v) for v in transcripts.values()})==1,"build output mismatch")
    return transcripts

def report(dirs,donor=None):
    source_count=protected()
    old=archive.archive()
    cir=circuit_audit();expected,al=algebra_audit()
    mutations=cir.pop("mutations")+al+logical_audit()+receipt_audit()
    trace="".join("".join(map(str,r))+"\n" for r in nexus.trace(2,4,7,0,1)).encode()
    mutations+=compiled.run(ROOT,expected.encode(),trace,"55a1b2792b225294e363c31f5447b8cea45eacc1492ce9a3a080c1fa0aefba0b")
    require(len({m["id"] for m in mutations})==len(mutations),"duplicate mutation")
    jobs=json.loads((ARCHIVE/"jobs.json").read_text())["jobs"]
    job_rows=[{"job_id":j["job_id"],"submission":"OWNER_REPORTED_JOB_ID",
      "compile":"UNKNOWN","runtime":j["status"],"counts":"OWNER_TRANSCRIBED" if j["measurement_counts"] is not None else "MISSING",
      "requested_shots":j["requested_shots"],"measurement_counts":j["measurement_counts"]} for j in jobs]
    result={"schema":"qada508.inquisition.v1","status":"PASS","protected_baseline_blobs":source_count,
       "baseline":BASE,"tree":TREE,"compiler_transcripts":compiler_audit(dirs,expected),
       "mutations":mutations,"killed":len(mutations),"survived":0,"circuits":cir,
       "provider_archive":old,"provider_jobs":job_rows,"compiler_artifact_binding":"QIR not proven bound to provider job",
       "donor_objects":archive.verify_row(PIN,donor) if donor else None,"donor_execution":"NOT_RUN",
       "remote_submission":"NOT_RUN","formal_proof":"NOT_RUN","production_promotion":False}
    return {**result,"sha256":seal.sha(result)}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--build",action="append",required=True,help="label=directory of actual native binaries")
    p.add_argument("--donor",type=Path)
    p.add_argument("--verify",type=Path)
    a=p.parse_args()
    dirs=[(label,Path(path)) for label,path in (x.split("=",1) for x in a.build)]
    r=report(dirs,a.donor)
    if a.verify:
        require(a.verify.stat().st_size<=2*1024*1024,"receipt bound")
        def unique(pairs):
            out={}
            for k,v in pairs:
                require(k not in out,"duplicate key");out[k]=v
            return out
        require(seal.canonical(json.loads(a.verify.read_text(),object_pairs_hook=unique))==seal.canonical(r),"inquisition replay mismatch")
        print("PASS: complete inquisition replay")
    else: print(json.dumps(r,sort_keys=True,indent=2,allow_nan=False))
if __name__=="__main__":main()
