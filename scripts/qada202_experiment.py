#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Exact Dixon and bounded perturbation corpus; independently replayable."""
import argparse
from collections import Counter
from contextlib import ExitStack
import hashlib
import itertools
import json
import os
from pathlib import Path
import platform
import subprocess
import tempfile
import time

import qada202_oracle as ref

ROOT = Path(__file__).resolve().parents[1]
BINARY = ROOT / "build/bin/qec_dixon_cli"
PROTOCOL = ROOT / "fixtures/qada202_protocol.json"
PROTOCOL_BLOB = "5c9acbf1fc762c9f9fe86f343fa72f47c2c3ae97"
MIXED_SEED = "qada202-mixed-v1"
SIGNATURE_SEED = "inv-tomo-001-qada202-v1"
CLASSES = ("clean","single","pair","cancel","swap","sign_flip",
           "triple_kernel","random_three","periodic","burst","stale","dense")
PATHS = ("scripts/qada202_oracle.py","scripts/qada202_experiment.py",
         "tests/test_qada202.py","fixtures/qada202_protocol.json",
         "codes/qec_dixon.ads","codes/qec_dixon.adb",
         "codes/qec_dixon_primitives.ads","codes/qec_dixon_primitives.adb",
         "src/qec_dixon_cli.adb","spark/qec_dixon.gpr","qec_ada.gpr",
         ".github/workflows/validate.yml",".github/workflows/proof.yml")
LIMIT = 8_000_000


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(obj):
    return (json.dumps(obj,sort_keys=True,separators=(",",":"),
                       ensure_ascii=True,allow_nan=False)+"\n").encode("ascii")


def draw(*parts):
    return hashlib.sha256(":".join(map(str,parts)).encode("ascii")).digest()


def native(mode, rows=()):
    rows = tuple(rows)
    require(len(rows)<=20_000,"batch limit")
    require(all(type(r) is str and len(r)<=2048 and
                set(r)<=set("0123456789- ") for r in rows),"invalid native input")
    opts = dict(executable=str(BINARY.resolve(strict=True)),cwd=ROOT,
                input="".join(r+"\n" for r in rows).encode("ascii"),
                capture_output=True,check=True,shell=False,timeout=90)
    if mode == "basis":
        p = subprocess.run(["qec_dixon_cli","basis"],**opts)
    elif mode == "assoc":
        p = subprocess.run(["qec_dixon_cli","assoc"],**opts)
    elif mode == "masks":
        p = subprocess.run(["qec_dixon_cli","masks"],**opts)
    elif mode == "transforms":
        p = subprocess.run(["qec_dixon_cli","transforms"],**opts)
    elif mode == "sectors":
        p = subprocess.run(["qec_dixon_cli","sectors"],**opts)
    elif mode == "multiply":
        p = subprocess.run(["qec_dixon_cli","multiply"],**opts)
    elif mode == "signature":
        p = subprocess.run(["qec_dixon_cli","signature"],**opts)
    elif mode == "observe":
        p = subprocess.run(["qec_dixon_cli","observe"],**opts)
    else:
        raise ValueError("unsupported native mode")
    lines = p.stdout.decode("ascii").splitlines()
    if mode == "signature":
        require(all(len(line)==11 and line[5]==" " and
                    set(line[:5]+line[6:])<=set("012") for line in lines),
                "invalid signature output")
    return [tuple(map(int,line.split())) for line in lines]


def compare(mode, expected, rows=()):
    actual = native(mode,rows)
    require(actual == expected,"native/oracle mismatch: "+mode)
    return {"rows":len(actual),"sha256":sha(canonical(actual))}


def signed(i,j):
    k,s = ref.basis_product(i,j)
    return s*(k+1)


def assoc_pair(i,j,k):
    a,s = ref.basis_product(i,j)
    b,t = ref.basis_product(j,k)
    return s*signed(a,k),t*signed(i,b)


