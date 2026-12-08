"""QADA-509 correctness-gated packed benchmark and source release candidate."""
import argparse
from functools import lru_cache
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import random
import statistics
import struct
import subprocess
import tempfile
import time
import zipfile
import qada500_audit as audit
import qada501_verify as algebra
import qada502_verify as oracle
import qada504_verify as seal

ROOT=Path(__file__).resolve().parents[1]
BASE="d1a22c42b4cfb395ea129c27d71442ce498b4568"
TREE="3e3fc56f0466d2675fbb356b4e4110500869a29e"
CENSUS="55a1b2792b225294e363c31f5447b8cea45eacc1492ce9a3a080c1fa0aefba0b"
PIN={"commit":"130eb90c1889d89bab19df27b3afd68e5f06796c","tree":"c9816e14b8cdc76d125cfda7a97fe4c0de22e5bf","files":{
    "LICENSE":"261eeb9e9f8b2b4b0d119366dda99c6fd7d35c64",
    "scripts/benchmark_invariant_elision.py":"e885d9c457a40a41bfa30eafa47ad9c7bc87d7ee"}}
MAX=2097169
TAILS=(0,1,31,32,33,1023,1024,1025)
MODES=("scalar","packed")
def require(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(*args):return audit.git(ROOT,*args)
def blob_sha(b):return hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()

def inventory(ref):
    result={}
    for row in git("ls-tree","-r","-z",ref).split(b"\0"):
        if not row:continue
        meta,name=row.split(b"\t",1)
        mode,kind,h=meta.decode().split()
        require(kind=="blob" and mode in ("100644","100755"),"unexpected source type")
        p=name.decode()
        require(p not in result,"duplicate tracked path")
        result[p]=h
    return result

def source_identity():
    require(git("rev-parse",BASE+"^{tree}").decode().strip()==TREE,"baseline tree")
    baseline=inventory(BASE);head=git("rev-parse","HEAD").decode().strip()
    current=inventory(head)
    for name,h in baseline.items():
        if name!="ROADMAP-V5.md":require(current.get(name)==h,"baseline drift: "+name)
    for name,h in current.items():
        p=ROOT/name
        require(p.is_file() and not p.is_symlink() and blob_sha(p.read_bytes())==h,"tracked worktree drift: "+name)
    return {"commit":head,"tree":git("rev-parse","HEAD^{tree}").decode().strip(),
            "protected_baseline_blobs":len(baseline)-1,"tracked_blobs":len(current)}

def write_json(path,obj):
    path.write_text(json.dumps(obj,sort_keys=True,indent=2,allow_nan=False)+"\n")
def load_json(path):
    require(path.stat().st_size<=8*1024*1024,"receipt size")
    def unique(pairs):
        out={}
        for k,v in pairs:
            require(k not in out,"duplicate key");out[k]=v
        return out
    return json.loads(path.read_text(),object_pairs_hook=unique)

def build(out):
    records={}
    for project,exe in (("qada502","qec_ququart_oracle_cli"),("qada509","qec_packed_509_cli")):
        cmd=["gprbuild","-f","-p","-P",project+".gpr","-cargs:Ada","-O2","-gnata"]
        proc=subprocess.run(cmd,cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=120)
        (out/(project+".log")).write_bytes(proc.stdout)
        require(proc.returncode==0,"native build failed: "+project)
        path=ROOT/"build/bin"/exe
        records[exe]={"command":cmd,"sha256":sha(path.read_bytes()),"bytes":path.stat().st_size,
                      "log_sha256":sha(proc.stdout)}
    return {"compiler":subprocess.check_output(["gnatls","-v"],text=True,stderr=subprocess.STDOUT),
            "gprbuild":subprocess.check_output(["gprbuild","--version"],text=True),"executables":records}

def check_build(out,record):
    names={"qec_ququart_oracle_cli":"qada502","qec_packed_509_cli":"qada509"}
    require(set(record["executables"])==set(names),"build inventory")
    for exe,project in names.items():
        x=record["executables"][exe]
        require(x["command"]==["gprbuild","-f","-p","-P",project+".gpr","-cargs:Ada","-O2","-gnata"],"build command")
        data=(ROOT/"build/bin"/exe).read_bytes()
        require(len(data)==x["bytes"] and sha(data)==x["sha256"],"binary identity")
        require(sha((out/(project+".log")).read_bytes())==x["log_sha256"],"build log identity")

def word_pair(a,b):
    return algebra.word_result(a,b)
@lru_cache(maxsize=1)
def word_table():
    # Independent GF(4) polynomial reduction on each symbol; a small byte
    # table accelerates the Python oracle without using the Ada bit planes.
    return bytes(sum(algebra.field_mul((a>>(2*i))&3,(b>>(2*i))&3)<<(2*i) for i in range(4))
                for a in range(256) for b in range(256))

def word_reference(data):
    table=word_table()
    out=bytearray()
    for a,b in struct.iter_unpack("<QQ",data):
        p=sum(table[((a>>(8*i))&255)*256+((b>>(8*i))&255)]<<(8*i) for i in range(8))
        out.extend(struct.pack("<QQ",a^b,p))
    return bytes(out)

def cases(census):
    rng=random.Random(509)
    full=b"".join(i.to_bytes(3,"little") for i in range(1<<20))
    yield "syndrome-full","syndrome",full,census
    large=bytearray();expected=bytearray()
    for _ in range(MAX):
        i=rng.randrange(1<<20)
        large.extend(i.to_bytes(3,"little"))
        expected.extend(census[5*i:5*i+5])
    yield "syndrome-large","syndrome",bytes(large),bytes(expected)
    word=bytearray()
    for lane in range(32):
        for a in range(4):
            for b in range(4):
                word.extend(struct.pack("<QQ",a<<(2*lane),b<<(2*lane)))
    for a,b in ((0,0),(2**64-1,2**64-1),(0x5555555555555555,0xaaaaaaaaaaaaaaaa)):
        word.extend(struct.pack("<QQ",a,b))
    while len(word)<262145*16:
        word.extend(struct.pack("<QQ",rng.getrandbits(64),rng.getrandbits(64)))
    word=bytes(word)
    yield "word-large","word",word,word_reference(word)
    for n in TAILS:
        yield f"syndrome-tail-{n}","syndrome",large[:3*n],expected[:5*n]
        w=word[:16*n]
        yield f"word-tail-{n}","word",w,word_reference(w)

def invoke(binary,kind,mode,src,dst,rss=None):
    cmd=[str(binary),kind,mode,str(src),str(dst)]
    if rss is not None:cmd=["/usr/bin/time","-f","%M","-o",str(rss),*cmd]
    start=time.perf_counter_ns()
    proc=subprocess.run(cmd,capture_output=True,timeout=120)
    wall=time.perf_counter_ns()-start
    require(proc.returncode==0,"native batch failed: "+proc.stderr.decode(errors="replace"))
    fields=proc.stdout.split()
    require(len(fields)==3 and all(x.isdigit() for x in fields),"native timing format")
    setup,kernel,write=map(int,fields)
    return {"setup_ns":setup,"kernel_ns":kernel,"write_ns":write,"wall_ns":wall,
            **({"rss_kib":int(rss.read_text().strip())} if rss is not None else {})}

def correctness(native,baseline,donor=None):
    # Actual predecessor full differential, not only a digest comparison.
    baseline_result=oracle.audit(baseline)
    require(baseline_result["census_sha256"]==CENSUS,"frozen census mismatch")
    rows=[]; negatives=0
    with tempfile.TemporaryDirectory(prefix="qada509-") as t:
        t=Path(t);ref=t/"census"
        subprocess.run([str(baseline),"census",str(ref)],check=True,timeout=120)
        census=ref.read_bytes()
        require(len(census)==5*1048576 and sha(census)==CENSUS,"baseline bytes")
        for name,kind,data,want in cases(census):
            src=t/"input";dst=t/"output";src.write_bytes(data)
            for mode in MODES:
                invoke(native,kind,mode,src,dst)
                actual=dst.read_bytes()
                require(actual==want,"ordered output mismatch: "+name+" "+mode)
                dst.unlink()
            rows.append({"case":name,"kind":kind,"records":len(data)//(3 if kind=="syndrome" else 16),
                         "input_sha256":sha(data),"output_sha256":sha(want),"output_bytes":len(want)})
        # Fail-closed: neither output bytes nor output path may be created.
        for mode in MODES:
            for kind,data in (("syndrome",b"\x00"),("syndrome",b"\x00\x00\x10"),
                              ("word",b"\x00"*15),("unknown",b""),("syndrome",b"\0\0\0"* (MAX+1))):
                src.write_bytes(data)
                proc=subprocess.run([str(native),kind,mode,str(src),str(dst)],capture_output=True,timeout=30)
                require(proc.returncode!=0 and not proc.stdout and not dst.exists(),"invalid request admitted")
                negatives+=1
        src.write_bytes(b"\0\0\0")
        for kind,mode,dest in (("syndrome","unknown",dst),("syndrome","scalar",src)):
            old=src.read_bytes()
            proc=subprocess.run([str(native),kind,mode,str(src),str(dest)],capture_output=True,timeout=30)
            require(proc.returncode!=0 and not proc.stdout and src.read_bytes()==old and not dst.exists(),"invalid path/mode admitted")
            negatives+=1
    result={"schema":"qada509.semantic.v1","status":"PASS","baseline_census_sha256":CENSUS,
            "cases":rows,"negative_controls":negatives,"ordered_output_parity":True,
            "donor_objects":audit.verify_row(PIN,donor) if donor else None,
            "donor_execution":"NOT_RUN","production_promotion":False}
    return {**result,"sha256":seal.sha(result)}

def summarize(trials):
    result={}
    for mode in MODES:
        rr=[t for t in trials if t["mode"]==mode]
        def stats(key):
            values=sorted(t[key] for t in rr)
            return {"p50":statistics.median(values),"p95":values[math.ceil(.95*len(values))-1]}
        result[mode]={k:stats(k) for k in ("setup_ns","kernel_ns","write_ns","wall_ns","rss_kib")}
    a,b=result["scalar"],result["packed"]
    for k in ("kernel_ns","wall_ns"):
        x,y=a[k]["p50"],b[k]["p50"]
        require(x>0 and y>0,"zero benchmark time")
        result[k+"_elapsed_reduction_percent"]=100*(x-y)/x
        result[k+"_throughput_ratio"]=x/y
    return result

def performance(native,baseline,semantic,repeats):
    require(2<=repeats<=8 and repeats%2==0,"paired repeat bound")
    require(Path("/usr/bin/time").is_file(),"GNU time required")
    results=[]
    with tempfile.TemporaryDirectory(prefix="qada509-perf-") as t:
        t=Path(t);c=t/"census";src=t/"input";dst=t/"output";rss=t/"rss"
        subprocess.run([str(baseline),"census",str(c)],check=True,timeout=120)
        raw=c.read_bytes();require(sha(raw)==CENSUS,"benchmark baseline")
        for name,kind,data,want in cases(raw):
            if name not in ("syndrome-full","syndrome-large","word-large"):continue
            row=next(x for x in semantic["cases"] if x["case"]==name)
            require(sha(data)==row["input_sha256"] and sha(want)==row["output_sha256"],"benchmark workload drift")
            src.write_bytes(data)
            def trial(mode):
                r=invoke(native,kind,mode,src,dst,rss)
                actual=dst.read_bytes();dst.unlink()
                require(actual==want,"timed output mismatch")
                return {**r,"mode":mode,"output_sha256":sha(actual)}
            warm=[trial(m) for m in MODES]
            trials=[]
            for pair in range(repeats):
                for m in (MODES if pair%2==0 else MODES[::-1]):
                    trials.append({"pair":pair,**trial(m)})
            results.append({"case":name,"records":row["records"],"warmup":warm,"trials":trials,
                            "summary":summarize(trials)})
    cpu=next((x.split(":",1)[1].strip() for x in Path("/proc/cpuinfo").read_text().splitlines() if x.startswith("model name")),"unknown")
    return {"schema":"qada509.performance.v1","semantic_sha256":semantic["sha256"],
            "scope":"fresh process; native setup includes load/validation/table setup, kernel includes serialization to memory, write is separate; wall includes startup and output",
            "environment":{"platform":platform.platform(),"python":platform.python_version(),"cpu":cpu,
             "logical_cpus":os.cpu_count(),"affinity":sorted(os.sched_getaffinity(0)) if hasattr(os,"sched_getaffinity") else None},
            "repeats":repeats,"cases":results,"targets_exploratory_percent":[15,30,50],
            "ternary_claim":"NOT_EVALUATED","simd":"NOT_RUN","speed_gate":"NONE"}

def validate_performance(perf,sem):
    require(perf["schema"]=="qada509.performance.v1" and perf["semantic_sha256"]==sem["sha256"],"timing binding")
    require(perf["speed_gate"]=="NONE" and perf["ternary_claim"]=="NOT_EVALUATED" and perf["simd"]=="NOT_RUN","timing scope")
    repeats=perf["repeats"]
    require(type(repeats) is int and 2<=repeats<=8 and repeats%2==0,"timing repeat bound")
    require([x["case"] for x in perf["cases"]]==["syndrome-full","syndrome-large","word-large"],"timing case inventory")
    for case in perf["cases"]:
        row=next(x for x in sem["cases"] if x["case"]==case["case"])
        require(case["records"]==row["records"],"timing workload")
        require([x["mode"] for x in case["warmup"]]==list(MODES),"warmup inventory")
        expected=[(p,m) for p in range(repeats) for m in (MODES if p%2==0 else MODES[::-1])]
        require([(x["pair"],x["mode"]) for x in case["trials"]]==expected,"trial order")
        for sample in case["warmup"]+case["trials"]:
            require(sample["output_sha256"]==row["output_sha256"],"timed output identity")
            require(all(type(sample[k]) is int and sample[k]>=0 for k in ("setup_ns","kernel_ns","write_ns","wall_ns","rss_kib")),"timing sample range")
            require(sample["wall_ns"]>=sample["setup_ns"]+sample["kernel_ns"]+sample["write_ns"],"timing interval inconsistency")
        require(case["summary"]==summarize(case["trials"]),"timing summary mismatch")

def package(out,source,verify=False):
    path=out/"QEC-ADA-v5-candidate.zip"
    command=("archive","--format=zip","--prefix=QEC-ADA-v5-candidate/",source["commit"])
    # Archive is sourced from Git objects, not working-tree files.
    raw=git(*command)
    require(raw==git(*command),"source package nondeterminism")
    if verify:
        require(path.read_bytes()==raw,"package is not the exact source archive")
    else:path.write_bytes(raw)
    expected=inventory(source["commit"]);seen=set()
    with zipfile.ZipFile(path) as z:
        require(len(z.namelist())==len(set(z.namelist())),"duplicate zip entry")
        for entry in z.infolist():
            if entry.is_dir():continue
            prefix="QEC-ADA-v5-candidate/"
            require(entry.filename.startswith(prefix),"archive prefix")
            name=entry.filename[len(prefix):]
            require(name in expected and blob_sha(z.read(entry))==expected[name],"package file identity")
            seen.add(name)
    require(seen==set(expected),"package inventory")
    return {"file":path.name,"sha256":sha(raw),"bytes":len(raw),"tracked_files":len(seen),
            "kind":"offline source snapshot; not a binary release"}

def candidate(out,source,sem,pack):
    return {"schema":"qada509.release-candidate.v1","status":"PASS","source":source,
       "semantic_sha256":sem["sha256"],"build_sha256":sha((out/"build.json").read_bytes()),
       "performance_sha256":sha((out/"performance.json").read_bytes()),"package":pack,
       "release_authorized":False,"production_promotion":False,"formal_proof":"NOT_RUN",
       "gates":{"qada509_local":"PASS","full_exact_head_ci":"EXTERNAL_REVIEW_REQUIRED",
                "owner_qualification":"REQUIRED","owner_release_approval":"REQUIRED",
                "prior_proofs":"UNCHANGED_SCOPE","circuit_level":"NOT_RUN","whole_code_family_holdout":"NOT_RUN",
                "provider_counts":"INCOMPLETE"}}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,default=ROOT/"evidence/qada509")
    p.add_argument("--donor",type=Path)
    p.add_argument("--repeats",type=int,default=6)
    p.add_argument("--verify",action="store_true")
    a=p.parse_args();out=a.output.resolve()
    source=source_identity()
    native=ROOT/"build/bin/qec_packed_509_cli";baseline=ROOT/"build/bin/qec_ququart_oracle_cli"
    if a.verify:
        r=load_json(out/"release-candidate.json")
        require(r["source"]==source,"source receipt identity")
        record=load_json(out/"build.json");check_build(out,record)
        require(sha((out/"build.json").read_bytes())==r["build_sha256"],"build receipt digest")
        sem=correctness(native,baseline,a.donor)
        require(seal.canonical(sem)==seal.canonical(load_json(out/"semantic.json")) and
                sem["sha256"]==r["semantic_sha256"],"semantic replay mismatch")
        pack=package(out,source,verify=True)
        perf=load_json(out/"performance.json")
        validate_performance(perf,sem)
        require(seal.canonical(r)==seal.canonical(candidate(out,source,sem,pack)),"candidate receipt mismatch")
        require(source_identity()==source,"source changed during replay")
        print("PASS: source-bound semantic replay; timing not replayed")
        return
    out.mkdir(parents=True,exist_ok=True)
    require(not any(out.iterdir()),"output directory must be empty")
    record=build(out);write_json(out/"build.json",record);check_build(out,record)
    sem=correctness(native,baseline,a.donor);write_json(out/"semantic.json",sem)
    perf=performance(native,baseline,sem,a.repeats);validate_performance(perf,sem);write_json(out/"performance.json",perf)
    pack=package(out,source)
    require(source_identity()==source,"source changed during qualification")
    r=candidate(out,source,sem,pack)
    write_json(out/"release-candidate.json",r)
    print(json.dumps({"status":"PASS","source":source,"semantic_sha256":sem["sha256"],"cases":len(sem["cases"]),
                     "negative_controls":sem["negative_controls"],"package":pack,
                     "performance":[{"case":x["case"],"summary":x["summary"]} for x in perf["cases"]],
                     "release_authorized":False},sort_keys=True))
if __name__=="__main__":main()
