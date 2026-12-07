#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""QADA-307: bounded held-out persistence qualification; no decoder authority."""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import ExitStack, closing
from fractions import Fraction
import json
import os
from pathlib import Path
import resource
import shutil
import sqlite3
import stat
import subprocess
import sys
import tempfile
import time
from unittest.mock import patch

import qada306_adaptive as adaptive

legacy,archive,hidden,newton = adaptive.legacy,adaptive.archive,adaptive.hidden,adaptive.newton
ROOT=adaptive.ROOT
BASELINE="d5a4a9bf5c9c0baad5face72075f162a65714f8f"
PROTOCOL_BLOB="cf1fc4cbc84712b2fcabf594a6e1b9561b92b465"
PROTOCOL=ROOT/"fixtures/qada307_protocol.json"
PER_CLASS=100
PASSES=4
GROUPS=("clean","recurring","correlated","unseen","ambiguous","stale",
        "corrupt","poisoned","missing","noisy")
POLICIES=adaptive.POLICIES
MAX_RECEIPT=24_000_000
canonical,sha=adaptive.canonical,adaptive.sha
git,git_id=adaptive.git,adaptive.git_id
demand=adaptive.demand
execution_provenance=adaptive.execution_provenance
validate_provenance=adaptive.validate_provenance
open_temp=adaptive.open_temp
SOURCES=("scripts/qada307_qualify.py","tests/test_qada307.py",
         "fixtures/qada307_protocol.json","research/QADA307_PROTOCOL.md",
         "research/QADA306_OWNER_RESULTS.md","docs/QADA307_RELEASE_AUDIT.md")

_loaded_bytes=Path(__file__).read_bytes()
_loaded_code=sys._getframe().f_code
if compile(_loaded_bytes,_loaded_code.co_filename,"exec",
           dont_inherit=True,optimize=sys.flags.optimize)!=_loaded_code:
    raise RuntimeError("QADA-307 executing code differs from source snapshot")
LOADED_SHA=sha(_loaded_bytes)
del _loaded_bytes,_loaded_code


def protocol():
    raw=PROTOCOL.read_bytes()
    demand(legacy.blob(raw)==PROTOCOL_BLOB,"frozen protocol changed")
    value=json.loads(raw)
    demand(value["baseline"]==BASELINE and tuple(value["classes"])==legacy.CLASSES
           and tuple(value["groups"])==GROUPS and tuple(value["policies"])==POLICIES
           and value["per_class"]==PER_CLASS and value["passes"]==PASSES,
           "protocol inventory mismatch")
    for path,blob in value["frozen_blobs"].items():
        demand(legacy.blob((ROOT/path).read_bytes())==blob,"frozen source changed: "+path)
    return value


def historical_tape():
    return archive.generator("period2",0,"history")


