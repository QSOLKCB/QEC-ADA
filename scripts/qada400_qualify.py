#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""QADA-400: bounded common interface qualification and semantic replay."""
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
from dec.interface import canonical,require
from dec.models import inventory
from dec.reference import PreparedDecoder,radius_candidates,exact_candidates
from dec.evaluator import Evaluator
from dec.baselines import BinaryBaseline
from dec.native import BINARY,CLASSIFIER,native_batch,binary_classify
import qada303_archive as archive
import qada300_persistence as provenance

BASELINE="8aa48f823e0f17e09e420c822f228213495bc657"
PROTOCOL=ROOT/"fixtures/qada400_protocol.json"
PROTOCOL_BLOB="b01a533fd22baea66b806e72ed144f754ba940bf"
MAX_RECEIPT=4_000_000
SOURCES=("scripts/qada400_qualify.py","tests/test_qada400.py",
         "fixtures/qada400_protocol.json","research/QADA400_PROTOCOL.md",
         "docs/QADA400_DECODER_INTERFACE.md","dec/__init__.py","dec/interface.py",
         "dec/models.py","dec/reference.py","dec/evaluator.py","dec/baselines.py",
         "dec/native.py","dec/qec_decoder_cli.adb","qec_ada.gpr",
         ".github/workflows/validate.yml")
git,git_id=provenance.git,provenance.git_id
execution_provenance=provenance.execution_provenance
validate_provenance=provenance.validate_provenance
open_temp=archive.publication.open_temp
demand=require
sha=lambda raw:hashlib.sha256(raw).hexdigest()

_loaded_bytes=Path(__file__).read_bytes()
_loaded_code=sys._getframe().f_code
if compile(_loaded_bytes,_loaded_code.co_filename,"exec",dont_inherit=True,
           optimize=sys.flags.optimize)!=_loaded_code:
    raise RuntimeError("QADA-400 loaded source mismatch")
LOADED_SHA=sha(_loaded_bytes)
del _loaded_bytes,_loaded_code


def blob(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode("ascii")+b"\0"+raw).hexdigest()


def protocol():
    raw=PROTOCOL.read_bytes()
    require(blob(raw)==PROTOCOL_BLOB,"frozen protocol changed")
    p=json.loads(raw)
    require(p["baseline"]==BASELINE and p["models"]==[c.name for c in inventory()],
            "protocol inventory mismatch")
    for path,expected in p["frozen_blobs"].items():
        require(blob((ROOT/path).read_bytes())==expected,"frozen source changed: "+path)
    return p


def samples(code,tag,count=64):
    require(tag in ("higher","binary") and type(count) is int and 1<=count<=64,
            "sample inventory")
    for i in range(count):
        raw=bytes.fromhex(sha(f"qada400-evaluation-v1:{code.name}:{tag}:{i}".encode("ascii")))
        if tag=="higher":
            n=2+i%min(4,code.n-1)
            positions=[]
            for j in range(n):
                site=raw[j]%code.n
                while site in positions:
                    site=(site+1)%code.n
                positions.append(site)
            error=[0]*(2*code.n)
            for j,site in enumerate(positions):
                x,z=divmod(1+raw[8+j]%(code.p**2-1),code.p)
                error[site],error[code.n+site]=x,z
            yield tuple(error)
        else:
            yield tuple(v%code.p for v in raw[:2*code.n])


def native_identity():
    return {str(path.relative_to(ROOT)):sha(path.read_bytes()) for path in (BINARY,CLASSIFIER)}


def build_table(code,decoder,targets):
    return {s:decoder.decode(s) for s in targets}


