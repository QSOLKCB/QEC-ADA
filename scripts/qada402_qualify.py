#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Joint Pauli qualification, independent weighted census and semantic replay."""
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
from dec.joint import BINARY,prepare,reference,native
from dec.joint_search import Decoder
from dec.bp import BINARY as SPLIT_BINARY,decode as split_decode
from dec.bp_models import models
from dec.models import fixed
from dec.evaluator import Evaluator
from dec.reference import exact_candidates,radius_candidates
import qada401_qualify as previous

BASELINE="20b25b176c8f718eeb37116198ccf5b8511138b4"
PROTOCOL=ROOT/"fixtures/qada402_protocol.json"
PROTOCOL_BLOB="77500a564ab195c676e3129233f1d7fca5436fab"
AMENDMENT_BLOB="0646f68605e67a99becb14382ca7829975bcf317"
MAX_RECEIPT=4_000_000
SOURCES=("scripts/qada402_qualify.py","tests/test_qada402.py",
         "fixtures/qada402_protocol.json","research/QADA402_PROTOCOL.md",
         "research/QADA401_OWNER_RESULTS.md","docs/QADA402_JOINT_DECODER.md",
         "research/QADA402_AMENDMENT_A.md",
         "dec/joint.py","dec/joint_search.py","dec/qec_joint_cli.adb",
         "qec_ada.gpr",".github/workflows/validate.yml")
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
    require(previous.previous.blob(raw)==PROTOCOL_BLOB,"frozen joint protocol changed")
    require(previous.previous.blob((ROOT/"research/QADA402_AMENDMENT_A.md").read_bytes())
            ==AMENDMENT_BLOB,"frozen amendment changed")
    p=json.loads(raw)
    require(p["baseline"]==BASELINE,"wrong baseline")
    for path,expected in p["frozen_blobs"].items():
        require(previous.previous.blob((ROOT/path).read_bytes())==expected,
                "frozen source changed: "+path)
    return p


def inventory():
    old=models()
    return (*old[:3],fixed(),*old[3:])


def higher(code):
    for i in range(32):
        raw=hashlib.sha256(f"qada402-frozen-v1:{code.name}:{i}".encode("ascii")).digest()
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


def exact_weighted(code,priors):
    """Evaluator-side exhaustive correction census, no candidate search imports."""
    ev=Evaluator(code)
    require(ev.small_span is not None,"exact oracle requires explicit small stabilizer span")
    table={}
    p,n=code.p,code.n
    for v in exact_candidates(code):
        target=tuple(-s%p for s in ev.measured(v))
        cost=sum(priors[i][p*v[i]+v[n+i]] for i in range(n))
        old=table.get(target)
        if old is None or cost<old[0]:
            table[target]=(cost,v,False)
        elif cost==old[0]:
            diff=tuple((a-b)%p for a,b in zip(v,old[1]))
            table[target]=(cost,old[1],old[2] or diff not in ev.small_span)
    return table


def exact_result(code,target,table):
    row=table.get(target)
    if row is None:
        return answer(code,"exact_joint_small",target,"NO_REPRESENTATIVE")
    return answer(code,"exact_joint_small",target,"AMBIGUOUS" if row[2] else "FOUND",
                  None if row[2] else row[1])


def check_search(code,target,req,result,search,ev):
    """Independent feasibility, original cost and best-coset verification."""
    p,n=code.p,code.n
    wanted=tuple(-s%p for s in target)
    unique=set()
    for _,v,feasible in search["attempts"]:
        require(feasible==(ev.measured(v)==wanted),"attempt feasibility mismatch")
        if feasible:
            unique.add(v)
    ranked=tuple(sorted((sum(req.priors[i][p*v[i]+v[n+i]] for i in range(n)),v)
                        for v in unique))
    require(ranked==search["ranked"],"candidate inventory or score mismatch")
    if not ranked:
        require(result.status=="UNRESOLVED" and search["best_cost"] is None
                and result.correction is None,"empty search admission")
        return
    cost,first=ranked[0]
    require(search["best_cost"]==cost,"best cost mismatch")
    conflict=any(ev.classify(tuple((a-b)%p for a,b in zip(v,first)))!="STABILIZER_EQUIVALENT_SUCCESS"
                 for c,v in ranked if c==cost and v!=first)
    require(result.status==("AMBIGUOUS" if conflict else "FOUND")
            and result.correction==(None if conflict else first),"logical coset admission mismatch")