def fresh_cases():
    # Fresh identities and QADA-206 fault semantics; existing independent
    # projection and route oracle, not old evaluation tapes.
    controls=legacy.bridge_controls()
    previous="0"*64
    cases=[]
    for mode,kind in enumerate(legacy.CLASSES):
        for index in range(PER_CLASS):
            seed=f"qada307-qualification-v1:{kind}:{index}"
            raw=bytes.fromhex(sha((seed+":input:0").encode())+
                              sha((seed+":input:1").encode()))
            data="".join(str(v%3) for v in raw[:36])
            expected=legacy.oracle(data)
            saved=data if kind!="checkpoint" else str((int(data[0])+1)%3)+data[1:]
            guard=controls["guard" if kind=="guard" else "continue"]["result"]["status"]=="continue"
            actual=legacy.mutate(expected,kind,previous)
            previous=expected
            flags=[int(legacy.tomo.dense_key(actual,m)!=legacy.tomo.dense_key(expected,m))
                   for m in (0,3,4)]
            initial_ok=actual==expected and kind not in ("codec","temporal")
            checkpoint=saved==data
            retry=not initial_ok and checkpoint
            final_ok=initial_ok or retry and kind!="persistent"
            codec_ok=kind!="codec" or retry
            temporal_ok=kind!="temporal" or retry
            eligible=bool(final_ok and checkpoint and codec_ok and temporal_ok and guard and kind!="blocked")
            flags.extend(map(int,(initial_ok,retry,checkpoint,codec_ok,temporal_ok,eligible,guard)))
            full="".join(map(str,flags))
            if eligible:
                route=legacy.hilbert.Graph().route(3,3*int(data[0])+int(data[1]),
                                                     3*int(data[2])+int(data[3]))
                demand(route[0]=="FOUND","independent route refusal")
                full+=" ACCEPTED "+expected+" "+" ".join(map(str,(route[1],len(route[3]),*route[3])))
            else:
                full+=" REFUSED"
            # Explicit synthetic side-channel association; not real fault inference.
            group=GROUPS[index%len(GROUPS)]
            family=adaptive.FAMILY.get(kind,"iid")
            tape=adaptive.side_tape(family,seed)
            if group in ("recurring","ambiguous"):
                tape=historical_tape()
            elif group in ("correlated","unseen"):
                raw_side=bytes.fromhex(sha((seed+":side:"+group).encode("ascii")))
                if group=="correlated":
                    bits=[raw_side[0]%2]
                    for value in raw_side[1:12]:
                        bits.append(bits[-1]^int(value<32))
                    tape="".join(map(str,bits))
                else:
                    tape="".join(str(int(i%5==raw_side[0]%5)) for i in range(12))
            elif group=="noisy":
                tape=hidden.corrupt(tape,64,"qada307",seed)
            # Separate synthetic residual readout. Only the generator sees truth.
            measured=list(adaptive.delta_for(actual,expected)[:6])
            if index%4==0:
                measured[0]=str((int(measured[0])+1)%3)
            if group=="noisy":
                measured=[str((int(v)+1)%3) for v in measured]
            cases.append({"id":seed,"class":kind,"group":group,"snapshot":data,"checkpoint":saved,
                          "observed":actual,"expected":expected,"eligible":eligible,
                          "native_tape":f"{mode:02d}{int(guard)}{data}{saved}{expected}",
                          "full_reference":full,"observation":tape,
                          "residual_measurement":"".join(measured)})
    return cases


def refused(call,message):
    try:
        call()
    except (ValueError,OSError) as exc:
        demand(message in str(exc),"unexpected refusal: "+str(exc))
    else:
        raise ValueError("adversarial input unexpectedly admitted: "+message)


def make_archive(path,bind,records):
    archive.provision(path,bind)
    return archive.append(path,bind,records)["root"]


def archive_controls(directory,bind,records):
    clean=directory/"clean.db"
    root=make_archive(clean,bind,records)
    tape=historical_tape()
    # Forged replay is a real failed append, not merely a mocked hint.
    forged=dict(records[0],label="forged")
    refused(lambda:archive.append(clean,bind,[forged]),"historical record replay")
    demand(archive.lookup(clean,bind,tape,root)["root"]==root,"failed append changed root")
    ambiguous=directory/"ambiguous.db"
    shutil.copyfile(clean,ambiguous)
    note=archive.note("qada307-conflict",tape,"REFUSED","a"*64)
    ambiguous_root=archive.append(ambiguous,bind,[note])["root"]
    demand(archive.lookup(ambiguous,bind,tape,ambiguous_root)["result"]["status"]=="AMBIGUOUS",
           "conflicting history not ambiguous")
    stale=directory/"stale.db"
    make_archive(stale,archive.binding("QEC-ADA-stale"),records)
    refused(lambda:archive.lookup(stale,bind,tape),"binding mismatch")
    stale_source=json.loads(canonical(bind))
    stale_source["source"]["commit"]="0"*40
    refused(lambda:archive.lookup(clean,stale_source,tape),"binding mismatch")
    corrupt=directory/"corrupt.db"
    shutil.copyfile(clean,corrupt)
    with closing(sqlite3.connect(corrupt)) as db,db:
        db.execute("UPDATE records SET digest=?",("0"*64,))
    refused(lambda:archive.lookup(corrupt,bind,tape),"record identity")
    missing=directory/"missing.db"
    refused(lambda:archive.lookup(missing,bind,tape),"archive missing")
    demand(not missing.exists(),"missing lookup created archive")
    refused(lambda:archive.lookup(clean,bind,tape,"0"*64),"external archive root")
    # Deliberate hash function substitution only in this isolated control.
    collision=directory/"collision.db"
    with patch.object(archive,"bucket_for",return_value="f"*64):
        notes=[archive.note("a","0"*12,"NEGATIVE","1"*64),
               archive.note("b","1"*12,"REFUSED","2"*64)]
        collision_root=make_archive(collision,bind,notes)
        with archive.read_snapshot(collision,bind,collision_root) as (db,rows,_):
            for query,expected_status,aliases in (("0"*12,"NEGATIVE",1),
                                                  ("1"*12,"REFUSED",1),
                                                  ("01"*6,"UNKNOWN",2)):
                indexed=archive.indexed_lookup(db,query)
                demand(indexed==archive.scan_lookup(rows,query)
                       and indexed["status"]==expected_status
                       and indexed["hash_aliases"]==aliases,"collision control mismatch")
    return {"clean":clean,"ambiguous":ambiguous}, {
        "clean_root":root,"ambiguous_root":ambiguous_root,"collision_root":collision_root,
        "forged_replay":"REFUSED","stale":"REFUSED","stale_source":"REFUSED",
        "corrupt":"REFUSED","missing":"REFUSED",
        "wrong_external_root":"REFUSED","conflicting_note":"AMBIGUOUS",
        "forced_hash_alias":"EXACT_BYTES_DISTINGUISHED"}