def signed_transform(i):
    a,b = divmod(i,32)
    q,o = divmod(b,8)
    sign = (-1)**(a+int(q!=0)+int(o!=0))
    # Sigma is the unique stated signed permutation, tested below.
    si = (0,3,1,2,5,6,4,7)[o]
    return (ref.basis(i,sign),ref.basis(i,(-1)**a),
            ref.basis(i^32,1 if a==0 else -1),ref.basis(i^32),
            ref.basis(i-o+si,-1 if o in (1,2) else 1))


def sparse_text(x):
    return " ".join(map(str,x))


def trits(x):
    return "".join(map(str,x))


def sig_row(x):
    return tuple(int(trits(s)) for s in ref.signatures(x))


def fault_corpus():
    # Four frames per trial. The labels are evaluator metadata only.
    for cls in CLASSES:
        for n in range(100):
            ident = f"{cls}:{n}"
            h = draw(SIGNATURE_SEED,ident,"fault")
            before = [[b%3 for b in
                       draw(SIGNATURE_SEED,ident,f,0)+
                       draw(SIGNATURE_SEED,ident,f,1)]
                      for f in range(4)]
            after = [v[:] for v in before]
            i = h[0]%64
            j = (i+1+h[1]%63)%64
            k = next(x for x in range(64) if x not in (i,j))
            f,d = h[2]%4,1+h[3]%2
            def change(frame,index,delta):
                after[frame][index] = (after[frame][index]+delta)%3
            if cls == "single":
                change(f,i,d)
            elif cls == "pair":
                change(f,i,d)
                change(f,j,1+h[4]%2)
            elif cls == "cancel":
                change(f,i,d)
                change(f,j,3-d)
            elif cls == "swap":
                after[f][i],after[f][j] = after[f][j],after[f][i]
            elif cls == "sign_flip":
                after[f][i] = (-after[f][i])%3
            elif cls == "triple_kernel":
                for z in (0,1,2):
                    change(f,z,d)
            elif cls == "random_three":
                for z in (i,j,k):
                    change(f,z,1+h[(z%24)+5]%2)
            elif cls in ("periodic","burst"):
                for frame in ((0,2) if cls=="periodic" else (1,2,3)):
                    change(frame,i,d)
            elif cls == "stale":
                after[f][i] = before[(f-1)%4][i]
            elif cls == "dense":
                for z in range(64):
                    change(f,z,1+(h[z%32]%2))
            yield ident,cls,before,after


def protocol():
    raw = PROTOCOL.read_bytes()
    blob = hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()
    require(blob == PROTOCOL_BLOB, "preregistered protocol identity mismatch")
    p = json.loads(raw)
    require(p["mixed_products"] == 1024 and p["signature_cases_per_class"] == 100
            and tuple(p["classes"]) == CLASSES and p["seed"] == MIXED_SEED
            and p["signature_seed"] == SIGNATURE_SEED, "protocol mismatch")
    return p


