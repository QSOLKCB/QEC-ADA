#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""QADA-OPT-002 accelerated QADA-406 qualification, separate from decoder execution."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import resource
import statistics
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
from dec import adaptive as ad, adaptive_eval as ae
from dec import qualification_opt as qo
import qada406_qualify as reference_runner

BASELINE="d005519bd4c50a89afba606167c301a2bd2d21cb"
PROTOCOL=ROOT/"fixtures/qada_opt002_protocol.json"
PROTOCOL_BLOB="a5cee1eee47c8e0a41a15f41e38faf427c346f91"
MAX_RECEIPT=4_000_000
SOURCES=("scripts/qada_opt002.py","dec/qualification_opt.py","tests/test_qada_opt002.py",
         "fixtures/qada_opt002_protocol.json","research/QADA_OPT002_PROTOCOL.md",
         "docs/QADA_OPT002_QUALIFICATION.md",".github/workflows/qada-opt002.yml")
git,git_id=reference_runner.git,reference_runner.git_id
execution_provenance=reference_runner.execution_provenance
validate_provenance=reference_runner.validate_provenance
archive=reference_runner.archive
open_temp=reference_runner.open_temp
demand=require
sha=reference_runner.sha
blob=reference_runner.previous.previous.previous.opt.workers.blob
LOADED_SHA=loaded_source(__file__,sys._getframe().f_code)


def progress(message):
    print("OPT-002: "+message,file=sys.stderr,flush=True)


def protocol():
    raw=PROTOCOL.read_bytes()
    require(blob(raw)==PROTOCOL_BLOB,"frozen optimization protocol changed")
    p=json.loads(raw)
    require(p["baseline"]==BASELINE and p["reference_blob"]==
            p["frozen_blobs"][p["reference"]],"baseline identity")
    for path,expected in p["frozen_blobs"].items():
        require(blob((ROOT/path).read_bytes())==expected,"frozen source changed: "+path)
    return p