def history_for(case,db,ambiguous):
    group=case["group"]
    if group in ("stale","corrupt","missing"):
        return {"status":"UNKNOWN","labels":[]}
    if group=="poisoned":
        # Intentional adversarial substitution at untrusted policy boundary.
        # This is NOT an admitted database record.
        return {"status":"HISTORICAL_MATCH","labels":["period3"]}
    return archive.indexed_lookup(ambiguous if group=="ambiguous" else db,
                                  case["observation"])


def independent_attempts(case,order,result,fallback):
    """Reconstruct the complete ordered search without calling adaptive.search."""
    demand(tuple(sorted(order))==tuple(sorted(adaptive.CANONICAL_IDS)),
           "invalid candidate permutation")
    expected=case["expected"]
    observed=case["observed"]
    eligible=case["eligible"]
    attempts=[]
    # The explicit template map is independently reconstructed here.
    masks={"none":(),"single":((0,1),),"cancel":((0,1),(1,2)),
           "combined_kernel":((0,1),(10,1),(20,1)),
           "quadratic_kernel":((0,1),(1,1),(3,1),(50,1),(51,2))}
    for name in tuple(order)+(("fallback",) if eligible else ()):
        if name=="fallback":
            demand(type(fallback) is str and len(fallback)==64,"invalid eligible fallback")
            candidate=fallback
            delta="".join(str((int(observed[i])-int(candidate[i]))%3) for i in range(64))
        else:
            correction=dict(masks[name])
            delta="".join(str(correction.get(i,0)) for i in range(64))
            candidate="".join(str((int(observed[i])+3-correction.get(i,0))%3)
                              for i in range(64))
        accepted=eligible and all(candidate[i]==expected[i] for i in range(64))
        attempts.append({"id":name,"delta":delta,"candidate":candidate,"accepted":accepted})
        if accepted:
            break
    selected=attempts[-1] if attempts[-1]["accepted"] else None
    reference={"status":"ACCEPTED" if selected else "REFUSED",
               "payload":selected["candidate"] if selected else None,
               "selected":selected["id"] if selected else None,"checks":attempts,
               "candidate_count":len(attempts),"authority":"NONE"}
    demand(result==reference,"independent candidate transcript mismatch")
    demand(result["status"]==("ACCEPTED" if eligible else "REFUSED")
           and result["payload"]==(expected if eligible else None),
           "incorrect final disposition")
    return reference


def detection_summary(cases):
    result=Counter()
    for case in cases:
        flags=case["full_reference"].split()[0]
        fault=case["observed"]!=case["expected"]
        result["cases"]+=1
        result["output_faults"]+=fault
        result["initial_validation_failures"]+=flags[3]=="0"
        result["retries"]+=flags[4]=="1"
        result["recovered"]+=flags[4]=="1" and case["eligible"]
        result["accepted"]+=case["eligible"]
        result["refused"]+=not case["eligible"]
        for name,i in (("scalar",0),("combined",1),("quadratic",2)):
            result[name+"_detected"]+=fault and flags[i]=="1"
            result[name+"_missed"]+=fault and flags[i]=="0"
            result[name+"_false_flag"]+=not fault and flags[i]=="1"
    return dict(result)


