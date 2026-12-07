#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Matched Python/Bun and one-shot/batch orchestration observatory."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import stat
import statistics
import subprocess
import sys
import tempfile
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from dec.interface import canonical,require,loaded_source
from dec import bp,joint
from dec.evaluator import Evaluator
from dec.reference import radius_candidates
import qada402_qualify as previous
import qada_opt_workers as workers
import qada_opt_driver as driver

BASELINE="2f01c0c0344088c2ad30bff999d0832cc4a8490a"
PROTOCOL=ROOT/"fixtures/qada_opt001_protocol.json"
PROTOCOL_BLOB="7a8d97f9836188a6f9b539dc101d77aaa06ff418"
MAX_RECEIPT=4_000_000
SOURCES=("scripts/qada_opt001.py","scripts/qada_opt_workers.py",
         "scripts/qada_opt_driver.py","scripts/qada_opt_driver.mjs",
         "tests/test_qada_opt001.py","tests/qada_opt001.test.js",
         "fixtures/qada_opt001_protocol.json","research/QADA_OPT001_PROTOCOL.md",
         "docs/QADA_OPT001_TOOLCHAIN.md","dec/qec_bp_batch.adb",
         "dec/qec_joint_batch.adb","qec_opt.gpr",".github/workflows/qada-opt001.yml")
git,git_id=previous.git,previous.git_id
execution_provenance=previous.execution_provenance
validate_provenance=previous.validate_provenance
archive=previous.archive
open_temp=previous.open_temp
demand=require
sha=previous.sha
LOADED_SHA=loaded_source(__file__,sys._getframe().f_code)


def protocol():
    raw=PROTOCOL.read_bytes()
    require(workers.blob(raw)==PROTOCOL_BLOB,"frozen toolchain protocol changed")
    p=json.loads(raw)
    require(p["baseline"]==BASELINE,"baseline")
    for path,expected in p["frozen_blobs"].items():
        require(workers.blob((ROOT/path).read_bytes())==expected,
                "frozen source changed: "+path)
    workers.verify()
    return p


def split_expected(req,ref,mode):
    """Independent exact counters from the frozen reference trace."""
    previous_inputs=None
    hits=misses=work=0
    degrees=[sum(bool(x) for x in row) for row in req.rows]
    for step in range(ref["rounds"]):
        line=ref["trace"][3*step+1]
        offset=1
        current=[]
        for d in degrees:
            if not d:
                continue
            size=2*req.p*d
            current.append((d,line[offset:offset+size]))
            offset+=size
        require(offset==len(line),"reference message inventory")
        for i,(d,values) in enumerate(current):
            if mode=="reuse" and previous_inputs is not None and values==previous_inputs[i][1]:
                hits+=1
            else:
                misses+=1
                work+=3*d*req.p**2
        previous_inputs=current
    return "\n".join((*ref["trace"],f"END {ref['status']} {ref['rounds']} {hits} {misses} {work}"))+"\n"


def joint_payload(req):
    return "\n".join([*(joint.word(r) for r in req.rows),joint.word(req.target),
                      *(joint.message_line((r,))[1:] for r in req.priors)])+"\n"


def joint_expected(req,ref):
    work=req.rounds*len(req.edges)*(2*req.p**3+req.p**2)
    return "\n".join((*ref["trace"],f"END {ref['status']} {req.rounds} {work}"))+"\n"


