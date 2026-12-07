#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""QADA-403 matched temporal inference and independent history census."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import resource
import shutil
import stat
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from dec.interface import answer,canonical,require,loaded_source,rank
from dec import joint,spacetime
from dec.joint_search import Decoder as SpatialDecoder
from dec.spacetime_eval import (HistoryEvaluator,inventory,exact_census,exact_result,
                                sample_cases,check_search)
import qada402_qualify as previous
import qada_opt001 as opt
import qada_opt_driver as driver

BASELINE="e51330c00b4814f33461e4c26c6f8213da9415fd"
PROTOCOL=ROOT/"fixtures/qada403_protocol.json"
PROTOCOL_BLOB="ebb25cf12b95595cccda4c8efdf773870978cee6"
MAX_RECEIPT=4_000_000
SOURCES=("scripts/qada403_qualify.py","tests/test_qada403.py",
         "fixtures/qada403_protocol.json","research/QADA403_PROTOCOL.md",
         "docs/QADA403_SPACETIME_DECODER.md","dec/spacetime.py","dec/spacetime_eval.py",
         ".github/workflows/qada403.yml")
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
    require(opt.workers.blob(raw)==PROTOCOL_BLOB,"frozen spacetime protocol changed")
    p=json.loads(raw)
    require(p["baseline"]==BASELINE,"baseline")
    for path,expected in p["frozen_blobs"].items():
        require(opt.workers.blob((ROOT/path).read_bytes())==expected,"frozen source changed: "+path)
    opt.workers.verify()
    return p


def runtime():
    path=shutil.which("bun")
    require(path is not None,"Bun 1.4.5 required")
    bun=Path(path).resolve(strict=True)
    version=subprocess.check_output([str(bun),"--version"],text=True,timeout=10).strip()
    require(version=="1.4.5","Bun version")
    timer=Path("/usr/bin/time")
    require(timer.is_file(),"GNU time required")
    identity={"bun":version,"bun_sha256":sha(bun.read_bytes()),
              "python":sys.version,"binaries":{name:sha((ROOT/"build/bin"/name).read_bytes())
              for name in ("qec_joint_cli","qec_joint_batch")}}
    return bun,timer,identity


def batch_traces(items,bun,timer,counter,timing,prefix):
    """Compare actual Python C and Bun D batch stdout to independent reference."""
    require(len({key for key,_ in items})==len(items),"duplicate batch request keys")
    results={}
    for offset in range(0,len(items),16):
        chunk=items[offset:offset+16]
        req=chunk[0][1]
        args=[str(req.p),str(len(req.priors)),str(len(req.rows)),str(req.rounds)]
        payloads=[]
        expected=[]
        start=time.perf_counter_ns()
        for key,r in chunk:
            require([str(r.p),str(len(r.priors)),str(len(r.rows)),str(r.rounds)]==args,
                    "heterogeneous native batch")
            payloads.append(opt.joint_payload(r))
            ref=joint.reference(r)
            expected.append(opt.joint_expected(r,ref))
            counter[prefix+"_reference_pairs"]+=ref["work"]
        timing["reference_ns"]+=time.perf_counter_ns()-start
        groups=[{"engine":"joint","args":args,"payloads":payloads}]
        wanted="".join(expected)
        start=time.perf_counter_ns()
        actual,launches=driver.dispatch(groups,"C")
        timing["python_batch_ns"]+=time.perf_counter_ns()-start
        require(launches==1 and actual==[wanted],"Python batch trace mismatch")
        digest,measure=opt.trial("D",canonical(groups),[wanted],1,bun,timer)
        require(digest==sha(canonical(actual)),"Bun batch trace mismatch")
        timing["bun_batch_ns"]+=measure["outer_ns"]
        counter[prefix+"_python_launches"]+=launches
        counter[prefix+"_bun_launches"]+=1
        position=0
        for (key,r),raw in zip(chunk,expected):
            lines=actual[0][position:position+len(raw)].splitlines()
            position+=len(raw)
            _,status,rounds,work=lines[-1].split()
            require(int(rounds)==r.rounds,"round mismatch")
            results[key]={"status":status,"trace":tuple(lines[:-1]),"work":int(work)}
            counter[prefix+"_matched_requests"]+=1
            counter[prefix+"_native_pairs_per_backend"]+=int(work)
        require(position==len(actual[0]),"batch output framing")
    return results


def terminal_admit(code,obs,raw,policy,ev):
    # The last-noisy comparator has no access to the terminal when decoding.
    # Only the evaluator applies this separate final syndrome gate.
    if raw.status=="FOUND" and ev.measured(raw.correction)!=tuple(-v%code.p for v in obs.terminal):
        return answer(code,policy,obs.terminal,"UNRESOLVED")
    return answer(code,policy,obs.terminal,raw.status,raw.correction)


