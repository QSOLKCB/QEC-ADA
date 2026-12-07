#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""QADA-404 matched geometry-aware cost ablation and family holdouts."""
import argparse
from collections import Counter
import hashlib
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
from dec import joint,spacetime as st,geometry as geo,geometry_eval as ev
from dec.spacetime_eval import HistoryEvaluator,check_search
from dec.joint_search import Decoder as SpatialDecoder
import qada403_qualify as previous

BASELINE="914fddec60edb6d4d583245e9166b5a25c0c6cfc"
PROTOCOL=ROOT/"fixtures/qada404_protocol.json"
PROTOCOL_BLOB="3eb27630a80aff6c27d3b1eef16496fc8b11ad3d"
MAX_RECEIPT=4_000_000
SOURCES=("scripts/qada404_qualify.py","tests/test_qada404.py",
         "fixtures/qada404_protocol.json","research/QADA404_PROTOCOL.md",
         "research/QADA403_OWNER_RESULTS.md","docs/QADA404_CORRELATION_ENGINE.md",
         "dec/geometry.py","dec/geometry_eval.py",".github/workflows/qada404.yml")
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
    require(previous.opt.workers.blob(raw)==PROTOCOL_BLOB,"frozen geometry protocol changed")
    p=json.loads(raw)
    require(p["baseline"]==BASELINE,"baseline")
    for path,expected in p["frozen_blobs"].items():
        require(previous.opt.workers.blob((ROOT/path).read_bytes())==expected,
                "frozen source changed: "+path)
    return p