def corpus(p):
    start=time.perf_counter_ns()
    reference_ns=0
    models={c.name:c for c in previous.inventory()}
    groups=[]
    expected=[]
    metadata=[]
    for spec in p["groups"]:
        engine,name,*policy=spec
        code=models[name]
        ev=Evaluator(code)
        radial=tuple(radius_candidates(code))
        payloads=[]
        answers=[]
        for i in range(14):
            seed=hashlib.sha256(f"qada-opt-001-v1:{engine}:{name}:{i}".encode("ascii")).digest()
            if i==0:
                planted=radial[0]
            elif i%2:
                planted=radial[1+int.from_bytes(seed[:2],"big")%(len(radial)-1)]
            else:
                v=[0]*(2*code.n)
                sites=[]
                for j in range(2+i%3):
                    site=seed[j]%code.n
                    while site in sites:
                        site=(site+1)%code.n
                    sites.append(site)
                    v[site],v[code.n+site]=divmod(1+seed[8+j]%(code.p**2-1),code.p)
                planted=tuple(v)
            target=ev.measured(planted)
            if name=="toric22" and i==13:
                target=(1,)+(0,)*(len(code.rows)-1)
            q=code.p if engine=="split" else code.p**2
            width=2*code.n if engine=="split" else code.n
            priors=tuple((0,)+(6+(seed[(j+1)%32]%5 if i%2 else 0),)*(q-1)
                         for j in range(width))
            if engine=="split":
                req=bp.prepare(code,target,rounds=12,priors=priors)
                require(req is not None,"split fixture refused")
                args=[str(req.p),str(len(req.priors)),str(len(req.rows)),str(req.rounds),policy[0]]
                payloads.append(bp.encode(req))
                tick=time.perf_counter_ns()
                ref=bp.reference(req)
                answers.append(split_expected(req,ref,policy[0]))
            else:
                req=joint.prepare(code,target,priors=priors,rounds=6)
                args=[str(req.p),str(len(req.priors)),str(len(req.rows)),str(req.rounds)]
                payloads.append(joint_payload(req))
                tick=time.perf_counter_ns()
                ref=joint.reference(req)
                answers.append(joint_expected(req,ref))
            reference_ns+=time.perf_counter_ns()-tick
            if name=="toric22" and i==13:
                require(ref["status"]=="UNRESOLVED","contradictory target unexpectedly solved")
        # A/B/A repeated frames exercise reset and output ordering.
        payloads.extend((payloads[1],payloads[0]))
        answers.extend((answers[1],answers[0]))
        require(len(payloads)==p["requests_per_group"],"request inventory")
        groups.append({"engine":"bp" if engine=="split" else "joint",
                       "args":args,"payloads":payloads})
        expected.append("".join(answers))
        metadata.append({"engine":engine,"model":name,"policy":policy[0] if policy else "joint",
                         "frames":len(payloads),
                         "expected_sha256":sha(expected[-1].encode("ascii"))})
    driver.validate(groups)
    raw=canonical(groups)
    require(len(raw)<=driver.MAX_INPUT,"corpus input capacity")
    elapsed=time.perf_counter_ns()-start
    return raw,expected,metadata,{"reference_ns":reference_ns,
                                 "corpus_prepare_ns":elapsed-reference_ns}


def runtimes():
    bun=shutil.which("bun")
    require(bun is not None,"install pinned Bun 1.4.5 before benchmarking")
    bun=Path(bun).resolve(strict=True)
    version=subprocess.check_output([str(bun),"--version"],text=True,timeout=10).strip()
    require(version=="1.4.5","Bun version must be 1.4.5")
    timer=Path("/usr/bin/time")
    require(timer.is_file(),"GNU /usr/bin/time is required on Linux")
    version_time=subprocess.check_output([str(timer),"--version"],text=True,timeout=10).splitlines()[0]
    require("GNU" in version_time,"GNU time required")
    binaries={name:sha((ROOT/"build/bin"/name).read_bytes())
              for name in ("qec_bp_cli","qec_joint_cli","qec_bp_batch","qec_joint_batch")}
    return bun,timer,{"bun":version,"python":sys.version,
                      "bun_sha256":sha(bun.read_bytes()),
                      "python_sha256":sha(Path(sys.executable).resolve(strict=True).read_bytes()),
                      "time":version_time,"binaries":binaries}


def verify_trial(record,expected,launches):
    require(type(record) is dict and set(record)==
            {"parse_ns","dispatch_ns","encode_ns","launches","outputs"},"driver response schema")
    require(all(type(record[k]) is int and 0<=record[k]<2**63
                for k in ("parse_ns","dispatch_ns","encode_ns","launches")),
            "driver observation range")
    require(record["launches"]==launches,"launch count")
    require(type(record["outputs"]) is list and len(record["outputs"])==len(expected)
            and all(type(v) is str and v==want for v,want in zip(record["outputs"],expected)),
            "complete stdout mismatch")
    return sha(canonical(record["outputs"]))


def trial(mode,raw,expected,launches,bun,timer):
    cmd=([sys.executable,str(ROOT/"scripts/qada_opt_driver.py"),mode] if mode in ("A","C")
         else [str(bun),"run",str(ROOT/"scripts/qada_opt_driver.mjs"),mode])
    with tempfile.TemporaryDirectory(prefix="qada-opt001-") as temp:
        rss=Path(temp)/"rss.txt"
        start=time.perf_counter_ns()
        # One process group so an outer timeout cannot leave native workers running.
        with subprocess.Popen([str(timer),"-f","%M","-o",str(rss),*cmd],
                              stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                              cwd=ROOT,start_new_session=True) as proc:
            try:
                out,err=proc.communicate(raw,timeout=180)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid,signal.SIGKILL)
                proc.communicate()
                raise
            require(proc.returncode==0 and not err,"orchestration failed: "+err[:1000].decode("utf-8","replace"))
        elapsed=time.perf_counter_ns()-start
        require(len(out)<=64_000_000,"trial response capacity")
        start=time.perf_counter_ns()
        record=json.loads(out)
        digest=verify_trial(record,expected,launches)
        peak=int(rss.read_text().strip())
        require(peak>0,"invalid RSS observation")
        verify_ns=time.perf_counter_ns()-start
    return digest,{"outer_ns":elapsed,"parse_ns":record["parse_ns"],
                   "dispatch_ns":record["dispatch_ns"],"encode_ns":record["encode_ns"],
                   "verify_ns":verify_ns,"peak_rss_kib":peak,
                   "driver_stdout_bytes":len(out)}