def impossible_terminal(code):
    """Independently certify the redundant-check witness outside the image."""
    rows=tuple(tuple(-a%code.p for a in row[code.n:])+row[:code.n] for row in code.rows)
    target=(1,)+(0,)*(len(rows)-1)
    if rank(tuple(row+(s,) for row,s in zip(rows,target)),2*code.n+1,code.p)>rank(rows,2*code.n,code.p):
        return target
    return None


def outcomes(lab,frames,tables):
    counts={}
    paired={}
    digests={p:hashlib.sha256() for p in tables}
    for label,obs,net,multiplicity in frames:
        observed={}
        group=counts.setdefault(label,{p:Counter() for p in tables})
        for policy,table in tables.items():
            r=table[obs]
            outcome,residual=lab.classify(net,obs,r)
            observed[policy]=outcome
            group[policy][outcome]+=multiplicity
            group[policy]["FOUND"]+=multiplicity*(r.status=="FOUND")
            group[policy]["STATUS:"+r.status]+=multiplicity
            digests[policy].update(canonical({"class":label,"observation":obs.noisy,
                "terminal":obs.terminal,"net":net,"multiplicity":multiplicity,
                "result":r.record(),"outcome":outcome,"residual":residual}))
        for policy,outcome in observed.items():
            if policy!="terminal_only":
                paired.setdefault(policy,Counter())[observed["terminal_only"]+" -> "+outcome]+=multiplicity
    total=sum(frame[3] for frame in frames)
    aggregate={}
    for policy in tables:
        c=Counter()
        for group in counts.values():
            c.update(group[policy])
        require(sum(c[k] for k in ("STABILIZER_EQUIVALENT_SUCCESS","NONTRIVIAL_LOGICAL",
                                    "DETECTED_UNRESOLVED"))==total,"outcome inventory")
        aggregate[policy]={"counts":dict(c),"frames":total,
                           "coverage":[c["FOUND"],total],
                           "logical_failure_rate":[c["NONTRIVIAL_LOGICAL"],total],
                           "unresolved_rate":[c["DETECTED_UNRESOLVED"],total],
                           "transcript_sha256":digests[policy].hexdigest()}
    return {"aggregate":aggregate,"by_fault_class":counts,"paired_reference":"terminal_only",
            "paired_outcomes":paired,"uncertainty":"finite census or fixed descriptive cohort"}


