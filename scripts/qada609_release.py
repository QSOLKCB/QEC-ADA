# SPDX-License-Identifier: MPL-2.0
"""Generation VI source candidate, actual parity before matched timing."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import time
import zipfile
import io

from dec import glass_box as g
from dec import glass_reference as ref
from dec import observatory as obs
from dec import coincidence as c
from dec import spectral_invariant as sp
from dec import supervisor as sup
from dec import revolution as guard
from routing import switchboard as sw
from scripts import qada608_inquisition as prior

ROOT = Path(__file__).resolve().parents[1]
BASE = "16ef5216609e982f578d558eccc7e36ae953120f"
TREE = "489ebfd216ea8504e379527a594d725d2fc4a340"
LIMIT = 32*1024*1024
MODES = ("native","glass","routed","observed")
REPEATS = 6
PREFIX = "QEC-ADA-v6-candidate/"


def require(ok,message):
    if not ok:
        raise ValueError(message)


def git(*args):
    return subprocess.check_output(["git","--no-replace-objects","-C",str(ROOT),*args],
                                   timeout=120,env={**os.environ,"GIT_NO_LAZY_FETCH":"1"})


def inventory(commit):
    result = {}
    for row in git("ls-tree","-r","-z",commit).split(b"\0"):
        if not row:
            continue
        meta,name = row.split(b"\t",1)
        mode,kind,oid = meta.decode().split()
        path = name.decode()
        require(kind=="blob" and mode in ("100644","100755") and path not in result,"source type")
        result[path] = oid
    return result


def blob(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest()


def source_identity():
    require(git("rev-parse",BASE+"^{tree}").decode().strip()==TREE,"baseline tree")
    commit = git("rev-parse","HEAD").decode().strip()
    baseline,current = inventory(BASE),inventory(commit)
    require(all(current.get(p)==oid for p,oid in baseline.items()),"frozen baseline drift")
    for p,oid in current.items():
        path=ROOT/p
        require(path.is_file() and not path.is_symlink() and blob(path.read_bytes())==oid,
                "tracked source drift: "+p)
    return {"commit":commit,"tree":git("rev-parse","HEAD^{tree}").decode().strip(),
            "baseline":BASE,"protected_blobs":len(baseline),"tracked_blobs":len(current)}


def archive(source):
    args=("archive","--format=zip","--prefix="+PREFIX,source["commit"])
    raw=git(*args)
    require(raw==git(*args),"archive nondeterminism")
    expected=inventory(source["commit"])
    seen=set()
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        require(len(z.namelist())==len(set(z.namelist())),"duplicate archive paths")
        for entry in z.infolist():
            if entry.is_dir():
                continue
            require(entry.filename.startswith(PREFIX),"archive prefix")
            path=entry.filename[len(PREFIX):]
            require(path in expected and blob(z.read(entry))==expected[path],"archive identity")
            seen.add(path)
    require(seen==set(expected),"archive coverage")
    return raw


def guarded_controls(native):
    a=obs.capture(p:=prior.regular(1,(0,7),"A"),sw.simulate(p,{2:"drop"}),native)
    b=obs.capture(p:=prior.regular(2,(0,9),"B"),sw.simulate(p,{2:"duplicate"}),native)
    sources=(a,b)
    risky=prior.plan(3,[(0,2,"B",0),(0,1,"A",7)])
    safe=prior.regular(3,range(64),"B")
    bad=guard.supervise(sources,native,risky)
    good=guard.supervise(sources,native,safe)
    require(bad["guard"]["status"]=="WITHHELD_RESERVATION_LOSS"
            and bad["guard"]["lost_reservations"]==[2],"AUTO counterexample not contained")
    require(good["guard"]["status"]=="REVIEW_REQUIRED","safe reservation proposal withheld")
    for future,result in ((risky,bad),(safe,good)):
        require(result["historical_supervisor"]==sup.supervise(sources,native,future),"legacy receipt drift")
        require(not result["execution_authority"] and not result["correction_authority"],"authority")
    return {"sources":[prior.source_record(x) for x in sources],"risky":json.loads(risky),
            "safe":json.loads(safe),"withheld":bad,"review":good}


def semantic(native):
    old=prior.qualify(native)
    return {"schema":"qada609.semantic.v1","baseline_inquisition":old,
            "guarded":guarded_controls(native),"native_sha256":native.sha256,
            "proof":"NOT_RUN","production_promotion":False}


def workload():
    # Same ordered 64 requests for all modes; includes found and refused.
    return tuple((i*17)%256 for i in range(64))


def expected(values):
    table=ref.representatives()
    return b"".join(f"{v} {table.get(v,-1)}\n".encode("ascii") for v in values)


def mathematical_bytes(receipts):
    return b"".join(f"{r['request']['syndrome']} {r['result']['correction'] if r['result']['correction'] is not None else -1}\n".encode("ascii")
                    for r in receipts)


def run_mode(native,mode,values,p,w):
    if mode=="native":
        result=[]
        for v in values:
            run=subprocess.run([str(native.executable),"decode",g.MODEL,str(v)],
                               stdin=subprocess.DEVNULL,capture_output=True,check=True,timeout=10)
            require(not run.stderr,"native stderr")
            result.append(run.stdout)
        return b"".join(result)
    if mode=="glass":
        return mathematical_bytes([g.execute(g.request(v),native) for v in values])
    if mode=="routed":
        source,none=obs.run(p,w,native)
        require(none is None,"observer off")
    elif mode=="observed":
        source,record=obs.run(p,w,native,(3,5,8))
        require(record is not None,"observer on")
    else:
        raise ValueError("unknown mode")
    rows=json.loads(source.receipt)["rows"]
    require(all(r["transport"]=="DELIVERED" and r["execution"]=="COMPLETED" for r in rows),"delivery")
    return mathematical_bytes([r["glass"] for r in rows])


def lag_workload():
    return tuple(None if i%11==0 else (i*i+3*i)%16 for i in range(168))


def shared_lag(values):
    r=sp.reconstruct(values,16)
    return {"periods":[{k:x[k] for k in ("period","column_pairs","column_equal","repeat_divisible")}
                       for x in r["periods"]],"cyclic_equal":r["cyclic_equal"],"cyclic_support":r["cyclic_support"]}


def separate_lag(values):
    scan=c.scan(values,16)
    n=len(values)
    support=[]; equal=[]
    for d in range(n):
        pairs=[(v,values[(i+d)%n]) for i,v in enumerate(values)
               if v is not None and values[(i+d)%n] is not None]
        support.append(len(pairs))
        equal.append(sum(a==b for a,b in pairs))
    return {"periods":[{k:x[k] for k in ("period","column_pairs","column_equal","repeat_divisible")}
                       for x in scan["rows"]],"cyclic_equal":equal,"cyclic_support":support}


def summary(samples,modes):
    result={}
    for mode in modes:
        values=sorted(x["wall_ns"] for x in samples if x["mode"]==mode)
        require(len(values)==REPEATS and all(type(v) is int and v>0 for v in values),"timing samples")
        # Exact integer twice-median, nearest rank p95; no float identity.
        result[mode]={"p50_twice_ns":values[2]+values[3],"p95_ns":values[math.ceil(.95*len(values))-1]}
    return result


def trial_case(modes,invoke,want):
    def one(mode):
        start=time.perf_counter_ns()
        result=invoke(mode)
        elapsed=time.perf_counter_ns()-start
        require(result==want,"timed output parity")
        return {"mode":mode,"wall_ns":elapsed,"output_sha256":g.digest(result)}
    warm=[one(m) for m in modes]
    trials=[{"round":i,**one(m)} for i in range(REPEATS)
            for m in (modes if i%2==0 else modes[::-1])]
    return {"warmup":warm,"trials":trials,"summary":summary(trials,modes),
            "output_sha256":g.digest(want)}


def performance(native):
    values=workload()
    p=prior.regular(0,values,"A")
    w=sw.simulate(p)
    want=expected(values)
    native.check()
    route=trial_case(MODES,lambda mode:run_mode(native,mode,values,p,w),want)
    native.check()
    stream=lag_workload()
    lag_want=g.canonical(separate_lag(stream))
    lag=trial_case(("separate","shared"),lambda m:g.canonical(
        separate_lag(stream) if m=="separate" else shared_lag(stream)),lag_want)
    return {"schema":"qada609.performance.v1","native_sha256":native.sha256,
            "environment":{"platform":platform.platform(),"python":platform.python_version(),
                           "logical_cpus":os.cpu_count()},
            "routes":route,"lag":lag,"route_input":list(values),"lag_input":list(stream),
            "scope":"host wall time, includes subprocess and serialization; projected lag output only",
            "speed_gate":"NONE"}


def validate_performance(record,native):
    require(record["schema"]=="qada609.performance.v1" and record["native_sha256"]==native.sha256
            and record["speed_gate"]=="NONE","performance identity")
    require(record["route_input"]==list(workload()) and record["lag_input"]==list(lag_workload()),"workloads")
    for key,modes,want in (("routes",MODES,expected(workload())),
                           ("lag",("separate","shared"),g.canonical(separate_lag(lag_workload())))):
        case=record[key]
        digest=g.digest(want)
        require(case["output_sha256"]==digest and [x["mode"] for x in case["warmup"]]==list(modes),"warmup")
        order=[(i,m) for i in range(REPEATS) for m in (modes if i%2==0 else modes[::-1])]
        require([(x["round"],x["mode"]) for x in case["trials"]]==order,"timing order")
        for sample in case["warmup"]+case["trials"]:
            require(type(sample["wall_ns"]) is int and sample["wall_ns"]>0
                    and sample["output_sha256"]==digest,"sample")
        require(case["summary"]==summary(case["trials"],modes),"summary mismatch")


def read(path,limit=LIMIT):
    with path.open("rb") as stream:
        raw=stream.read(limit+1)
    require(len(raw)<=limit,"artifact bound")
    return raw


def candidate(source,native,sem,perf,pack):
    owner=json.loads((ROOT/"fixtures/qada608_owner_qualification.json").read_text())
    return {"schema":"qada609.release-candidate.v1","source":source,
            "native_sha256":native.sha256,"semantic_sha256":g.digest(sem),
            "performance_sha256":g.digest(perf),"package_sha256":g.digest(pack),
            "owner_prior":owner,"release_authorized":False,"production_promotion":False,
            "gates":{"exact_head_ci":"EXTERNAL_REVIEW_REQUIRED","owner":"REQUIRED",
                     "owner_qada608_lean":"FAIL","lean_failure_cause":"UNKNOWN",
                     "implementation_refinement":"NOT_ESTABLISHED","formal_proof":"NOT_RUN",
                     "circuit_level":"NOT_RUN","whole_code_family_holdout":"NOT_RUN",
                     "provider_counts":"INCOMPLETE"},
            "findings":{"legacy_auto":"PRESERVED","legacy_receipt_cost":"PRESERVED",
                        "guarded_receipt_preflight":"QUALIFIED_BY_TESTS_REQUIRED",
                        "guarded_auto":"RESERVATION_SUBSET_ONLY",
                        "observation_aliases":"OPEN","durable_hold":"NOT_IMPLEMENTED"}}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--verify",action="store_true")
    args=parser.parse_args()
    try:
        source=source_identity()
        native=g.Native(args.native,g.file_digest(args.native))
        out=args.output.resolve()
        if not args.verify:
            out.mkdir(parents=True,exist_ok=True)
            require(not any(out.iterdir()),"output must be empty")
        sem=g.canonical(semantic(native))
        pack=archive(source)
        if args.verify:
            require(read(out/"semantic.json")==sem,"semantic replay mismatch")
            require(read(out/"QEC-ADA-v6-candidate.zip",128*1024*1024)==pack,"package replay mismatch")
            perf=read(out/"performance.json")
            parsed=json.loads(perf)
            require(g.canonical(parsed)==perf,"performance canonical bytes")
            validate_performance(parsed,native)
            require(read(out/"release-candidate.json")==g.canonical(candidate(source,native,sem,perf,pack)),
                    "candidate replay mismatch")
        else:
            # Correctness before timing. All prior adversarial witnesses are retained.
            record=performance(native)
            validate_performance(record,native)
            perf=g.canonical(record)
            for name,data in (("semantic.json",sem),("performance.json",perf),
                              ("QEC-ADA-v6-candidate.zip",pack),
                              ("release-candidate.json",g.canonical(candidate(source,native,sem,perf,pack)))):
                with (out/name).open("xb") as stream:
                    stream.write(data)
        require(source_identity()==source,"source changed")
        print("PASS: source-bound candidate; timing samples not rerun in verify mode; release not authorized")
    except (ValueError,OSError,RuntimeError,subprocess.SubprocessError,RecursionError) as exc:
        print(f"REFUSED: {exc}",file=sys.stderr)
        return 1
    return 0


if __name__=="__main__":
    raise SystemExit(main())