def validate_observations(recorded,expected):
    def shape(a,b):
        if type(b) is dict:
            return type(a) is dict and set(a)==set(b) and all(shape(a[k],v) for k,v in b.items())
        return type(a) is int and 0<=a<2**63
    require(shape(recorded,expected),"invalid descriptive observations")
    for mode,samples in recorded["trials"].items():
        require(all(v["peak_rss_kib"]>0 for v in samples.values()),"invalid RSS")
        for key in ("outer","dispatch"):
            actual=int(statistics.median(v[key+"_ns"] for v in samples.values()))
            require(recorded["median_"+key+"_ns"][mode]==actual,"inconsistent timing median")


def analyze():
    p=protocol()
    bun,timer,identity=runtimes()
    raw,expected,groups,timing=corpus(p)
    want=sha(canonical(expected))
    frames=sum(g["frames"] for g in groups)
    counts={"A":frames,"B":frames,"C":len(groups),"D":len(groups),
            "E":sum((g["frames"]+3)//4 for g in groups)}
    observations={}
    modes={}
    for iteration in range(p["rounds"]):
        order=p["policies"] if iteration%2==0 else list(reversed(p["policies"]))
        for mode in order:
            digest,measure=trial(mode,raw,expected,counts[mode],bun,timer)
            require(digest==want,"trial semantic digest")
            observations.setdefault(mode,{})[str(iteration)]=measure
            modes[mode]={"requests":frames,"launches_per_trial":counts[mode],
                         "trials":iteration+1,"output_sha256":digest}
    require(runtimes()[2]==identity,"toolchain changed during experiment")
    timing["trials"]=observations
    timing["median_outer_ns"]={k:int(statistics.median(v["outer_ns"] for v in values.values()))
                               for k,values in observations.items()}
    timing["median_dispatch_ns"]={k:int(statistics.median(v["dispatch_ns"] for v in values.values()))
                                  for k,values in observations.items()}
    return {"status":"MATCHED_FIVE_MODE_BYTES_PASS","authority":"NONE","promotion":"DEFERRED",
            "requests_per_trial":frames,"matched_requests":frames*len(modes)*p["rounds"],
            "input_sha256":sha(raw),"expected_sha256":want,"input_bytes":len(raw),
            "native_stdout_bytes":sum(len(v.encode("ascii")) for v in expected),
            "groups":groups,"modes":modes,"runtime":identity,
            "proof":"NOT_EVALUATED"},timing


def source_snapshot():
    p=protocol()
    old=previous.source_snapshot()
    commit=old["commit"]
    hashes=dict(old["source_sha256"])
    for path in sorted(set(SOURCES)|set(p["frozen_blobs"])):
        raw=(ROOT/path).read_bytes()
        require(raw==git("cat-file","blob",commit+":"+path),"source differs: "+path)
        hashes[path]=sha(raw)
    require(hashes[SOURCES[0]]==LOADED_SHA,"loaded qualification source mismatch")
    for module in (workers,driver):
        path=str(Path(module.__file__).resolve().relative_to(ROOT))
        require(hashes[path]==module.LOADED_SHA,"loaded tooling source mismatch: "+path)
    require(git_id("HEAD")==commit,"Git HEAD changed")
    return {**old,"source_sha256":hashes}


def require_snapshot(snapshot):
    require(source_snapshot()==snapshot,"source snapshot changed")


def experiment(snapshot=None):
    if snapshot is None:
        snapshot=source_snapshot()
    require_snapshot(snapshot)
    result,timing=analyze()
    require_snapshot(snapshot)
    return {"schema":"qada-opt001-receipt-v1","baseline":BASELINE,"protocol_blob":PROTOCOL_BLOB,
            "source_sha256":snapshot["source_sha256"],"result":result,
            "result_sha256":sha(canonical(result)),"observations":timing}


def receipt(snapshot=None):
    if snapshot is None:
        snapshot=source_snapshot()
    record=experiment(snapshot)
    record["provenance"]=execution_provenance(snapshot)
    require_snapshot(snapshot)
    return canonical(record)


def create(path):
    snapshot = source_snapshot()
    data = receipt(snapshot)
    if len(data) > MAX_RECEIPT:
        raise ValueError("receipt exceeds bound")
    if path.name in ("", ".", ".."):
        raise ValueError("expected a receipt filename")
    # All operations refer to the originally opened directory inode, even
    # if its pathname is subsequently renamed or replaced.
    with archive.source_write_lock():
        require_snapshot(snapshot)
        return publish(path, data, snapshot)


def identity(info):
    return info.st_dev,info.st_ino


def require_destination(path,directory,fd=None):
    try:
        parent_ok=identity(path.parent.stat())==identity(os.fstat(directory))
        file_ok=(fd is None or identity(path.lstat())==identity(os.fstat(fd)))
    except OSError:
        parent_ok=file_ok=False
    demand(parent_ok and file_ok,
           "requested receipt path no longer identifies publication directory/inode")


def publish(path, data, snapshot):
    # Linux procfs linkat follows the *open file*, not the temporary name.
    # Owner-controlled output directory excludes other unprivileged principals.
    directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        info=os.fstat(directory)
        demand(info.st_uid==os.geteuid() and not info.st_mode & (stat.S_IWGRP|stat.S_IWOTH),
               "receipt output directory must be owner-controlled and not group/world writable")
        require_destination(path,directory)
        fd,name=open_temp(directory)
        try:
            try:
                with os.fdopen(fd,"wb",closefd=False) as stream:
                    stream.write(data)
                    stream.flush()
                    os.fsync(stream.fileno())
                require_snapshot(snapshot)
                require_destination(path,directory)
                # src_dir_fd forces linkat with AT_SYMLINK_FOLLOW; the
                # descriptor stays open through final destination validation.
                os.link(f"/proc/self/fd/{fd}",path.name,src_dir_fd=directory,
                        dst_dir_fd=directory,follow_symlinks=True)
                try:
                    os.fsync(directory)
                except OSError as exc:
                    raise OSError("receipt published in opened directory; "
                                  "directory durability unconfirmed: "+path.name) from exc
            finally:
                try:
                    # Do not unlink a replacement entry that is not our inode.
                    if identity(os.stat(name,dir_fd=directory,follow_symlinks=False))==identity(os.fstat(fd)):
                        os.unlink(name,dir_fd=directory)
                except FileNotFoundError:
                    pass
                except OSError as exc:
                    print(f"QADA-OPT-001: warning: temporary cleanup failed: {name}: {exc}",
                          file=sys.stderr)
            try:
                require_snapshot(snapshot)
                require_destination(path,directory,fd)
            except (ValueError,OSError) as exc:
                raise ValueError("receipt published under recorded source in opened "
                                 "directory; requested path or source changed; "
                                 f"preserve inode {identity(os.fstat(fd))}") from exc
        finally:
            os.close(fd)
    finally:
        os.close(directory)
    return sha(data)


def verify(path):
    with path.open("rb") as stream:
        raw=stream.read(MAX_RECEIPT+1)
    require(len(raw)<=MAX_RECEIPT,"receipt exceeds bound")
    try:
        recorded=json.loads(raw)
    except (ValueError,RecursionError) as exc:
        raise ValueError("invalid receipt JSON") from exc
    require(type(recorded) is dict,"invalid receipt object")
    snapshot=source_snapshot()
    validate_provenance(recorded.get("provenance"),snapshot)
    expected=experiment(snapshot)
    expected["provenance"]=recorded["provenance"]
    validate_observations(recorded.get("observations"),expected["observations"])
    expected["observations"]=recorded["observations"]
    require_snapshot(snapshot)
    require(canonical(expected)==raw,"receipt differs from complete semantic replay")
    return sha(raw)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="command",required=True)
    for name in ("create","verify"):
        sub.add_parser(name).add_argument("path",type=Path)
    sub.add_parser("summary")
    args=parser.parse_args()
    try:
        if args.command=="summary":
            r=experiment()
            print(canonical(r["result"]).decode("ascii"),end="")
        elif args.command=="create":
            print(create(args.path))
        else:
            print(verify(args.path))
    except (OSError,ValueError,subprocess.SubprocessError) as exc:
        parser.exit(1,f"QADA-OPT-001: {exc}\n")


if __name__=="__main__":
    main()
