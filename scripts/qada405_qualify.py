#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""QADA-405 persistence ablations, independent audit, and source-bound replay."""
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
from dec import joint,spacetime as st,geometry as geo,geometry_eval as ge
from dec import persistence as ps,persistence_eval as pe
from dec.spacetime_eval import HistoryEvaluator,check_search
from dec.joint_search import Decoder as SpatialDecoder
import qada404_qualify as previous

BASELINE="a14769f1da497ecac8c66e8359acebafceadf46e"
PROTOCOL=ROOT/"fixtures/qada405_protocol.json"
PROTOCOL_BLOB="9fc09d6aced19cdd05901094fa4337dd9b97c586"
MAX_RECEIPT=4_000_000
SOURCES=("scripts/qada405_qualify.py","tests/test_qada405.py",
         "fixtures/qada405_protocol.json","research/QADA405_PROTOCOL.md",
         "docs/QADA405_PERSISTENT_DECODER.md","dec/persistence.py","dec/persistence_eval.py",
         ".github/workflows/qada405.yml")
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
    require(previous.previous.opt.workers.blob(raw)==PROTOCOL_BLOB,"frozen persistence protocol changed")
    p=json.loads(raw)
    require(p["baseline"]==BASELINE,"baseline")
    for path,expected in p["frozen_blobs"].items():
        require(previous.previous.opt.workers.blob((ROOT/path).read_bytes())==expected,
                "frozen source changed: "+path)
    return p


def classification(counts,label):
    if sum(counts)<ps.MIN_SUPPORT:
        return "UNSUPPORTED"
    top=[k for k,v in zip(ps.CLASSES,counts) if v==max(counts)]
    if len(top)!=1:
        return "TIED"
    return "CORRECT" if top[0]==label else "INCORRECT"


