#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""QADA-306: adaptive candidate ordering behind the full independent oracle."""
from __future__ import annotations

import argparse
from collections import Counter
from fractions import Fraction
from functools import lru_cache
import json
import os
from pathlib import Path
import resource
import stat
import subprocess
import sys
import tempfile
import time
from types import MappingProxyType

import qada206_integrated as legacy
import qada302_dirac_bridge as bridge
import qada304_hidden_state as hidden
import qada305_newton as newton

archive = hidden.archive
comp = bridge.comp
ROOT = Path(__file__).resolve().parents[1]
BASELINE = "7fdea3a52698d5d906805fbb4b0404bc04c3b702"
BINARY = ROOT/"build/bin/qec_adaptive_cli"
MAX_RECEIPT = 8_000_000
MAX_NATIVE_ROWS = 8192
PER_CLASS = 10
POLICIES = ("fixed","recurrence","history","markov","hmm","raw",
            "structural_commuting","structural")
MASKS = MappingProxyType({
    "none": (),
    "single": ((0,1),),
    "cancel": ((0,1),(1,2)),
    "combined_kernel": ((0,1),(10,1),(20,1)),
    "quadratic_kernel": ((0,1),(1,1),(3,1),(50,1),(51,2)),
})
LABEL_MASK = MappingProxyType(dict(zip(("period2","period3","iid","burst"),
                      ("single","cancel","quadratic_kernel","combined_kernel"))))
FAMILY = MappingProxyType({v:k for k,v in LABEL_MASK.items()})
CANONICAL_IDS = tuple(MASKS)
canonical,sha = archive.canonical,archive.sha
git,git_id = archive.git,archive.git_id
execution_provenance = archive.diagnostic.execution_provenance
validate_provenance = archive.diagnostic.validate_provenance
open_temp = archive.publication.open_temp
SOURCES = tuple(sorted(set(
    ("scripts/qada306_adaptive.py","tests/test_qada306.py",
     "research/QADA306_PROTOCOL.md","invariants/qec_adaptive_gate.ads",
     "invariants/qec_adaptive_gate.adb","src/qec_adaptive_cli.adb",
     "spark/qec_adaptive.gpr") + tuple(legacy.PATHS) + hidden.SOURCES
    + newton.SOURCES + bridge.SOURCES)))

_loaded_bytes = Path(__file__).read_bytes()
_loaded_code = sys._getframe().f_code
if compile(_loaded_bytes,_loaded_code.co_filename,"exec",
           dont_inherit=True,optimize=sys.flags.optimize)!=_loaded_code:
    raise RuntimeError("QADA-306 executing code differs from source snapshot")
LOADED_SHA=sha(_loaded_bytes)
del _loaded_bytes,_loaded_code


def demand(ok,message):
    if not ok:
        raise ValueError(message)


def trits(value,n=64):
    demand(type(value) is str and len(value)==n and set(value)<=set("012"),
           "invalid trit vector")
    return value


def dense(mask):
    result=[0]*64
    for i,d in mask:
        result[i]=(result[i]+d)%3
    return "".join(map(str,result))


DELTAS=MappingProxyType({name:dense(mask) for name,mask in MASKS.items()})


def scalar_repair(observed,delta):
    trits(observed)
    trits(delta)
    return "".join(str((int(x)-int(y))%3) for x,y in zip(observed,delta))


def prepared_repair(observed,name):
    trits(observed)
    demand(name in MASKS,"unknown prepared mask")
    result=list(observed)
    for i,d in MASKS[name]:
        result[i]=str((int(result[i])-d)%3)
    return "".join(result)


def add_mask(expected,mask):
    result=list(expected)
    for i,d in mask:
        result[i]=str((int(result[i])+d)%3)
    return "".join(result)


def delta_for(observed,candidate):
    return "".join(str((int(x)-int(y))%3) for x,y in zip(observed,candidate))


def exact_gate(candidate,expected,eligible):
    trits(candidate)
    trits(expected)
    demand(type(eligible) is bool,"invalid gate flag")
    return eligible and candidate==expected


def side_tape(family,seed):
    # New observation identities, distinct from QADA-303/304 query tapes.
    demand(family in archive.FAMILIES,"invalid side-channel family")
    raw=bytes.fromhex(sha((seed+":side:"+family).encode("ascii")))
    if family in ("period2","period3"):
        period=int(family[-1])
        return "".join(str(int(i%period==raw[0]%period)) for i in range(12))
    if family=="burst":
        start=raw[0]%10
        return "".join(str(int(start<=i<start+3)) for i in range(12))
    return "".join(str(v%2) for v in raw[:12])