def analyze():
    p=protocol()
    codes=inventory()
    require([c.name for c in codes]==p["models"],"model inventory")
    binaries={str(b.relative_to(ROOT)):sha(b.read_bytes()) for b in (BINARY,SPLIT_BINARY)}
    reports={}
    timings={}
    for index,code in enumerate(codes):
        small=index<4
        ev=Evaluator(code)
        if small:
            errors=tuple(exact_candidates(code))
            targets=tuple(product(range(code.p),repeat=len(code.rows)))
        else:
            rad=tuple(radius_candidates(code))
            errors=(rad[0],*(rad[1+i*(len(rad)-1)//16] for i in range(16)),*higher(code))
            targets=tuple(sorted({ev.measured(e) for e in errors}|
                                {(1,)+(0,)*(len(code.rows)-1)}))
        priors=((0,)+(6,)*(code.p**2-1),)*code.n
        start=time.perf_counter_ns()
        decoder=Decoder(code)
        exact=exact_weighted(code,priors) if small else None
        times={"prepare_ns":time.perf_counter_ns()-start,
               "reference_ns":0,"joint_native_ns":0,"search_ns":0,"split_native_ns":0}
        tables={k:{} for k in ("split_bp","radius_one","joint_bp","joint_osd")}
        if small:
            tables["exact_joint_small"]={}
        counter=Counter()
        digest=hashlib.sha256()
        for target in targets:
            req=prepare(code,target,priors)
            start=time.perf_counter_ns()
            ref=reference(req)
            times["reference_ns"]+=time.perf_counter_ns()-start
            start=time.perf_counter_ns()
            got=native(req)
            times["joint_native_ns"]+=time.perf_counter_ns()-start
            require((got["status"],got["trace"])==(ref["status"],ref["trace"]),
                    "complete joint trace mismatch: "+code.name)
            counter["matched_targets"]+=1
            counter["joint_residue_pairs"]+=got["work"]
            counter["reference_residue_pairs"]+=ref["work"]
            counter["rounds"]+=req.rounds
            period=previous.recurrence(got["trace"])
            if period:
                counter["fixed_point_targets" if period==1 else "cyclic_targets"]+=1
            start=time.perf_counter_ns()
            split,_=split_decode(code,target,"native",rounds=12)
            tables["split_bp"][target]=answer(code,"split_bp",target,split.status,split.correction)
            times["split_native_ns"]+=time.perf_counter_ns()-start
            tables["radius_one"][target]=decoder.radius.decode(target)
            searches={}
            for policy in ("joint_bp","joint_osd"):
                start=time.perf_counter_ns()
                result,search=decoder.select(target,req,got,policy)
                times["search_ns"]+=time.perf_counter_ns()-start
                check_search(code,target,req,result,search,ev)
                searches[policy]=search
                tables[policy][target]=result
                counter[policy+"_attempts"]+=len(search["attempts"])
                counter[policy+"_unique_feasible"]+=len(search["ranked"])
                if exact is not None:
                    oracle=exact.get(target)
                    cost=search["best_cost"]
                    require(cost is None or (oracle is not None and cost>=oracle[0]),
                            "candidate beats exhaustive minimum")
                    if oracle is not None and cost==oracle[0]:
                        counter[policy+"_exact_minimum"]+=1
                        if oracle[2] and result.status=="FOUND":
                            counter[policy+"_missed_global_ambiguity"]+=1
                        if not oracle[2]:
                            require(result.status=="FOUND" and ev.classify(tuple(
                                (a-b)%code.p for a,b in zip(result.correction,oracle[1])))==
                                "STABILIZER_EQUIVALENT_SUCCESS","exact optimum coset mismatch")
                    elif oracle is not None:
                        counter[policy+"_minimum_not_reached"]+=1
            if exact is not None:
                tables["exact_joint_small"][target]=exact_result(code,target,exact)
            digest.update(canonical({"target":target,"trace":got["trace"],"search":searches,
                                      "results":{k:v[target].record() for k,v in tables.items()}}))
        start=time.perf_counter_ns()
        cohort=previous.previous.evaluate_cohort(code,errors,tables,ev)
        times["evaluation_ns"]=time.perf_counter_ns()-start
        reports[code.name]={"definition":code.definition(),"code_sha256":code.identity,
                            "logical_sites":code.logical_sites,"target_count":len(targets),
                            "work":dict(counter),"trace_search_sha256":digest.hexdigest(),
                            "cohort":cohort}
        timings[code.name]=times
    require(binaries=={str(b.relative_to(ROOT)):sha(b.read_bytes()) for b in (BINARY,SPLIT_BINARY)},
            "binary changed during experiment")
    timings["python_peak_rss_kib"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    timings["child_peak_rss_kib"]=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    return {"models":reports,"binary_sha256":binaries,
            "correctness":"MATCHED_BOUNDED_TRACE_AND_SEARCH_PASS","authority":"NONE",
            "promotion":"DEFERRED","proof":"NOT_EVALUATED",
            "qada104_promotion":"NEGATIVE_PRESERVED","qada307_promotion":"NEGATIVE_PRESERVED",
            "qada401_reuse_promotion":"DEFERRED"},timings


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
    for name in ("dec.joint","dec.joint_search","qada401_qualify","qada400_qualify"):
        module=sys.modules[name]
        path=str(Path(module.__file__).resolve().relative_to(ROOT))
        require(hashes[path]==module.LOADED_SHA,"loaded source mismatch: "+name)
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
    return {"schema":"qada402-v1","baseline":BASELINE,"protocol_blob":PROTOCOL_BLOB,
            "amendment_blob":AMENDMENT_BLOB,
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
                    print(f"QADA-402: warning: temporary cleanup failed: {name}: {exc}",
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
        parser.exit(1,f"QADA-402: {exc}\n")


if __name__=="__main__":
    main()