def counts_for(cases,items):
    totals=Counter()
    for case,item in zip(cases,items):
        result=item["result"]
        accepted=result["status"]=="ACCEPTED"
        totals["cases"]+=1
        totals["accepted"]+=accepted
        totals["refused"]+=not accepted
        totals["fallback"]+=result["selected"]=="fallback"
        totals["candidate_checks"]+=len(result["checks"])
        totals["wrong_accepted"]+=accepted and (not case["eligible"] or
                                                result["payload"]!=case["expected"])
    return dict(totals)


def paired_bootstrap(by_class):
    """Exact paired class-block reduction fractions, nearest-rank percentiles."""
    classes=legacy.CLASSES
    values=[]
    for draw in range(512):
        selection=[classes[int(sha(f"qada307-bootstrap-v1:{draw}:{i}".encode("ascii")),16)
                           %len(classes)] for i in range(len(classes))]
        fixed=sum(by_class[c]["fixed"] for c in selection)
        raw=sum(by_class[c]["raw"] for c in selection)
        demand(fixed>0,"empty bootstrap baseline")
        values.append(Fraction(fixed-raw,fixed))
    values.sort()
    total_fixed=sum(by_class[c]["fixed"] for c in classes)
    total_raw=sum(by_class[c]["raw"] for c in classes)
    def pair(value):
        return [value.numerator,value.denominator]
    return {"replicates":512,"unit":"fault_class","observed":pair(Fraction(
            total_fixed-total_raw,total_fixed)),"lower_95":pair(values[12]),
            "upper_95":pair(values[499])}