def experiment():
    protocol()
    evidence={}
    evidence["basis"]=compare("basis",[(signed(i,j),) for i,j in
                                      itertools.product(range(64),repeat=2)])
    assoc=[assoc_pair(i,j,k) for i,j,k in itertools.product(range(64),repeat=3)]
    evidence["associators"]=compare("assoc",assoc)
    evidence["nonassociative_triples"]=sum(a!=b for a,b in assoc)
    require(evidence["nonassociative_triples"]>0,"missing nonassociativity")
    evidence["masks"]=compare("masks",[(i,1<<i,1<<(i^32),1,63,1<<i)
                                      for i in range(64)])
    triplet=sum(1<<i for i in range(8,32))
    colour=sum(1<<(8*q+o) for q in range(1,4) for o in (4,5,6))
    require(triplet.bit_count()==24 and colour.bit_count()==9
            and colour&triplet==colour and not triplet&(triplet<<32),
            "mask relation failed")
    evidence["mask_controls"]={"triplet":triplet,"colour":colour,
                               "partner":triplet<<32}
    transforms=[tuple(v) for i in range(64) for v in signed_transform(i)]
    evidence["transforms"]=compare("transforms",transforms)
    # Products of the independently matched signed basis images are checked.
    for i,j in itertools.product(range(64),repeat=2):
        k,s=ref.basis_product(i,j)
        x,y=signed_transform(i),signed_transform(j)
        require(ref.mul(y[0],x[0])==[s*v for v in signed_transform(k)[0]],
                "conjugation order")
        require(ref.mul(x[4],y[4])==[s*v for v in signed_transform(k)[4]],
                "sigma product")
    for i in range(64):
        v=ref.basis(i)
        for _ in range(3):
            v=[sum(a*b for a,b in zip(v,col)) for col in
               zip(*(signed_transform(j)[4] for j in range(64)))]
        require(v==ref.basis(i),"sigma order")
    sectors=[(l,r) for l in (1,-1) for r in (1,-1)]
    matrices=[[ref.project(ref.basis(i),l,r) for i in range(64)] for l,r in sectors]
    evidence["sectors"]=compare("sectors",[tuple(v) for m in matrices for v in m])
    traces=[]
    for a,m in enumerate(matrices):
        traces.append(sum(m[i][i] for i in range(64)))
        for i in range(64):
            require([sum(matrices[s][i][j] for s in range(4)) for j in range(64)]
                    ==ref.basis(i,4),"sector sum")
            for b,(l,r) in enumerate(sectors):
                require(ref.project(m[i],l,r)==
                        ([4*v for v in m[i]] if a==b else [0]*64),"sector composition")
    require(traces==[32,96,96,32],"scaled projector trace")
    evidence["sector_traces"]=traces
    # Triality on the octonion subcarrier, including conjugate reversal.
    def tri(i,j,k):
        v=assoc_pair(i,j,k)[0]
        return v if abs(v)==1 else 0
    triples=list(itertools.product(range(8),repeat=3))
    require(all(tri(i,j,k)==tri(j,k,i)==
                (-1)**sum(v!=0 for v in (i,j,k))*tri(i,k,j)
                for i,j,k in triples),"triality")
    good=0
    for perm in itertools.permutations(range(3)):
        parity=(-1)**sum(perm[i]>perm[j] for i in range(3) for j in range(i+1,3))
        for signs in itertools.product((1,-1),repeat=3):
            factor=signs[0]*signs[1]*signs[2]
            if parity*factor==1:
                good+=all(tri(*t)==factor*tri(*(t[i] for i in perm)) for t in triples)
    require(good==12,"signed triality controls")
    evidence["triality"]={"basis_triples":512,"orientation_preserving_symmetries":good}
    mixed=[]
    for n in range(1024):
        v=[]
        for side in (0,1):
            raw=draw(MIXED_SEED,n,side,0)+draw(MIXED_SEED,n,side,1)
            v.append([int(b%7)-3 for b in raw])
        mixed.append(tuple(v))
    # Bounded binomial family (1 +/- e_i), where e_i^2=1.
    family=[(i,s,ref.add(ref.basis(0),ref.basis(i,s))) for i in range(1,64)
            if signed(i,i)==1 for s in (1,-1)]
    pairs=[(x,y) for _,_,x in family for _,_,y in family]
    all_pairs=mixed+pairs
    products=[tuple(ref.mul(x,y)) for x,y in all_pairs]
    evidence["mixed_and_family"]=compare("multiply",products,
        [sparse_text(x+y) for x,y in all_pairs])
    size=len(family)
    zero=[(i,j) for i,j in itertools.product(range(size),repeat=2)
          if not any(products[1024+i*size+j])]
    require(zero,"no nonzero annihilators")
    evidence["annihilation"]={"family":[[i,s] for i,s,_ in family],
                              "directed_zero_products":zero,
                              "left_only":[[i,j] for i,j in zero if (j,i) not in zero],
                              "right_only":[[j,i] for i,j in zero if (j,i) not in zero],
                              "pairs":len(pairs)}
    # Exact boundary coefficient and cancellation controls.
    big=ref.basis(0,1_000_000)
    evidence["boundary"]=compare("multiply",[tuple(big)], [sparse_text(big+ref.basis(0))])
    # Complete weight-one/two residuals; collision classes include ambiguity.
    residuals=[ref.basis(i,d) for i in range(64) for d in (1,2)]
    for i,j in itertools.combinations(range(64),2):
        for d,e in itertools.product((1,2),repeat=2):
            residuals.append(ref.add(ref.basis(i,d),ref.basis(j,e)))
    sigs=[ref.signatures(x) for x in residuals]
    evidence["exhaustive"]=compare("signature",[sig_row(x) for x in residuals],
                                  [trits(x) for x in residuals])
    require(len(residuals)==8192 and all(any(s) for s,b in sigs),"weight 1/2 miss")
    counts=Counter(s for s,b in sigs)
    require(len({s for s,b in sigs[:128]})==128,"single error ambiguity")
    evidence["signature_collisions"]={"distinct":len(counts),
        "max_multiplicity":max(counts.values()),
        "histogram":dict(sorted(Counter(counts.values()).items())),
        "scalar_misses":sum(s[0]==0 for s,b in sigs),
        "bucket_misses":sum(not any(b) for s,b in sigs),
        "positional_misses":0}
    # Source-aided exact comparison is evaluator-only, not an admission gate.
    cases=list(fault_corpus())
    before=[x for _,_,a,_ in cases for x in a]
    after=[x for _,_,_,b in cases for x in b]
    start=time.perf_counter_ns()
    expected=[sig_row(x) for x in before+after]
    oracle_ns=time.perf_counter_ns()-start
    start=time.perf_counter_ns()
    evidence["prospective_signatures"]=compare("signature",expected,
        [trits(x) for x in before+after])
    native_ns=time.perf_counter_ns()-start
    rows=[]
    summary={cls:Counter(trials=0,effective=0,scalar_detected=0,
                         bucket_detected=0,positional_detected=0) for cls in CLASSES}
    for ident,cls,a,b in cases:
        sa=[ref.signatures(v) for v in a]
        sb=[ref.signatures(v) for v in b]
        actual=a!=b
        scalar=any(x[0][0]!=y[0][0] for x,y in zip(sa,sb))
        bucket=any(x[1]!=y[1] for x,y in zip(sa,sb))
        positional=any(x[0]!=y[0] for x,y in zip(sa,sb))
        require(actual or not(scalar or bucket or positional),"false alarm")
        row={"id":ident,"class":cls,"before":a,"after":b,
             "effective":actual,"scalar":scalar,"bucket":bucket,"positional":positional}
        rows.append(row)
        c=summary[cls]
        c.update(trials=1,effective=int(actual),scalar_detected=int(scalar),
                 bucket_detected=int(bucket),positional_detected=int(positional))
    totals=sum((Counter(x) for x in summary.values()),Counter())
    evidence["prospective"]={"classes":summary,"total":totals,"trials":rows,
        "criterion_met":totals["positional_detected"]>totals["scalar_detected"]}
    # Signed matrix trace controls: 8x8 row-major view, NOT intrinsic Dixon trace.
    C=[0]*64
    for i in range(8):
        C[i*9]=1
    P=[0]*64
    P[1]=P[8]=1
    N=ref.basis(1)  # nonsymmetric nilpotent matrix witness
    vectors=[C,P,ref.add(C,P),N,ref.add(C,N),ref.basis(1),ref.basis(2)]
    evidence["moments"]=compare("observe",[ref.observe(x) for x in vectors],
                                 [sparse_text(x) for x in vectors])
    require(ref.observe(vectors[2])[-1]==10 and ref.observe(vectors[4])[-1]==8,
            "trace controls")
    evidence["moment_controls"]=[ref.observe(x) for x in vectors]
    return evidence,{"oracle_signature_ns":oracle_ns,"native_signature_batch_ns":native_ns,
                     "signature_frames":len(expected),"timings_not_certified":True}