def fresh_cases():
    # Fresh identities and QADA-206 fault semantics; existing independent
    # projection and route oracle, not old evaluation tapes.
    controls=legacy.bridge_controls()
    previous="0"*64
    cases=[]
    for mode,kind in enumerate(legacy.CLASSES):
        for index in range(PER_CLASS):
            seed=f"qada306-integration-v1:{kind}:{index}"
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
            family=FAMILY.get(kind,"iid")
            tape=side_tape(family,seed)
            if index%3==0:
                tape=hidden.corrupt(tape,64,"qada306",seed)
            if index%5==0:
                tape=side_tape("iid",seed+":misleading")
            # Separate synthetic residual readout. Only the generator sees truth.
            measured=list(delta_for(actual,expected)[:6])
            if index%4==0:
                measured[0]=str((int(measured[0])+1)%3)
            cases.append({"id":seed,"class":kind,"snapshot":data,"checkpoint":saved,
                          "observed":actual,"expected":expected,"eligible":eligible,
                          "native_tape":f"{mode:02d}{int(guard)}{data}{saved}{expected}",
                          "full_reference":full,"observation":tape,
                          "residual_measurement":"".join(measured)})
    return cases


@lru_cache(maxsize=2)
def feature_maps(model):
    demand(model in ("left_swap","kernel_sign"),"unsupported structural model")
    c,a=comp.projectors(comp.models()[model])
    d,k,_,_=bridge.compression(c,a,bridge.operators()["bridge_swap"])
    return c,a,d,k


def features(residual,model="kernel_sign"):
    x=comp.vector(tuple(map(int,trits(residual,6))))
    return tuple(v for matrix in feature_maps(model) for v in comp.mv(matrix,x))


def distance(a,b):
    return sum(x!=y for x,y in zip(a,b))


def prepare():
    return {model:MappingProxyType({name:features(delta[:6],model)
                                    for name,delta in DELTAS.items()})
            for model in ("left_swap","kernel_sign")}


def ordering(policy,tape,residual,history,models,exact,plan):
    # No expected bytes, admission flag, evaluator class or truth in this API.
    demand(policy in POLICIES,"unknown policy")
    archive.validate_tape(tape)
    trits(residual,6)
    if policy=="fixed":
        return CANONICAL_IDS
    if policy=="recurrence":
        diagnosis=archive.diagnostic.diagnose(tape)
        periods={p for group in diagnosis.values() for method in group.values()
                 if method["flag"] for p in method["periods"]}
        first={2:"single",3:"cancel"}.get(next(iter(periods))) if len(periods)==1 else None
        return tuple(sorted(CANONICAL_IDS,key=lambda n:(n!=first,CANONICAL_IDS.index(n))))
    if policy=="history":
        labels=history["labels"] if history["status"]=="HISTORICAL_MATCH" else []
        first=LABEL_MASK[labels[0]] if len(labels)==1 and labels[0] in LABEL_MASK else None
        return tuple(sorted(CANONICAL_IDS,key=lambda n:(n!=first,CANONICAL_IDS.index(n))))
    if policy in ("markov","hmm"):
        posterior=hidden.predict(models,exact,tape,policy)["posterior"]
        scores={LABEL_MASK[label]:p for label,p in zip(hidden.LABELS,posterior)}
        return tuple(sorted(CANONICAL_IDS,key=lambda n:(-scores.get(n,Fraction(0)),
                                                       CANONICAL_IDS.index(n))))
    model="left_swap" if policy=="structural_commuting" else "kernel_sign"
    signature=tuple(map(int,residual)) if policy=="raw" else features(residual,model)
    candidates=({n:tuple(map(int,v[:6])) for n,v in DELTAS.items()}
                if policy=="raw" else plan[model])
    return tuple(sorted(CANONICAL_IDS,key=lambda n:(distance(signature,candidates[n]),
                                                   CANONICAL_IDS.index(n))))