def evaluate_cohort(code,errors,tables,evaluator):
    # All policies receive the same syndrome, never the planted coordinates.
    names=tuple(tables)
    totals={p:Counter({"STABILIZER_EQUIVALENT_SUCCESS":0,"NONTRIVIAL_LOGICAL":0,
                      "DETECTED_UNRESOLVED":0,"FOUND":0}) for p in names}
    statuses={p:Counter() for p in names}
    digests={p:hashlib.sha256() for p in names}
    paired={p:Counter() for p in names if p!=names[0]}
    count=0
    for error in errors:
        target=evaluator.measured(error)
        count+=1
        outcomes={}
        for policy,table in tables.items():
            result=table[target]
            outcome,residual=evaluator.evaluate(error,target,result)
            outcomes[policy]=outcome
            totals[policy][outcome]+=1
            totals[policy]["FOUND"]+=result.status=="FOUND"
            statuses[policy][result.status]+=1
            digests[policy].update(canonical({"error":error,"target":target,
                    "result":result.record(),"outcome":outcome,"residual":residual}))
        for policy in paired:
            paired[policy][outcomes[names[0]]+" -> "+outcomes[policy]]+=1
    report={}
    for policy in names:
        m=totals[policy]
        require(m["STABILIZER_EQUIVALENT_SUCCESS"]+m["NONTRIVIAL_LOGICAL"]+
                m["DETECTED_UNRESOLVED"]==count,"outcome inventory")
        report[policy]={"cases":count,"outcomes":dict(m),"statuses":dict(statuses[policy]),
                        "coverage":[m["FOUND"],count],
                        "logical_failure_rate":[m["NONTRIVIAL_LOGICAL"],count],
                        "unresolved_rate":[m["DETECTED_UNRESOLVED"],count],
                        "transcript_sha256":digests[policy].hexdigest()}
    return {"policies":report,"paired_reference":names[0],
            "paired_outcomes":{p:dict(v) for p,v in paired.items()},
            "uncertainty":"finite census or fixed descriptive samples; no population inference"}