def analyze():
    p=protocol()
    bun,timer,identity=previous.runtime()
    controls=ev.finite_controls()
    models=ev.inventory()
    require([[c.name,group,t] for c,group,t in models]==p["models"],"family inventory")
    reports={}
    timings={}
    group_counts={}
    for code,group,horizon in models:
        start=time.perf_counter_ns()
        geometry=geo.consecutive(code)
        decoder=geo.Decoder(code,geometry)
        lab=HistoryEvaluator(code,horizon)
        oracle=ev.EventOracle(lab)
        spatial=SpatialDecoder(code)
        if group=="control":
            exact,counts=ev.exact_census(lab,geometry.pairs)
            frames=tuple(("uniform_history_census",obs,net,count)
                         for (obs,net),count in counts.items())
        else:
            exact=None
            frames=tuple(ev.samples(lab,geometry.pairs))
            require(len(frames)==p["samples"] and Counter(f[0] for f in frames)==
                    {label:6 for label in ev.CLASSES},"fault class inventory")
        keys=tuple(sorted({f[1] for f in frames},key=lambda o:(o.noisy,o.terminal)))
        invalid=previous.impossible_terminal(code)
        contradiction=(st.Observation(((0,)*len(code.rows),)*horizon,invalid)
                       if invalid is not None else None)
        require(contradiction not in keys,"impossible terminal in physical cohort")
        requested=keys+((contradiction,) if contradiction is not None else ())
        work=Counter()
        time_record={"prepare_ns":time.perf_counter_ns()-start,
                     "reference_ns":0,"python_batch_ns":0,"bun_batch_ns":0,
                     "search_ns":0,"evaluation_ns":0}
        spatial_reqs={s:joint.prepare(code,s) for s in sorted({o.terminal for o in requested})}
        spatial_traces=previous.batch_traces(tuple(spatial_reqs.items()),bun,timer,work,time_record,"spatial")
        terminals={}
        start=time.perf_counter_ns()
        for target,req in spatial_reqs.items():
            r,search=spatial.select(target,req,spatial_traces[target],"joint_osd")
            previous.previous.check_search(code,target,req,r,search,lab.ev)
            terminals[target]=answer(code,"terminal_only",target,r.status,r.correction)
        time_record["search_ns"]+=time.perf_counter_ns()-start
        reqs={o:st.prepare(code,o) for o in requested}
        traces=previous.batch_traces(tuple(reqs.items()),bun,timer,work,time_record,"temporal")
        tables={k:{} for k in p["policies"] if k!="exact_geometry_small" or exact is not None}
        digest=hashlib.sha256()
        for obs,req in reqs.items():
            start=time.perf_counter_ns()
            base,search,pool,events=decoder.pool(obs,req,traces[obs])
            check_search(lab,obs,base,search)
            expected_events=oracle.histories(obs)
            require(set(events)==expected_events and len(events)==len(expected_events),
                    "event inventory mismatch")
            require(set(pool)==expected_events|{states for _,_,states in search["ranked"]},
                    "shared pool mismatch")
            work["candidate_pool_total"]+=len(pool)
            work["event_candidates"]+=len(events)
            work["spacetime_candidates"]+=len(search["ranked"])
            tables["terminal_only"][obs]=terminals[obs.terminal]
            tables["spacetime_osd"][obs]=base
            details={}
            for policy,pairs in zip(geo.POLICIES,((),geometry.pairs,geometry.scrambled())):
                r,detail=decoder.select(obs,pool,policy)
                ev.check_selection(lab,obs,pool,pairs,r,detail)
                tables[policy][obs]=r
                details[policy]=detail
                work[policy+"_ambiguous_targets"]+=r.status=="AMBIGUOUS"
            if exact is not None:
                tables["exact_geometry_small"][obs]=ev.oracle_result(lab,obs,exact)
                row=exact.get(obs)
                detail=details["pool_geometry"]
                r=tables["pool_geometry"][obs]
                cost=detail["best_cost"]
                require(cost is None or (row is not None and cost>=row[0]),"bounded pool beats exact history")
                if row is not None and cost==row[0]:
                    work["geometry_exact_minimum"]+=1
                    if row[2] and r.status=="FOUND":
                        work["geometry_missed_global_ambiguity"]+=1
                    if not row[2]:
                        require(r.status=="FOUND" and lab.ev.classify(tuple(
                            (a-b)%code.p for a,b in zip(r.correction,row[1])))==
                            "STABILIZER_EQUIVALENT_SUCCESS","exact geometry coset mismatch")
                elif row is not None:
                    work["geometry_minimum_not_reached"]+=1
            if obs==contradiction:
                require(all(v[obs].status!="FOUND" for v in tables.values()),
                        "impossible terminal accepted")
                work["contradictory_terminal_refused"]+=1
            digest.update(canonical({"noisy":obs.noisy,"terminal":obs.terminal,
                "trace":traces[obs],"terminal_trace":spatial_traces[obs.terminal],
                "baseline_search":search,"events":events,"pool":pool,"selection":details,
                "results":{k:v[obs].record() for k,v in tables.items()}}))
            time_record["search_ns"]+=time.perf_counter_ns()-start
        start=time.perf_counter_ns()
        evaluated=previous.outcomes(lab,frames,tables)
        # Paired same-pool ablation isolates scoring from candidate generation.
        paired={}
        for label,obs,net,count in frames:
            baseline=lab.classify(net,obs,tables["pool_independent"][obs])[0]
            for policy in ("pool_geometry","pool_scrambled"):
                actual=lab.classify(net,obs,tables[policy][obs])[0]
                paired.setdefault(policy,Counter())[baseline+" -> "+actual]+=count
        evaluated["paired_same_pool"]=paired
        time_record["evaluation_ns"]=time.perf_counter_ns()-start
        reports[code.name]={"definition":code.definition(),"code_sha256":code.identity,
            "family_group":group,"horizon":horizon,"pairs":geometry.pairs,
            "scrambled_pairs":geometry.scrambled(),"scramble_distinct":geometry.pairs!=geometry.scrambled(),
            "observed_keys":len(keys),"work":dict(work),"cohort":evaluated,
            "transcript_sha256":digest.hexdigest()}
        timings[code.name]=time_record
        grouped=group_counts.setdefault(group,{})
        for policy,r in evaluated["aggregate"].items():
            grouped.setdefault(policy,Counter()).update(r["counts"])
    require(previous.runtime()[2]==identity,"runtime changed during qualification")
    timings["python_peak_rss_kib"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    timings["child_peak_rss_kib"]=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    return {"models":reports,"groups":group_counts,"runtime":identity,"donors":p["donors"],
            "donor_scope":"STATIC_SOURCE_INSPECTION_ONLY","finite_controls":controls,
            "correctness":"MATCHED_BOUNDED_GEOMETRY_PASS","authority":"NONE",
            "promotion":"DEFERRED","proof":"NOT_EVALUATED",
            "prior":"SYNTHETIC_DISJOINT_PAIR_COST","qada403_promotion":"DEFERRED",
            "qada104_promotion":"NEGATIVE_PRESERVED","qada307_promotion":"NEGATIVE_PRESERVED"},timings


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
    for name in ("dec.geometry","dec.geometry_eval","qada403_qualify"):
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
    return {"schema":"qada404-v1","baseline":BASELINE,"protocol_blob":PROTOCOL_BLOB,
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
                    print(f"QADA-404: warning: temporary cleanup failed: {name}: {exc}",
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
        parser.exit(1,f"QADA-404: {exc}\n")


if __name__=="__main__":
    main()