def search(observed,expected,eligible,order,fallback):
    trits(observed)
    trits(expected)
    demand(type(order) in (tuple,list) and len(order)==len(CANONICAL_IDS)
           and set(order)==set(CANONICAL_IDS),"candidate order is not a permutation")
    demand(type(eligible) is bool,"invalid eligibility")
    demand((fallback is None and not eligible) or
           (eligible and type(fallback) is str and len(fallback)==64),"fallback boundary")
    checks=[]
    for name in tuple(order)+(("fallback",) if fallback is not None else ()):
        if name=="fallback":
            candidate=trits(fallback)
            delta=delta_for(observed,candidate)
        else:
            delta=DELTAS[name]
            candidate=prepared_repair(observed,name)
            demand(candidate==scalar_repair(observed,delta),"prepared repair parity")
        accepted=exact_gate(candidate,expected,eligible)
        checks.append({"id":name,"delta":delta,"candidate":candidate,"accepted":accepted})
        if accepted:
            break
    selected=checks[-1] if checks[-1]["accepted"] else None
    return {"status":"ACCEPTED" if selected else "REFUSED",
            "payload":selected["candidate"] if selected else None,
            "selected":selected["id"] if selected else None,
            "checks":checks,"candidate_count":len(checks),"authority":"NONE"}


def native_checks(rows):
    demand(len(rows)<=MAX_NATIVE_ROWS and all(
        type(row) is str and len(row)==193 and row[0] in "01"
        and set(row[1:])<=set("012") for row in rows),"invalid native check batch")
    output=subprocess.run([str(BINARY.resolve(strict=True))],
                          input="".join(row+"\n" for row in rows).encode("ascii"),
                          capture_output=True,check=True,timeout=60,shell=False,cwd=ROOT)
    result=output.stdout.decode("ascii").splitlines()
    demand(len(result)==len(rows) and all(len(row)==65 and row[0] in "01"
           and set(row[1:])<=set("012") for row in result),"invalid native check output")
    return result


def native_identity():
    return {str(p.relative_to(ROOT)):sha(p.read_bytes()) for p in (BINARY,legacy.BINARY)}