def analyze():
    p=protocol()
    bun,timer,identity=runtime()
    models=inventory()
    require([[code.name,t] for code,t in models]==p["models"],"model inventory")
    reports={}
    timings={}
    for index,(code,horizon) in enumerate(models):
        start=time.perf_counter_ns()
        lab=HistoryEvaluator(code,horizon)
        if index<2:
            exact,counts=exact_census(lab)
            frames=tuple(("uniform_history_census",obs,net,count)
                         for (obs,net),count in counts.items())
        else:
            exact=None
            frames=tuple((label,obs,net,1) for label,obs,net in sample_cases(lab))
        obs_keys=tuple(sorted({f[1] for f in frames},key=lambda o:(o.noisy,o.terminal)))
        invalid=impossible_terminal(code)
        contradiction=None
        if invalid is not None:
            contradiction=spacetime.Observation(((0,)*len(code.rows),)*horizon,invalid)
            require(contradiction not in obs_keys,"invalid terminal in physical cohort")
        requested=obs_keys+((contradiction,) if contradiction is not None else ())
        decoder=spacetime.Decoder(code)
        spatial=SpatialDecoder(code)
        time_record={"prepare_ns":time.perf_counter_ns()-start,
                     "reference_ns":0,"python_batch_ns":0,"bun_batch_ns":0,
                     "search_ns":0,"evaluation_ns":0}
        work=Counter()
        spatial_targets=tuple(sorted({s for o in requested for s in (o.noisy[-1],o.terminal)}))
        # Both baseline policies are evaluated on the same observed histories.
        spatial_reqs={s:joint.prepare(code,s) for s in spatial_targets}
        spatial_traces=batch_traces(tuple(spatial_reqs.items()),bun,timer,work,time_record,"spatial")
        spatial_results={}
        start=time.perf_counter_ns()
        for s,req in spatial_reqs.items():
            raw,search=spatial.select(s,req,spatial_traces[s],"joint_osd")
            previous.check_search(code,s,req,raw,search,lab.ev)
            spatial_results[s]=raw
        time_record["search_ns"]+=time.perf_counter_ns()-start
        temporal_reqs={o:spacetime.prepare(code,o) for o in requested}
        temporal_traces=batch_traces(tuple(temporal_reqs.items()),bun,timer,work,time_record,"temporal")
        tables={k:{} for k in p["policies"] if k!="exact_history_small" or exact is not None}
        transcript=hashlib.sha256()
        wrong_terminal=set()
        for obs,req in temporal_reqs.items():
            raw=spatial_results[obs.noisy[-1]]
            tables["last_noisy"][obs]=terminal_admit(code,obs,raw,"last_noisy",lab.ev)
            tables["terminal_only"][obs]=terminal_admit(code,obs,spatial_results[obs.terminal],
                                                        "terminal_only",lab.ev)
            if raw.status=="FOUND" and tables["last_noisy"][obs].status!="FOUND":
                work["last_noisy_wrong_terminal_targets"]+=1
                wrong_terminal.add(obs)
            searches={}
            start=time.perf_counter_ns()
            for policy in ("spacetime_bp","spacetime_osd"):
                result,search=decoder.select(obs,req,temporal_traces[obs],policy)
                check_search(lab,obs,result,search)
                tables[policy][obs]=result
                searches[policy]=search
                work[policy+"_attempts"]+=len(search["attempts"])
                work[policy+"_feasible"]+=len(search["ranked"])
                if exact is not None:
                    oracle=exact.get(obs)
                    cost=search["best_cost"]
                    require(cost is None or (oracle is not None and cost>=oracle[0]),
                            "bounded history beats exhaustive minimum")
                    if oracle is not None and cost==oracle[0]:
                        work[policy+"_exact_minimum"]+=1
                        if oracle[2] and result.status=="FOUND":
                            work[policy+"_missed_global_ambiguity"]+=1
                        if not oracle[2]:
                            require(result.status=="FOUND" and lab.ev.classify(tuple(
                                (a-b)%code.p for a,b in zip(result.correction,oracle[1])))==
                                "STABILIZER_EQUIVALENT_SUCCESS","exact history coset mismatch")
                    elif oracle is not None:
                        work[policy+"_minimum_not_reached"]+=1
            if exact is not None:
                tables["exact_history_small"][obs]=exact_result(lab,obs,exact)
            if obs==contradiction:
                require(all(table[obs].status!="FOUND" for table in tables.values()),
                        "impossible terminal accepted")
                work["contradictory_terminal_refused"]+=1
            time_record["search_ns"]+=time.perf_counter_ns()-start
            transcript.update(canonical({"noisy":obs.noisy,"terminal":obs.terminal,
                "trace":temporal_traces[obs],"search":searches,
                "last_noisy_raw":raw.record(),
                "spatial_trace_last":spatial_traces[obs.noisy[-1]],
                "spatial_trace_terminal":spatial_traces[obs.terminal],
                "results":{k:v[obs].record() for k,v in tables.items()}}))
        start=time.perf_counter_ns()
        work["last_noisy_wrong_terminal_frames"]=sum(count for _,obs,_,count in frames
                                                     if obs in wrong_terminal)
        evaluated=outcomes(lab,frames,tables)
        time_record["evaluation_ns"]=time.perf_counter_ns()-start
        reports[code.name]={"definition":code.definition(),"code_sha256":code.identity,
            "horizon":horizon,"observed_keys":len(obs_keys),"graph_variables":len(req.priors),
            "graph_checks":len(req.rows),"graph_edges":len(req.edges),
            "work":dict(work),"cohort":evaluated,"transcript_sha256":transcript.hexdigest()}
        timings[code.name]=time_record
    require(runtime()[2]==identity,"toolchain changed during qualification")
    timings["python_peak_rss_kib"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    timings["child_peak_rss_kib"]=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    return {"models":reports,"runtime":identity,"authority":"NONE",
            "correctness":"MATCHED_BOUNDED_SPACETIME_PASS","proof":"NOT_EVALUATED",
            "promotion":"DEFERRED","qada_opt_promotion":"DEFERRED",
            "qada104_promotion":"NEGATIVE_PRESERVED","qada307_promotion":"NEGATIVE_PRESERVED",
            "noise_model":"PHENOMENOLOGICAL_PERFECT_TERMINAL"},timings


def source_snapshot():
    p=protocol()
    old=opt.source_snapshot()
    commit=old["commit"]
    hashes=dict(old["source_sha256"])
    for path in sorted(set(SOURCES)|set(p["frozen_blobs"])):
        raw=(ROOT/path).read_bytes()
        require(raw==git("cat-file","blob",commit+":"+path),"source differs: "+path)
        hashes[path]=sha(raw)
    require(hashes[SOURCES[0]]==LOADED_SHA,"loaded qualification source mismatch")
    for name in ("dec.spacetime","dec.spacetime_eval","qada_opt001","qada402_qualify"):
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
    return {"schema":"qada403-v1","baseline":BASELINE,"protocol_blob":PROTOCOL_BLOB,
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
                    print(f"QADA-403: warning: temporary cleanup failed: {name}: {exc}",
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
        parser.exit(1,f"QADA-403: {exc}\n")


if __name__=="__main__":
    main()