def analyze(run_native=True):
    protocol()
    models={}
    observations={}
    binaries=native_identity() if run_native else None
    for code in inventory():
        start=time.perf_counter_ns()
        evaluator=Evaluator(code)
        config=code.name.startswith("config-")
        toric=code.name.startswith("toric")
        radius=PreparedDecoder(code,"config_radius_one" if config else "radius_one")
        if toric:
            cohorts={"radius_one":tuple(radius_candidates(code)),
                     "higher_weight":tuple(samples(code,"higher"))}
        elif config:
            cohorts={"radius_one":tuple(radius_candidates(code))}
        else:
            cohorts={"exhaustive":tuple(exact_candidates(code))}
        targets=(tuple(sorted({evaluator.measured(e) for es in cohorts.values() for e in es}))
                 if toric else tuple(product(range(code.p),repeat=len(code.rows))))
        # Include explicit valid-width nonrepresentatives for redundant toric checks.
        if toric:
            targets=tuple(sorted(set(targets)|{(1,)+(0,)*(len(code.rows)-1)}))
        prep=time.perf_counter_ns()-start
        start=time.perf_counter_ns()
        radius_table=build_table(code,radius,targets)
        tables={"radius_one":radius_table}
        observations[code.name]={"prepare_ns":prep,
                                 "radius_lookup_ns":time.perf_counter_ns()-start}
        if not toric and not config:
            start=time.perf_counter_ns()
            exact=PreparedDecoder(code,"exact_small")
            observations[code.name]["exact_prepare_ns"]=time.perf_counter_ns()-start
            start=time.perf_counter_ns()
            tables["exact_small"]=build_table(code,exact,targets)
            observations[code.name]["exact_lookup_ns"]=time.perf_counter_ns()-start
        native_count=0
        native_digest=None
        if run_native and code.p==3:
            start=time.perf_counter_ns()
            native=native_batch(code,targets)
            observations[code.name]["native_batch_ns"]=time.perf_counter_ns()-start
            for target,result in zip(targets,native):
                expected=radius_table[target]
                require((result.status,result.correction)==(expected.status,expected.correction),
                        "native radius-one differential mismatch: "+code.name)
            native_count=len(native)
            native_digest=sha(canonical([r.record() for r in native]))
        start=time.perf_counter_ns()
        outcomes={name:evaluate_cohort(code,errors,tables,evaluator)
                  for name,errors in cohorts.items()}
        observations[code.name]["evaluation_ns"]=time.perf_counter_ns()-start
        classifier_count=0
        classifier_digest=None
        if code.p==2:
            sample=tuple(samples(code,"binary"))
            stargets=tuple(sorted({evaluator.measured(e) for e in sample}))
            comparison={"radius_one":{s:tables["radius_one"][s] for s in stargets},
                        "exact_small":{s:tables["exact_small"][s] for s in stargets}}
            for policy in ("phase1i","qada104"):
                start=time.perf_counter_ns()
                comparison[policy]=build_table(code,BinaryBaseline(code,policy),stargets)
                observations[code.name][policy+"_ns"]=time.perf_counter_ns()-start
            outcomes["binary_comparator_sample"]=evaluate_cohort(code,sample,comparison,evaluator)
            if run_native:
                start=time.perf_counter_ns()
                checked={}
                for e in sample:
                    target=evaluator.measured(e)
                    # Include uncorrected residuals and all solved proposals;
                    # refused placeholders never enter the classifier.
                    residuals=[e]
                    for table in comparison.values():
                        _,residual=evaluator.evaluate(e,target,table[target])
                        if residual is not None:
                            residuals.append(residual)
                    for residual in residuals:
                        if residual not in checked:
                            label=evaluator.classify(residual)
                            require(binary_classify(code,residual)==label,
                                    "native binary classifier mismatch")
                            checked[residual]=label
                classifier_count=len(checked)
                classifier_digest=sha(canonical([[r,checked[r]] for r in sorted(checked)]))
                observations[code.name]["native_classifier_ns"]=time.perf_counter_ns()-start
        models[code.name]={"definition":code.definition(),"code_sha256":code.identity,
                          "rank":code.rank,"logical_sites":code.logical_sites,
                          "targets":len(targets),
                          "radius_results_sha256":sha(canonical([radius_table[s].record()
                                                                  for s in targets])),
                          "exact_results_sha256":sha(canonical([tables["exact_small"][s].record()
                                                               for s in targets]))
                                                  if "exact_small" in tables else None,
                          "native_lookup_checks":native_count,
                          "native_lookup_sha256":native_digest,
                          "native_classifier_checks":classifier_count,
                          "native_classifier_sha256":classifier_digest,
                          "cohorts":outcomes}
    if run_native:
        require(native_identity()==binaries,"native binary changed during experiment")
    observations["peak_process_rss_kib"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return {"models":models,"native_executed":run_native,"binary_sha256":binaries,
            "hypothesis_status":"EXPERIMENTAL","authority":"NONE",
            "qada104_promotion":"NEGATIVE_PRESERVED","persistence_promotion":"DEFERRED",
            "proof_status":"NO_NEW_FORMAL_PROOF_CLAIM"},observations


def source_snapshot():
    p=protocol()
    previous=archive.source_snapshot()
    commit,tree=previous["commit"],previous["tree"]
    hashes=dict(previous["source_sha256"])
    for path in sorted(set(SOURCES)|set(p["frozen_blobs"])):
        raw=(ROOT/path).read_bytes()
        require(raw==git("cat-file","blob",commit+":"+path),"source differs: "+path)
        hashes[path]=sha(raw)
    require(hashes[SOURCES[0]]==LOADED_SHA,"loaded source mismatch")
    for name in ("dec","dec.interface","dec.models","dec.reference",
                 "dec.evaluator","dec.baselines","dec.native"):
        module=sys.modules[name]
        path=str(Path(module.__file__).resolve().relative_to(ROOT))
        require(hashes.get(path)==module.LOADED_SHA,"loaded decoder source mismatch: "+name)
    require(git_id("HEAD")==commit,"Git HEAD changed")
    return {"commit":commit,"tree":tree,"source_sha256":hashes}


def require_snapshot(snapshot):
    require(source_snapshot()==snapshot,"source snapshot changed")


def experiment(snapshot=None):
    if snapshot is None:
        snapshot=source_snapshot()
    require_snapshot(snapshot)
    result,timing=analyze(True)
    require_snapshot(snapshot)
    return {"schema":"qada400-v1","baseline":BASELINE,"protocol_blob":PROTOCOL_BLOB,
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
                    print(f"QADA-400: warning: temporary cleanup failed: {name}: {exc}",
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
        parser.exit(1,f"QADA-400: {exc}\n")


if __name__=="__main__":
    main()