def source():
    subprocess.run(["git","diff","--quiet","HEAD","--"],cwd=ROOT,check=True,timeout=15)
    commit=subprocess.run(["git","rev-parse","HEAD"],cwd=ROOT,check=True,
                          capture_output=True,timeout=15).stdout.decode().strip()
    tree=subprocess.run(["git","rev-parse","HEAD^{tree}"],cwd=ROOT,check=True,
                        capture_output=True,timeout=15).stdout.decode().strip()
    return {"commit":commit,"tree":tree,"binary_sha256":sha(BINARY.read_bytes()),
            "files":{p:sha((ROOT/p).read_bytes()) for p in PATHS}}


def receipt():
    s=source()
    result,times=experiment()
    require(s==source(),"source changed")
    body={"schema":"qec-ada.qada202.v1","source":s,"evidence":result,
          "validation":{"native_oracle_conformance":"passed",
                        "unit_tests":"not certified by receipt",
                        "spark_proof":"not certified by receipt"}}
    times = {**times, "environment":{"platform":platform.platform(),
                                    "python":platform.python_version(),
                                    "python_implementation":platform.python_implementation()}}
    return {**body,"sha256":sha(canonical(body))},times


def publish_many(outputs):
    """Stage all outputs; no overwrite; receipt last for a requested pair.

    Roll back owned links on ordinary publication failure. Caller-controlled
    destinations are assumed; arbitrary paths are not crash-atomic.
    """
    prepared = []
    seen = set()
    for path, raw in outputs:
        require(len(raw) <= LIMIT, "receipt size limit")
        path = Path(path)
        path = path.parent.resolve(strict=True) / path.name
        require(path not in seen, "duplicate evidence destination")
        seen.add(path)
        if os.path.lexists(path):
            raise FileExistsError(str(path))
        prepared.append((path, raw))

    with ExitStack() as stack:
        staged = []
        for path, raw in prepared:
            stream = stack.enter_context(tempfile.NamedTemporaryFile(dir=path.parent))
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
            staged.append((Path(stream.name), path))
        linked = []
        try:
            for name, path in staged:
                os.link(name, path)
                linked.append((name, path))
        except BaseException:
            for name, path in reversed(linked):
                if os.path.lexists(path) and os.path.samestat(name.stat(), path.lstat()):
                    path.unlink()
            raise