def analyze(run_native=False):
    start=time.perf_counter_ns()
    cases=fresh_cases()
    expected=[case["full_reference"] for case in cases]
    observations={}
    binaries=native_identity() if run_native else None
    if run_native:
        for mode in ("scalar","opt"):
            actual,elapsed=legacy.native(mode,[case["native_tape"] for case in cases])
            demand(actual==expected,"Generation II full transcript mismatch: "+mode)
            observations["legacy_"+mode+"_ns"]=elapsed
        fallbacks=[line.split()[2] if case["eligible"] else None
                   for case,line in zip(cases,actual)]
    else:
        # Reference-only test mode is explicitly not native evidence.
        fallbacks=[case["expected"] if case["eligible"] else None for case in cases]
    observations["oracle_and_legacy_ns"]=time.perf_counter_ns()-start
    bind=archive.binding()
    with tempfile.TemporaryDirectory(prefix="qada306-") as tmp:
        path=Path(tmp)/"history.sqlite3"
        start=time.perf_counter_ns()
        archive.provision(path,bind)
        archive.append(path,bind,archive.history_records())
        with archive.read_snapshot(path,bind) as (db,rows,root):
            train=hidden.training([json.loads(row[3]) for row in rows])
            models,exact=hidden.fit(train)
            plan=prepare()
            observations["prepare_and_audit_ns"]=time.perf_counter_ns()-start
            observations["archive_bytes"]=path.stat().st_size
            outcomes={}
            samples={p:[] for p in POLICIES}
            # Alternate matched passes; cache state is not OS-cold.
            for turn in range(2):
                for policy in (POLICIES if turn==0 else tuple(reversed(POLICIES))):
                    start=time.perf_counter_ns()
                    current=[]
                    for case,fallback in zip(cases,fallbacks):
                        history=archive.indexed_lookup(db,case["observation"]) if policy=="history" else {}
                        order=ordering(policy,case["observation"],case["residual_measurement"],
                                       history,models,exact,plan)
                        result=search(case["observed"],case["expected"],case["eligible"],order,fallback)
                        demand(result["status"]==("ACCEPTED" if case["eligible"] else "REFUSED")
                               and (result["payload"]==case["expected"] if case["eligible"]
                                    else result["payload"] is None),"incorrect adaptive disposition")
                        current.append({"id":case["id"],"order":list(order),"result":result})
                    samples[policy].append(time.perf_counter_ns()-start)
                    if turn==0:
                        outcomes[policy]=current
                    else:
                        demand(current==outcomes[policy],"warm replay mismatch")
            observations["policy_pass_ns"]=samples
    rows=[]
    reference=[]
    summaries={}
    for policy in POLICIES:
        stats=Counter()
        for case,item in zip(cases,outcomes[policy]):
            result=item["result"]
            stats["cases"]+=1
            stats["accepted"]+=result["status"]=="ACCEPTED"
            stats["refused"]+=result["status"]=="REFUSED"
            stats["fallback"]+=result["selected"]=="fallback"
            stats["candidate_checks"]+=result["candidate_count"]
            stats["wrong_accepted"]+=result["payload"] is not None and result["payload"]!=case["expected"]
            for check in result["checks"]:
                rows.append(str(int(case["eligible"]))+case["expected"]+case["observed"]+check["delta"])
                reference.append(str(int(check["accepted"]))+check["candidate"])
        summaries[policy]=dict(stats)
    if run_native:
        start=time.perf_counter_ns()
        demand(native_checks(rows)==reference,"native candidate/gate differential mismatch")
        observations["native_differential_ns"]=time.perf_counter_ns()-start
        demand(native_identity()==binaries,"native binary changed during experiment")
    continuous,continuous_times=newton.analyze()
    observations["continuous_ns"]=continuous_times
    observations["peak_process_rss_kib"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    semantic={"cases":cases,"policies":outcomes,"summary":summaries,
              "archive_root":root,"training_sha256":sha(canonical(train)),
              "legacy_full_transcript_sha256":sha(canonical(expected)),
              "candidate_transcript_sha256":sha(canonical(reference)),
              "candidate_checks":len(rows),"native_checks":len(rows) if run_native else 0,
              "native_executed":run_native,"binary_sha256":binaries,
              "continuous":{"summary":continuous["summary"],
                            "result_sha256":sha(canonical(continuous)),
                            "hypothesis_status":continuous["hypothesis_status"]},
              "hypothesis_status":"EXPERIMENTAL","authority":"NONE"}
    return semantic,observations


def source_snapshot():
    commit=git_id("HEAD")
    tree=git_id(commit+"^{tree}")
    paths=set(SOURCES)
    for path in git("ls-files","-z","--",*legacy.DIRS,"src").decode().split("\0"):
        if path.endswith((".adb",".ads")):
            paths.add(path)
    hashes={}
    for path in sorted(paths):
        raw=(ROOT/path).read_bytes()
        demand(raw==git("cat-file","blob",commit+":"+path),"source differs: "+path)
        hashes[path]=sha(raw)
    demand(hashes["scripts/qada306_adaptive.py"]==LOADED_SHA
           and hashes["scripts/qada304_hidden_state.py"]==hidden.LOADED_SHA
           and hashes["scripts/qada305_newton.py"]==newton.LOADED_SHA
           and hashes["scripts/qada302_dirac_bridge.py"]==bridge.LOADED_SHA,
           "loaded source mismatch")
    archived=archive.source_snapshot()
    demand(archived["commit"]==commit and archived["tree"]==tree
           and all(hashes[p]==h for p,h in archived["source_sha256"].items()),
           "archive dependency mismatch")
    legacy.original_kernel()
    legacy.tomo.frozen()
    demand(git_id("HEAD")==commit,"Git HEAD changed")
    return {"commit":commit,"tree":tree,"source_sha256":hashes}


def require_snapshot(snapshot):
    demand(source_snapshot()==snapshot,"source snapshot changed")


def experiment(snapshot=None):
    if snapshot is None:
        snapshot=source_snapshot()
    require_snapshot(snapshot)
    result,timing=analyze(run_native=True)
    require_snapshot(snapshot)
    return {"schema":"qada306-v1","algorithm":"adaptive-candidate-order-v1",
            "baseline":BASELINE,"source_sha256":snapshot["source_sha256"],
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
                    print(f"QADA-306: warning: temporary cleanup failed: {name}: {exc}",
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
            print(canonical({"summary":report["result"]["summary"],
                             "observations_ns":report["observations_ns"]}).decode("ascii"),end="")
        elif args.command=="create":
            print(create(args.path))
        else:
            print(verify(args.path))
    except (ValueError,OSError,subprocess.SubprocessError) as exc:
        parser.exit(1,f"QADA-306: {exc}\n")


if __name__=="__main__":
    main()