def amortized_costs(observations):
    # Conservative projection includes shared all-policy qualification work.
    shared_once=(observations["archive_control_ns"]+observations["prepare_and_audit_ns"]
                 +observations["archive_reference_ns"])
    shared_each=(observations["oracle_and_legacy_ns"]+observations["independent_search_ns"]
                 +observations.get("native_differential_ns",0))
    return {p:{str(n):shared_each+sum(observations["policy_pass_ns"][p])//PASSES+
                       shared_once//n for n in (1,10,100)} for p in POLICIES}


def analyze(run_native=True):
    protocol()
    started=time.perf_counter_ns()
    cases=fresh_cases()
    demand(len(cases)==1200 and len({c["id"] for c in cases})==1200,"cohort inventory")
    expected=[c["full_reference"] for c in cases]
    demand(sum(c["eligible"] for c in cases)==800,"reference disposition inventory")
    observations={}
    binaries=adaptive.native_identity() if run_native else None
    if run_native:
        for mode in ("scalar","opt"):
            actual,elapsed=legacy.native(mode,[c["native_tape"] for c in cases])
            demand(actual==expected,"full native legacy mismatch: "+mode)
            observations["legacy_"+mode+"_ns"]=elapsed
        fallbacks=[row.split()[2] if c["eligible"] else None for c,row in zip(cases,actual)]
    else:
        fallbacks=[c["expected"] if c["eligible"] else None for c in cases]
    observations["oracle_and_legacy_ns"]=time.perf_counter_ns()-started
    bind=archive.binding()
    with tempfile.TemporaryDirectory(prefix="qada307-") as tmp:
        directory=Path(tmp)
        start=time.perf_counter_ns()
        records=archive.history_records()
        paths,controls=archive_controls(directory,bind,records)
        observations["archive_control_ns"]=time.perf_counter_ns()-start
        start=time.perf_counter_ns()
        with ExitStack() as stack:
            db,rows,root=stack.enter_context(archive.read_snapshot(
                paths["clean"],bind,controls["clean_root"]))
            ambiguous,ambiguous_rows,_=stack.enter_context(archive.read_snapshot(
                paths["ambiguous"],bind,controls["ambiguous_root"]))
            train=hidden.training([json.loads(row[3]) for row in rows])
            models,exact=hidden.fit(train)
            plan=adaptive.prepare()
            observations["prepare_and_audit_ns"]=time.perf_counter_ns()-start
            observations["archive_bytes"]=sum(p.stat().st_size for p in paths.values())
            # Independently validate every distinct real history query before timing.
            start=time.perf_counter_ns()
            for tape in sorted({c["observation"] for c in cases if c["group"] not in
                                ("ambiguous","stale","corrupt","missing","poisoned")}):
                demand(archive.indexed_lookup(db,tape)==archive.scan_lookup(rows,tape),
                       "independent archive lookup mismatch")
            demand(archive.indexed_lookup(ambiguous,historical_tape())==
                   archive.scan_lookup(ambiguous_rows,historical_tape()),"ambiguous lookup mismatch")
            observations["archive_reference_ns"]=time.perf_counter_ns()-start
            outcomes={}
            times={p:[] for p in POLICIES}
            for turn in range(PASSES):
                for policy in POLICIES if turn%2==0 else tuple(reversed(POLICIES)):
                    current=[]
                    start=time.perf_counter_ns()
                    for case,fallback in zip(cases,fallbacks):
                        history=history_for(case,db,ambiguous) if policy=="history" else {}
                        order=adaptive.ordering(policy,case["observation"],
                            case["residual_measurement"],history,models,exact,plan)
                        result=adaptive.search(case["observed"],case["expected"],
                                               case["eligible"],order,fallback)
                        current.append({"id":case["id"],"order":list(order),"result":result})
                    times[policy].append(time.perf_counter_ns()-start)
                    if turn==0:
                        outcomes[policy]=current
                    else:
                        demand(current==outcomes[policy],"warm semantic mismatch")
            observations["policy_pass_ns"]=times
    start=time.perf_counter_ns()
    native_rows=[]
    references=[]
    summaries={}
    by_class={c:{} for c in legacy.CLASSES}
    groups={g:{} for g in GROUPS}
    for policy in POLICIES:
        items=outcomes[policy]
        demand(len(items)==len(cases),"candidate output inventory")
        for case,item,fallback in zip(cases,items,fallbacks):
            demand(item["id"]==case["id"],"candidate identity mismatch")
            verified=independent_attempts(case,item["order"],item["result"],fallback)
            for check in verified["checks"]:
                native_rows.append(str(int(case["eligible"]))+case["expected"]+
                                   case["observed"]+check["delta"])
                references.append(str(int(check["accepted"]))+check["candidate"])
        summary=counts_for(cases,items)
        demand(summary["accepted"]==800 and summary["refused"]==400
               and summary["wrong_accepted"]==0,"release correctness gate")
        summaries[policy]=summary
        for cls in legacy.CLASSES:
            selected=[(c,i) for c,i in zip(cases,items) if c["class"]==cls]
            by_class[cls][policy]=counts_for(*zip(*selected))["candidate_checks"]
        for group in GROUPS:
            selected=[(c,i) for c,i in zip(cases,items) if c["group"]==group]
            groups[group][policy]=counts_for(*zip(*selected))
    observations["independent_search_ns"]=time.perf_counter_ns()-start
    if run_native:
        start=time.perf_counter_ns()
        for i in range(0,len(native_rows),adaptive.MAX_NATIVE_ROWS):
            end=i+adaptive.MAX_NATIVE_ROWS
            demand(adaptive.native_checks(native_rows[i:end])==references[i:end],
                   "native candidate differential mismatch")
        observations["native_differential_ns"]=time.perf_counter_ns()-start
        demand(adaptive.native_identity()==binaries,"binary changed during run")
    uncertainty=paired_bootstrap(by_class)
    work_pass=(summaries["raw"]["candidate_checks"]<summaries["fixed"]["candidate_checks"]
               and Fraction(*uncertainty["lower_95"])>0)
    continuous,continuous_times=newton.analyze()
    observations["continuous_ns"]=continuous_times
    observations["peak_process_rss_kib"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    # Explicit arithmetic cost projection, not a measured deployment.
    observations["amortized_ns"]=amortized_costs(observations)
    semantic={"cases":cases,"policies":outcomes,"summary":summaries,
              "group_summary":groups,"class_checks":by_class,
              "detection":detection_summary(cases),
              "detection_by_class":{c:detection_summary([r for r in cases if r["class"]==c])
                                    for c in legacy.CLASSES},
              "archive_controls":controls,"training_sha256":sha(canonical(train)),
              "archive_root":root,"cohort_sha256":sha(canonical(cases)),
              "legacy_full_transcript_sha256":sha(canonical(expected)),
              "candidate_transcript_sha256":sha(canonical(references)),
              "candidate_checks":len(native_rows),"native_checks":len(native_rows) if run_native else 0,
              "native_executed":run_native,"binary_sha256":binaries,
              "continuous":{"result_sha256":sha(canonical(continuous)),
                            "hypothesis_status":continuous["hypothesis_status"]},
              "work_uncertainty":uncertainty,
              "qualification":{"correctness":"PASS" if run_native else "REFERENCE_ONLY",
                  "raw_candidate_work":"QUALIFIED" if run_native and work_pass else
                                       ("NEGATIVE" if run_native else "EXPERIMENTAL"),
                  "timing_superiority":"EXPERIMENTAL","production_promotion":"DEFERRED",
                  "formal_proof":"SEPARATE_CI_EVIDENCE_REQUIRED",
                  "owner_release":"PENDING"},
              "authority":"NONE"}
    return semantic,observations


def source_snapshot():
    snapshot=adaptive.source_snapshot()
    hashes=dict(snapshot["source_sha256"])
    for path in SOURCES:
        raw=(ROOT/path).read_bytes()
        demand(raw==git("cat-file","blob",snapshot["commit"]+":"+path),
               "source differs: "+path)
        hashes[path]=sha(raw)
    demand(hashes[SOURCES[0]]==LOADED_SHA,"loaded source mismatch")
    protocol()
    demand(git_id("HEAD")==snapshot["commit"],"Git HEAD changed")
    return {**snapshot,"source_sha256":hashes}


def require_snapshot(snapshot):
    demand(source_snapshot()==snapshot,"source snapshot changed")


def experiment(snapshot=None):
    if snapshot is None:
        snapshot=source_snapshot()
    require_snapshot(snapshot)
    result,timing=analyze(True)
    require_snapshot(snapshot)
    return {"schema":"qada307-v1","algorithm":"heldout-persistence-qualification-v1",
            "baseline":BASELINE,"protocol_blob":PROTOCOL_BLOB,
            "source_sha256":snapshot["source_sha256"],
            "result":result,"result_sha256":sha(canonical(result)),
            "observations_ns":timing}


def receipt(snapshot=None):
    if snapshot is None:
        snapshot=source_snapshot()
    result=experiment(snapshot)
    result["provenance"]=execution_provenance(snapshot)
    require_snapshot(snapshot)
    return canonical(result)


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
                    print(f"QADA-307: warning: temporary cleanup failed: {name}: {exc}",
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
        data = stream.read(MAX_RECEIPT+1)
    if len(data) > MAX_RECEIPT:
        raise ValueError("receipt exceeds bound")
    try:
        recorded = json.loads(data)
    except (ValueError, RecursionError) as exc:
        raise ValueError("invalid receipt JSON") from exc
    if type(recorded) is not dict:
        raise ValueError("invalid receipt object")
    snapshot = source_snapshot()
    provenance = recorded.get("provenance")
    validate_provenance(provenance, snapshot)
    expected = experiment(snapshot)
    # Historical environment is descriptive metadata, not replay-authenticated.
    # The exact checked-out commit/tree and source bytes are still mandatory.
    expected["provenance"] = provenance
    timings = recorded.get("observations_ns")
    def valid_observations(old,new):
        if type(new) is dict:
            return (type(old) is dict and set(old)==set(new)
                    and all(valid_observations(old[k],v) for k,v in new.items()))
        if type(new) is list:
            return (type(old) is list and len(old)==len(new)
                    and all(valid_observations(a,b) for a,b in zip(old,new)))
        return type(old) is int and 0<=old<2**63
    demand(valid_observations(timings,expected["observations_ns"]),
           "invalid historical timing observations")
    demand(timings["amortized_ns"]==amortized_costs(timings),
           "inconsistent historical amortization")
    expected["observations_ns"] = timings
    require_snapshot(snapshot)
    if canonical(expected) != data:
        raise ValueError("receipt differs from complete semantic replay")
    return sha(data)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="command",required=True)
    for command in ("create","verify"):
        sub.add_parser(command).add_argument("path",type=Path)
    sub.add_parser("summary")
    args=parser.parse_args()
    try:
        if args.command=="summary":
            report=experiment()
            result=report["result"]
            print(canonical({"summary":result["summary"],"qualification":result["qualification"],
                             "work_uncertainty":result["work_uncertainty"],
                             "detection":result["detection"],
                             "observations_ns":report["observations_ns"]}).decode("ascii"),end="")
        elif args.command=="create":
            print(create(args.path))
        else:
            print(verify(args.path))
    except (ValueError,OSError,subprocess.SubprocessError) as exc:
        parser.exit(1,f"QADA-307: {exc}\n")


if __name__=="__main__":
    main()