def analyze():
    p=reference_runner.protocol()
    temporal=reference_runner.previous.previous.previous
    bun,timer,identity=temporal.runtime()
    proof_controls=ae.cost_controls()
    start=time.perf_counter_ns()
    history=pe.train()
    require(history.identity==p["archive_sha256"],"owner archive seal mismatch")
    index=qo.HistoryIndex(history)
    timings={"training_ns":time.perf_counter_ns()-start}
    reports={}
    groups={}
    models=ge.inventory()
    require([[c.name,g,t] for c,g,t in models]==p["models"],"final model inventory")
    training_names={r.model for r in history.rows}
    for model_number,(code,group,horizon) in enumerate(models,1):
        progress(f"[{model_number}/{len(models)}] {code.name}: prepare")
        start=time.perf_counter_ns()
        require((code.name in training_names)==(group=="development"),"family split")
        geometry=geo.consecutive(code)
        decoder=geo.Decoder(code,geometry)
        candidate=ad.Decoder(decoder,history)
        lab=HistoryEvaluator(code,horizon)
        oracle=ge.EventOracle(lab)
        spatial=SpatialDecoder(code)
        if group=="control":
            exact,counts=ge.exact_census(lab,geometry.pairs)
            frames=tuple(("uniform_history_census",obs,net,count)
                         for (obs,net),count in counts.items())
        else:
            exact=None
            frames=tuple(ae.final_samples(lab,geometry.pairs))
            require(len(frames)==p["samples_per_model"] and Counter(f[0] for f in frames)==
                    {label:6 for label in ps.CLASSES},"final fault class inventory")
        keys=tuple(sorted({f[1] for f in frames},key=lambda o:(o.noisy,o.terminal)))
        zero=st.Observation(((0,)*len(code.rows),)*horizon,(0,)*len(code.rows))
        require(keys[0]==zero,"zero observation missing")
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
        progress(f"{code.name}: spatial native/reference traces ({len(spatial_reqs)})")
        spatial_traces=temporal.batch_traces(tuple(spatial_reqs.items()),bun,timer,work,times,"spatial")
        terminals={}
        start=time.perf_counter_ns()
        for target,req in spatial_reqs.items():
            r,search=spatial.select(target,req,spatial_traces[target],"joint_osd")
            temporal.previous.check_search(code,target,req,r,search,lab.ev)
            terminals[target]=answer(code,"terminal_only",target,r.status,r.correction)
        times["search_ns"]+=time.perf_counter_ns()-start
        reqs={o:st.prepare(code,o) for o in requested}
        progress(f"{code.name}: temporal native/reference traces ({len(reqs)})")
        traces=temporal.batch_traces(tuple(reqs.items()),bun,timer,work,times,"temporal")
        tables={k:{} for k in p["policies"] if k!="exact_geometry_small" or exact is not None}
        digest=hashlib.sha256()
        for number,(obs,req) in enumerate(reqs.items(),1):
            if number==1 or number%8==0 or number==len(reqs):
                progress(f"{code.name}: candidate and independent audit {number}/{len(reqs)}")
            start=time.perf_counter_ns()
            base,search,pool,events=decoder.pool(obs,req,traces[obs])
            check_search(lab,obs,base,search)
            expected_events=oracle.histories(obs)
            require(set(events)==expected_events and len(events)==len(expected_events)
                    and set(pool)==expected_events|{s for _,_,s in search["ranked"]},
                    "shared pool inventory")
            tables["terminal_only"][obs]=terminals[obs.terminal]
            tables["spacetime_osd"][obs]=base
            selections=qo.select_all(lab,decoder,obs,pool,index)
            details={}
            for policy,(r,d) in selections.items():
                tables[policy][obs]=r
                details[policy]=d
            geometry_result=tables["pool_geometry"][obs]
            r,d=candidate.select(obs,None if obs==zero else traces[obs],"adaptive_exact")
            ae.check_exact(lab,obs,geometry_result,r,d,req)
            tables["adaptive_exact"][obs]=r
            details["adaptive_exact"]=d
            work["adaptive_exact_matched_targets"]+=1
            work["adaptive_factor_calls"]+=d["native_calls"]
            if d["route"]=="ZERO_HISTORY":
                work["zero_route_targets"]+=1
                work["eliminated_residue_pairs"]+=traces[obs]["work"]
                work["eliminated_pool_candidates"]+=len(pool)
            r,d=candidate.select(obs,traces[obs],"adaptive_consensus")
            ae.check_consensus(lab,obs,geometry_result,base,tables["guarded_history"][obs],r,d)
            tables["adaptive_consensus"][obs]=r
            details["adaptive_consensus"]=d
            work["consensus_"+d["reason"]]+=1
            work["candidate_pool_total"]+=len(pool)
            if exact is not None:
                tables["exact_geometry_small"][obs]=ge.oracle_result(lab,obs,exact)
                row=exact.get(obs)
                score=details["pool_geometry"]["best_cost"]
                require(score is None or (row is not None and score>=row[0]),"pool beats exact history")
                if row is not None and score==row[0]:
                    work["geometry_exact_minimum"]+=1
                    if row[2] and geometry_result.status=="FOUND":
                        work["geometry_missed_global_ambiguity"]+=1
                    if not row[2]:
                        require(geometry_result.status=="FOUND" and lab.ev.classify(tuple(
                            (a-b)%code.p for a,b in zip(geometry_result.correction,row[1])))==
                            "STABILIZER_EQUIVALENT_SUCCESS","exact geometry coset mismatch")
                elif row is not None:
                    work["geometry_minimum_not_reached"]+=1
            if obs==contradiction:
                require(all(v[obs].status!="FOUND" for v in tables.values()),"impossible terminal accepted")
                work["contradictory_terminal_refused"]+=1
            digest.update(canonical({"noisy":obs.noisy,"terminal":obs.terminal,
                "trace":traces[obs],"terminal_trace":spatial_traces[obs.terminal],
                "baseline_search":search,"events":events,"pool":pool,"selection":details,
                "results":{k:v[obs].record() for k,v in tables.items()}}))
            times["search_ns"]+=time.perf_counter_ns()-start
        start=time.perf_counter_ns()
        progress(f"{code.name}: independent logical outcomes")
        evaluated=temporal.outcomes(lab,frames,tables)
        paired={}
        for label,obs,net,count in frames:
            baseline_outcome=lab.classify(net,obs,tables["pool_geometry"][obs])[0]
            for policy,table in tables.items():
                actual=lab.classify(net,obs,table[obs])[0]
                paired.setdefault(policy,Counter())[baseline_outcome+" -> "+actual]+=count
                if policy=="adaptive_exact":
                    require(actual==baseline_outcome,"adaptive exact changed logical outcome")
                if policy=="adaptive_consensus" and actual!="DETECTED_UNRESOLVED":
                    require(actual==baseline_outcome,"consensus changed admitted logical outcome")
        evaluated["paired_geometry"]=paired
        times["evaluation_ns"]=time.perf_counter_ns()-start
        perf_keys=keys[:p["performance_targets"]]
        progress(f"{code.name}: unchanged one-shot performance controls")
        times["performance"]=reference_runner.performance(candidate,decoder,perf_keys,tables["pool_geometry"],
                                         p["performance_repeats"])
        work["performance_targets"]=len(perf_keys)
        work["performance_baseline_native_calls"]=len(perf_keys)*p["performance_repeats"]
        work["performance_adaptive_native_calls"]=(len(perf_keys)-1)*p["performance_repeats"]
        work["performance_eliminated_residue_pairs"]=traces[zero]["work"]*p["performance_repeats"]
        reports[code.name]={"definition":code.definition(),"code_sha256":code.identity,
            "family_group":group,"horizon":horizon,"observed_keys":len(keys),
            "same_code_training_overlap_frames":sum(count for _,obs,_,count in frames if obs in overlap),
            "performance_observations":[{"noisy":o.noisy,"terminal":o.terminal} for o in perf_keys],
            "work":dict(work),"cohort":evaluated,"transcript_sha256":digest.hexdigest()}
        timings[code.name]=times
        progress(f'{code.name}: complete')
        totals=groups.setdefault(group,{})
        for policy,r in evaluated["aggregate"].items():
            totals.setdefault(policy,Counter()).update(r["counts"])
    require(history.identity==p["archive_sha256"] and temporal.runtime()[2]==identity and
            sha(ae.PROBE.read_bytes())==proof_controls["probe_sha256"],"runtime or archive changed")
    timings["python_peak_rss_kib"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    timings["child_peak_rss_kib"]=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    reference_runner.validate_performance(timings)
    return {"models":reports,"groups":groups,"runtime":identity,
            "training_archive":history.record(),"training_archive_sha256":history.identity,
            "cost_controls":proof_controls,"correctness":"MATCHED_ADAPTIVE_RELEASE_CANDIDATE_PASS",
            "authority":"NONE","promotion":"DEFERRED","proof":"SEPARATE_CI_REQUIRED",
            "release":"CANDIDATE_OWNER_REVIEW_REQUIRED",
            "qada104_promotion":"NEGATIVE_PRESERVED","qada304_promotion":"NEGATIVE_PRESERVED",
            "qada307_promotion":"NEGATIVE_PRESERVED","qada405_promotion":"DEFERRED",
            "noise_model":"PHENOMENOLOGICAL_PERFECT_TERMINAL"},timings



def source_snapshot():
    p=protocol()
    # Retain every historical loaded-source and provenance check.
    old=reference_runner.source_snapshot()
    commit=old["commit"]
    hashes=dict(old["source_sha256"])
    for path in sorted(set(SOURCES)|set(p["frozen_blobs"])):
        raw=(ROOT/path).read_bytes()
        if path in hashes:
            require(hashes[path]==sha(raw),"source differs: "+path)
        else:
            require(raw==git("cat-file","blob",commit+":"+path),"source differs: "+path)
            hashes[path]=sha(raw)
    require(hashes[SOURCES[0]]==LOADED_SHA and hashes[SOURCES[1]]==qo.LOADED_SHA,
            "loaded optimized source mismatch")
    require(git_id("HEAD")==commit and git_id("HEAD^{tree}")==old["tree"],"Git HEAD changed")
    return {**old,"source_sha256":hashes}


def require_snapshot(snapshot):
    require(source_snapshot()==snapshot,"source snapshot changed")


def work_inventory(result):
    # Exact loop inventory of the replaced seven-policy lane, NOT whole-run
    # counts. Other decoder and evaluator reconstruction gates are unchanged.
    candidates=sum(m["work"]["candidate_pool_total"] for m in result["models"].values())
    targets=sum(m["work"]["adaptive_exact_matched_targets"] for m in result["models"].values())
    return {"targets":targets,"pool_entries":candidates,
            "baseline_reconstructions_per_side":7*candidates,
            "optimized_reconstructions_per_side":candidates,
            "removed_reconstructions_both_sides":12*candidates,
            "scope":"SEVEN_POLICY_LANE_ONLY"}


def compare(repeat=1):
    require(type(repeat) is int and 1<=repeat<=3,"compare repeat bound")
    progress("verify committed source snapshot")
    snapshot=source_snapshot()
    baseline_bytes=None
    trials=[]
    result=None
    for i in range(repeat):
        trial={}
        for name in (("reference","optimized") if i%2==0 else ("optimized","reference")):
            progress(f"A/B pair {i+1}/{repeat}: {name} analyze")
            start=time.perf_counter_ns()
            result,observations=(reference_runner.analyze() if name=="reference" else analyze())
            elapsed=time.perf_counter_ns()-start
            raw=canonical(result)
            if baseline_bytes is None:
                baseline_bytes=raw
            require(raw==baseline_bytes,"complete QADA-406 semantic result mismatch")
            trial[name]={"analyze_ns":elapsed,
                         "search_ns":sum(observations[m]["search_ns"] for m in result["models"])}
            progress(f"A/B pair {i+1}/{repeat}: {name} complete ({elapsed/1e9:.3f}s)")
        trials.append(trial)
    require_snapshot(snapshot)
    return {"schema":"qada-opt002-comparison-v1","commit":snapshot["commit"],
            "tree":snapshot["tree"],"source_sha256":snapshot["source_sha256"],
            "result_sha256":sha(baseline_bytes),"equivalence":"COMPLETE_RESULT_BYTES_MATCH",
            "work":work_inventory(result),"trials":trials,
            "medians_ns":{name:{k:int(statistics.median(t[name][k] for t in trials))
                       for k in ("analyze_ns","search_ns")} for name in ("reference","optimized")},
            "timing_scope":"ANALYZE_ONLY_DESCRIPTIVE","promotion":"DEFERRED"}


def experiment(snapshot=None):
    if snapshot is None:
        snapshot=source_snapshot()
    require_snapshot(snapshot)
    progress("start accelerated qualification")
    result,timing=analyze()
    progress("all models complete; verify source identity")
    require_snapshot(snapshot)
    return {"schema":"qada-opt002-v1","baseline":BASELINE,"protocol_blob":PROTOCOL_BLOB,
            "source_sha256":snapshot["source_sha256"],"result":result,
            "result_sha256":sha(canonical(result)),"optimization":work_inventory(result),
            "observations":timing}


def receipt(snapshot=None):
    if snapshot is None:
        snapshot=source_snapshot()
    record=experiment(snapshot)
    record["provenance"]=execution_provenance(snapshot)
    require_snapshot(snapshot)
    return canonical(record)


def create(path):
    progress("verify source snapshot before receipt creation")
    require(not path.exists() and not path.is_symlink(),"receipt already exists")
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
                    print(f"QADA-OPT-002: warning: temporary cleanup failed: {name}: {exc}",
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
    progress("read and replay receipt")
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
    reference_runner.validate_performance(recorded["observations"])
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
    sub.add_parser("compare").add_argument("--repeat",type=int,default=1)
    args=parser.parse_args()
    try:
        if args.command=="compare":
            print(canonical(compare(args.repeat)).decode("ascii"),end="")
        elif args.command=="summary":
            r=experiment()
            print(canonical(r["result"]).decode("ascii"),end="")
        elif args.command=="create":
            print(create(args.path))
        else:
            print(verify(args.path))
    except KeyboardInterrupt:
        parser.exit(130,"QADA-OPT-002: interrupted; preserve any existing receipt, no success claimed\n")
    except (OSError,ValueError,subprocess.SubprocessError) as exc:
        parser.exit(1,f"QADA-OPT-002: {exc}\n")


if __name__=="__main__":
    main()