def analyze():
    p=protocol()
    temporal=previous.previous
    bun,timer,identity=temporal.runtime()
    start=time.perf_counter_ns()
    history=pe.train()
    archive_sha=history.identity
    summary=pe.archive_summary(history)
    training_ns=time.perf_counter_ns()-start
    require(summary["rows"]==p["training_rows"] and summary["models"]==p["training_models"],
            "training inventory")
    models=tuple((c,g,t) for c,g,t in ge.inventory() if g!="control")
    require([[c.name,g] for c,g,_ in models]==p["evaluation_models"],"evaluation inventory")
    training_names=set(summary["models"])
    reports={}
    timings={"training_ns":training_ns}
    groups={}
    for code,group,horizon in models:
        start=time.perf_counter_ns()
        require((code.name in training_names)==(group=="development"),"family split")
        geometry=geo.consecutive(code)
        decoder=geo.Decoder(code,geometry)
        persistent=ps.Decoder(decoder,history)
        lab=HistoryEvaluator(code,horizon)
        oracle=ge.EventOracle(lab)
        spatial=SpatialDecoder(code)
        frames=tuple(pe.evaluation_samples(lab,geometry.pairs))
        require(len(frames)==p["samples_per_model"] and Counter(f[0] for f in frames)==
                {label:6 for label in ps.CLASSES},"evaluation class inventory")
        keys=tuple(sorted({f[1] for f in frames},key=lambda o:(o.noisy,o.terminal)))
        archived={r.observation for r in history.rows if r.code_sha256==code.identity}
        overlap={o for o in keys if o in archived}
        invalid=temporal.impossible_terminal(code)
        contradiction=(st.Observation(((0,)*len(code.rows),)*horizon,invalid)
                       if invalid is not None else None)
        require(contradiction not in keys,"impossible terminal in physical cohort")
        requested=keys+((contradiction,) if contradiction is not None else ())
        work=Counter()
        times={"prepare_ns":time.perf_counter_ns()-start,"reference_ns":0,
               "python_batch_ns":0,"bun_batch_ns":0,"search_ns":0,"evaluation_ns":0}
        spatial_reqs={s:joint.prepare(code,s) for s in sorted({o.terminal for o in requested})}
        spatial_traces=temporal.batch_traces(tuple(spatial_reqs.items()),bun,timer,work,times,"spatial")
        terminals={}
        start=time.perf_counter_ns()
        for target,req in spatial_reqs.items():
            r,search=spatial.select(target,req,spatial_traces[target],"joint_osd")
            temporal.previous.check_search(code,target,req,r,search,lab.ev)
            terminals[target]=answer(code,"terminal_only",target,r.status,r.correction)
        times["search_ns"]+=time.perf_counter_ns()-start
        reqs={o:st.prepare(code,o) for o in requested}
        traces=temporal.batch_traces(tuple(reqs.items()),bun,timer,work,times,"temporal")
        tables={k:{} for k in p["policies"]}
        details_by_obs={}
        digest=hashlib.sha256()
        for obs,req in reqs.items():
            start=time.perf_counter_ns()
            base,search,pool,events=decoder.pool(obs,req,traces[obs])
            check_search(lab,obs,base,search)
            expected_events=oracle.histories(obs)
            require(set(events)==expected_events and len(events)==len(expected_events)
                    and set(pool)==expected_events|{s for _,_,s in search["ranked"]},
                    "shared pool inventory")
            geometry_result,geometry_detail=decoder.select(obs,pool,"pool_geometry")
            ge.check_selection(lab,obs,pool,geometry.pairs,geometry_result,geometry_detail)
            tables["terminal_only"][obs]=terminals[obs.terminal]
            tables["spacetime_osd"][obs]=base
            tables["pool_geometry"][obs]=geometry_result
            work["candidate_pool_total"]+=len(pool)
            details={}
            for policy in ps.POLICIES:
                r,detail=persistent.select(obs,pool,policy)
                pe.check_selection(lab,obs,pool,geometry.pairs,history,geometry_result,policy,r,detail)
                tables[policy][obs]=r
                details[policy]=detail
                work[policy+"_ranked_candidates"]+=len(detail["ranked"])
                work[policy+"_unsupported_targets"]+=detail["abstained"]
                work[policy+"_changed_coset_targets"]+=detail["changed_coset"]
                work[policy+"_accepted_changed_coset_targets"]+=detail["changed_coset"] and r.status=="FOUND"
                work[policy+"_refused_targets"]+=r.status!="FOUND"
                if geometry_result.status!="FOUND":
                    require(r.status==geometry_result.status,"baseline refusal weakened")
                if policy=="guarded_history" and r.status=="FOUND":
                    require(geometry_result.status=="FOUND" and
                        lab.ev.classify(tuple((a-b)%code.p for a,b in zip(
                            r.correction,geometry_result.correction)))==
                        "STABILIZER_EQUIVALENT_SUCCESS","guarded policy changed coset")
            if obs==contradiction:
                require(all(v[obs].status!="FOUND" for v in tables.values()),
                        "impossible terminal accepted")
                work["contradictory_terminal_refused"]+=1
            details_by_obs[obs]={policy:{"counts":d["counts"],"support":d["support"],
                "abstained":d["abstained"],"changed_coset":d["changed_coset"],"reason":d["reason"]}
                for policy,d in details.items()}
            digest.update(canonical({"noisy":obs.noisy,"terminal":obs.terminal,
                "trace":traces[obs],"terminal_trace":spatial_traces[obs.terminal],
                "baseline_search":search,"events":events,"pool":pool,"geometry":geometry_detail,
                "history":details,"results":{k:v[obs].record() for k,v in tables.items()}}))
            times["search_ns"]+=time.perf_counter_ns()-start
        start=time.perf_counter_ns()
        evaluated=temporal.outcomes(lab,frames,tables)
        paired={}
        predictions={}
        for label,obs,net,count in frames:
            original=lab.classify(net,obs,tables["pool_geometry"][obs])[0]
            for policy in ps.POLICIES:
                actual=lab.classify(net,obs,tables[policy][obs])[0]
                paired.setdefault(policy,Counter())[original+" -> "+actual]+=count
                d=details_by_obs[obs][policy]
                predictions.setdefault(policy,Counter())[classification(d["counts"],label)]+=count
                work[policy+"_unsupported_frames"]+=count*d["abstained"]
                work[policy+"_coset_change_refused_frames"]+=count*(d["reason"]=="COSET_CHANGE_REFUSED")
                if policy=="guarded_history" and actual!="DETECTED_UNRESOLVED":
                    require(actual==original,"guarded outcome differs from admitted baseline")
        evaluated["paired_geometry"]=paired
        evaluated["fault_class_prediction"]=predictions
        times["evaluation_ns"]=time.perf_counter_ns()-start
        reports[code.name]={"definition":code.definition(),"code_sha256":code.identity,
            "family_group":group,"horizon":horizon,"observed_keys":len(keys),
            "same_code_training_overlap_keys":len(overlap),
            "same_code_training_overlap_frames":sum(count for _,obs,_,count in frames if obs in overlap),
            "work":dict(work),"cohort":evaluated,"transcript_sha256":digest.hexdigest()}
        timings[code.name]=times
        totals=groups.setdefault(group,{})
        for policy,r in evaluated["aggregate"].items():
            totals.setdefault(policy,Counter()).update(r["counts"])
    require(history.identity==archive_sha and temporal.runtime()[2]==identity,
            "archive or runtime changed during qualification")
    timings["python_peak_rss_kib"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    timings["child_peak_rss_kib"]=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    return {"models":reports,"groups":groups,"runtime":identity,"donors":p["donors"],
            "training_archive":history.record(),"training_archive_sha256":archive_sha,
            "training_summary":summary,"donor_scope":"STATIC_SOURCE_INSPECTION_ONLY",
            "correctness":"MATCHED_BOUNDED_PERSISTENCE_PASS","authority":"NONE",
            "promotion":"DEFERRED","proof":"NOT_EVALUATED",
            "prior":"BOUNDED_OBSERVATION_CONDITIONED_FREQUENCY",
            "qada304_promotion":"NEGATIVE_PRESERVED","qada307_promotion":"NEGATIVE_PRESERVED",
            "qada404_promotion":"DEFERRED"},timings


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
    for name in ("dec.persistence","dec.persistence_eval","qada404_qualify"):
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
    return {"schema":"qada405-v1","baseline":BASELINE,"protocol_blob":PROTOCOL_BLOB,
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
                    print(f"QADA-405: warning: temporary cleanup failed: {name}: {exc}",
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
        parser.exit(1,f"QADA-405: {exc}\n")


if __name__=="__main__":
    main()
