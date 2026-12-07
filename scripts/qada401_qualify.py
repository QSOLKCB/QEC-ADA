#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""QADA-401 matched sparse BP trace qualification and source-bound replay."""
import argparse
from collections import Counter
import hashlib
from itertools import product
import json
import os
from pathlib import Path
import resource
import stat
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from dec.interface import answer,canonical,require,loaded_source
from dec.bp import BINARY,prepare,reference,native,satisfied
from dec.bp_models import models
from dec.evaluator import Evaluator
from dec.reference import PreparedDecoder,radius_candidates,exact_candidates
import qada400_qualify as previous

BASELINE="f0546e698dad5d4f0f5e563a063a61c0a3ab69a2"
PROTOCOL=ROOT/"fixtures/qada401_protocol.json"
PROTOCOL_BLOB="4e7913f724f2a0cea119b085efddf25b5552d984"
MAX_RECEIPT=4_000_000
SOURCES=("scripts/qada401_qualify.py","tests/test_qada401.py",
         "fixtures/qada401_protocol.json","research/QADA401_PROTOCOL.md",
         "docs/QADA401_BELIEF_PROPAGATION.md","dec/bp.py","dec/bp_models.py",
         "dec/qec_bp_cli.adb","qec_ada.gpr",".github/workflows/validate.yml")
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
    require(previous.blob(raw)==PROTOCOL_BLOB,"frozen BP protocol changed")
    p=json.loads(raw)
    require(p["baseline"]==BASELINE,"wrong baseline")
    for path,expected in p["frozen_blobs"].items():
        require(previous.blob((ROOT/path).read_bytes())==expected,"frozen source changed: "+path)
    return p


def higher(code):
    for i in range(32):
        raw=hashlib.sha256(f"qada401-frozen-v1:{code.name}:{i}".encode("ascii")).digest()
        positions=[]
        for j in range(2+i%3):
            site=raw[j]%code.n
            while site in positions:
                site=(site+1)%code.n
            positions.append(site)
        e=[0]*(2*code.n)
        for j,site in enumerate(positions):
            e[site],e[code.n+site]=divmod(1+raw[8+j]%(code.p**2-1),code.p)
        yield tuple(e)