def publish(path, raw):
    publish_many([(path, raw)])


def verify(path):
    with path.open("rb") as f:
        raw=f.read(LIMIT+1)
    require(len(raw)<=LIMIT,"receipt size limit")
    current,_=receipt()
    require(raw==canonical(current),"semantic replay mismatch")
    return current


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("create","verify"))
    p.add_argument("path",type=Path)
    p.add_argument("--observations",type=Path)
    a=p.parse_args()
    if a.action=="verify" and a.observations:
        p.error("observations not certified")
    try:
        if a.action=="create":
            r,t=receipt()
            outputs = []
            if a.observations:
                outputs.append((a.observations, canonical({"receipt":r["sha256"],"observations":t})))
            outputs.append((a.path, canonical(r)))
            publish_many(outputs)
        else:
            r=verify(a.path)
        e=r["evidence"]
        print(json.dumps({k:e[k] for k in ("nonassociative_triples","sector_traces",
              "triality","signature_collisions")},sort_keys=True))
        print("annihilation pairs",e["annihilation"]["pairs"],
              "zeros",len(e["annihilation"]["directed_zero_products"]))
        print(json.dumps({"total":e["prospective"]["total"],
                          "classes":e["prospective"]["classes"],
                          "criterion_met":e["prospective"]["criterion_met"]},sort_keys=True))
        print("PASS QADA-202 deterministic evidence",r["sha256"])
    except (OSError,ValueError,subprocess.SubprocessError) as exc:
        p.exit(1,f"FAIL QADA-202: {exc}\n")


if __name__=="__main__":
    main()