def recurrence(trace):
    seen={}
    for step in range(len(trace)//3):
        state=(trace[3*step].split()[2],trace[3*step+1],trace[3*step+2])
        if state in seen:
            return step-seen[state]
        seen[state]=step
    return 0


def accounting(request,transcript,reuse):
    # Reconstruct eligible exact-input hits from independently matched V2C
    # traces. Count each residue pair visited, not just successful minima.
    width=2*request.p
    counts=[sum(bool(x) for x in row) for row in request.rows]
    slices=[]
    offset=1
    for d in counts:
        if d:
            slices.append((offset,offset+width*d,d))
            offset+=width*d
    hits=misses=work=0
    previous_inputs=None
    for step in range(transcript["rounds"]):
        row=transcript["trace"][3*step+1]
        inputs=tuple(row[a:b] for a,b,_ in slices)
        for j,(_,_,d) in enumerate(slices):
            if reuse and previous_inputs is not None and inputs[j]==previous_inputs[j]:
                hits+=1
            else:
                misses+=1
                work+=3*d*request.p**2
        previous_inputs=inputs
    require((hits,misses,work)==tuple(transcript[k] for k in ("hits","misses","work")),
            "native reuse accounting mismatch")


def result_for(code,target,trace,policy):
    return answer(code,policy,target,trace["status"],
                  trace["hard"] if trace["status"]=="FOUND" else None)


def analyze():
    p=protocol()
    codes=models()
    require([c.name for c in codes]==p["models"],"cohort inventory")
    executable=sha(BINARY.read_bytes())
    reports={}
    timings={}
    for index,code in enumerate(codes):
        small=index<3
        evaluator=Evaluator(code)
        errors=tuple(exact_candidates(code)) if small else (
            *radius_candidates(code),*higher(code))
        targets=(tuple(product(range(code.p),repeat=len(code.rows))) if small else
                 tuple(sorted({evaluator.measured(e) for e in errors}|
                              {(1,)+(0,)*(len(code.rows)-1)})))
        tables={k:{} for k in ("native","reuse","radius_one")}
        if small:
            tables["exact_small"]={}
        start=time.perf_counter_ns()
        radius=PreparedDecoder(code,"radius_one")
        exact=PreparedDecoder(code,"exact_small") if small else None
        timings[code.name]={"baseline_prepare_ns":time.perf_counter_ns()-start,
                           "reference_ns":0,"native_ns":0,"reuse_ns":0}
        counter=Counter()
        trace_hash=hashlib.sha256()
        for target in targets:
            request=prepare(code,target,p["rounds"])
            require(request is not None,"CSS fixture rejected")
            start=time.perf_counter_ns()
            ref=reference(request)
            timings[code.name]["reference_ns"]+=time.perf_counter_ns()-start
            counter["reference_residue_pairs"]+=ref["work"]
            # Same inputs, alternating by model. Each native call includes
            # process startup, graph preparation, trace I/O and parsing.
            for policy in (("native","reuse") if index%2==0 else ("reuse","native")):
                start=time.perf_counter_ns()
                got=native(request,policy)
                timings[code.name][policy+"_ns"]+=time.perf_counter_ns()-start
                require(all(got[k]==ref[k] for k in ("status","rounds","hard","trace")),
                        "complete trace mismatch: "+code.name)
                accounting(request,got,policy=="reuse")
                counter[policy+"_residue_pairs"]+=got["work"]
                counter[policy+"_hits"]+=got["hits"]
                counter[policy+"_misses"]+=got["misses"]
                tables[policy][target]=result_for(code,target,got,policy)
            counter["matched_targets"]+=1
            counter["rounds"]+=ref["rounds"]
            counter["trace_lines"]+=len(ref["trace"])
            period=recurrence(ref["trace"])
            if period:
                counter["fixed_points" if period==1 else "cycles"]+=1
            trace_hash.update(canonical({"target":target,"status":ref["status"],
                                         "trace":ref["trace"]}))
            tables["radius_one"][target]=radius.decode(target)
            if exact is not None:
                tables["exact_small"][target]=exact.decode(target)
        start=time.perf_counter_ns()
        outcomes=previous.evaluate_cohort(code,errors,tables,evaluator)
        timings[code.name]["evaluation_ns"]=time.perf_counter_ns()-start
        require(outcomes["policies"]["native"]["outcomes"]==
                outcomes["policies"]["reuse"]["outcomes"],"reuse logical outcome mismatch")
        reports[code.name]={"definition":code.definition(),"code_sha256":code.identity,
                            "logical_sites":code.logical_sites,
                            "edges":len(prepare(code,targets[0]).edges),
                            "target_count":len(targets),"trace_sha256":trace_hash.hexdigest(),
                            "work":dict(counter),"cohort":outcomes}
    require(sha(BINARY.read_bytes())==executable,"binary changed during experiment")
    timings["python_peak_rss_kib"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    timings["child_peak_rss_kib"]=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    return {"models":reports,"binary_sha256":executable,
            "correctness":"MATCHED_BOUNDED_TRACE_PASS","authority":"NONE",
            "reuse_promotion":"DEFERRED","proof":"NOT_EVALUATED",
            "qada104_promotion":"NEGATIVE_PRESERVED",
            "qada307_promotion":"NEGATIVE_PRESERVED"},timings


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
    for name in ("dec.bp","dec.bp_models"):
        module=sys.modules[name]
        path=str(Path(module.__file__).resolve().relative_to(ROOT))
        require(hashes[path]==module.LOADED_SHA,"loaded decoder source mismatch")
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
    return {"schema":"qada401-v1","baseline":BASELINE,"protocol_blob":PROTOCOL_BLOB,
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
                    print(f"QADA-401: warning: temporary cleanup failed: {name}: {exc}",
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
    def observations_valid(a,b):
        if type(b) is dict:
            return type(a) is dict and set(a)==set(b) and all(
                observations_valid(a[k],v) for k,v in b.items())
        return type(a) is int and 0<=a<2**63
    require(observations_valid(recorded.get("observations"),expected["observations"]),
            "invalid descriptive observations")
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
        parser.exit(1,f"QADA-401: {exc}\n")


if __name__=="__main__":
    main()
