#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Opt-in bounded integrated classical QEC execution and semantic evidence."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import hashlib
import json
from pathlib import Path
import re
import statistics
import subprocess
import tempfile
import time

import qada200_bridge as bridge
import qada202_oracle as algebra
import qada203_network as hilbert
import inv_tomo002 as tomo
import qada106_observatory as legacy
import qada206_journal as journal
from qada201_fault_lab import publish_many

ROOT=Path(__file__).resolve().parents[1]
BINARY=ROOT/"build/bin/qec_resilient_cli"
PERF=ROOT/"build/bin/qec_perf"
PROTOCOL=ROOT/"fixtures/qada206_protocol.json"
PROTOCOL_BLOB="b2f6cb936a9ab9fe5c83563c60ecea88e3f0830e"
CLASSES=("clean","single","cancel","combined_kernel","quadratic_kernel",
         "persistent","checkpoint","codec","temporal","blocked","guard","stale")
LIMIT=8_000_000
V1_KERNEL={
    "codes/qec_gf3.adb":"44ce2271098a548c7fd0e90cd3591c90eda237cd",
    "codes/qec_gf3.ads":"da6e46ee546865ea789555110b0176a708be791a",
    "codes/qec_linear_gf3.adb":"6f06596b258313413855e2031d85b54fbb62918a",
    "codes/qec_linear_gf3.ads":"cf56756df585d91c5d34f568ad24ca5990002386",
    "codes/qec_proof_kernel.adb":"b475577cb4a79a6f8fae05d5c7507261f6abb900",
    "codes/qec_proof_kernel.ads":"9743b20b459bdcb58f6d1954f55b5d25bfd8f938",
    "codes/qec_toric.adb":"6f6404a9a1e024e864b7d2ac1603991087057d02",
    "codes/qec_toric.ads":"ee75417e3dc65da1e30870e9a26ca69fc688816b",
    "src/qec_perf.adb":"129d52a5477162aee843fdfc710e9fa782f46c33",
}
# Explicit dependency inventory; include all executing Ada units in
# these directories, plus imported evidence/oracle helpers and fixtures.
DIRS=("codes","routing","invariants","decode","spectral")
PATHS=("src/qec_resilient_cli.adb","src/qec_perf.adb","spark/qec_resilient.gpr",
       "scripts/qada206_integrated.py","scripts/qada206_journal.py","tests/test_qada206.py",
       "scripts/qada200_bridge.py","scripts/verify_qada200_sources.py",
       "scripts/qada202_oracle.py","scripts/qada203_network.py","scripts/inv_tomo002.py",
       "scripts/qada106_observatory.py","scripts/verify_qada101_sources.py",
       "scripts/qada201_fault_lab.py","scripts/qada201_diagnostics.py",
       "fixtures/qada206_protocol.json","fixtures/qada200/context.json",
       "fixtures/qada200/continue.json","fixtures/qada200/guard.json",
       "fixtures/qada200_sources.json","formal/registry.json",
       "fixtures/qutrit-css-decoupling-v1.json","fixtures/qada101_sources.json",
       "qec_ada.gpr",".github/workflows/validate.yml",".github/workflows/proof.yml")


def require(ok,msg):
    if not ok:
        raise ValueError(msg)


def canonical(x):
    return (json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,
                       allow_nan=False)+"\n").encode("ascii")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def blob(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode("ascii")+b"\0"+raw).hexdigest()


def protocol():
    raw=PROTOCOL.read_bytes()
    require(blob(raw)==PROTOCOL_BLOB,"frozen protocol changed")
    p=json.loads(raw)
    require(tuple(p["classes"])==CLASSES and p["per_class"]==100,"protocol inventory")
    return p


def original_kernel():
    for p,b in V1_KERNEL.items():
        require(blob((ROOT/p).read_bytes())==b,"released kernel differs: "+p)
    return V1_KERNEL.copy()


def source():
    subprocess.run(["git","diff","--quiet","HEAD","--"],cwd=ROOT,
                   check=True,shell=False,timeout=15)
    c=subprocess.run(["git","rev-parse","HEAD"],cwd=ROOT,check=True,
                     capture_output=True,shell=False,timeout=15).stdout.decode().strip()
    t=subprocess.run(["git","rev-parse","HEAD^{tree}"],cwd=ROOT,check=True,
                     capture_output=True,shell=False,timeout=15).stdout.decode().strip()
    require(all(re.fullmatch(r"[0-9a-f]{40}",v) for v in (c,t)),"source identity")
    paths=set(PATHS)
    for d in DIRS:
        paths.update(str(p.relative_to(ROOT)) for p in (ROOT/d).glob("*.ad[bs]"))
    return {"commit":c,"tree":t,"binary_sha256":sha(BINARY.read_bytes()),
            "legacy_binary_sha256":sha(PERF.read_bytes()),
            "files":{p:sha((ROOT/p).read_bytes()) for p in sorted(paths)},
            "v1_kernel_blobs":original_kernel(),
            "approved_qada202_blobs":tomo.frozen(),
            "historical_qada202_blobs":tomo.HISTORICAL_PINNED}


def bridge_controls():
    base=ROOT/"fixtures/qada200"
    context=bridge.parse(bridge.read_bounded(base/"context.json"))
    results={}
    for mode in ("continue","guard"):
        request=bridge.parse(bridge.read_bounded(base/(mode+".json")))
        r=bridge.receipt(context,request)
        b=r["result"]
        require(b["status"]==mode and not b["authorization_granted"] and
                not b["closure_proved"] and any(x["status"]=="open"
                for x in b["context"]["residuals"]),"bridge boundary")
        bridge.verify(context,request,bridge.canonical(r))
        results[mode]=r
    return results


def oracle(data):
    require(type(data) is str and len(data)==36 and set(data)<=set("012"),"input")
    x,z=[int(v) for v in data[:18]],[int(v) for v in data[18:]]
    # Independent row-gather on periodic 3x3, not native prepared checks.
    sx,sz=[],[]
    for i in range(3):
        for j in range(3):
            k=2*(3*i+j)
            px=2*(3*((i-1)%3)+j)
            py=2*(3*i+(j-1)%3)
            nx=2*(3*((i+1)%3)+j)
            ny=2*(3*i+(j+1)%3)
            sx.append((z[px]-z[k]+z[py+1]-z[k+1])%3)
            sz.append((x[ny]-x[k]+x[k+1]-x[nx+1])%3)
    a=x+[0]*46
    b=[0]*32+z+[0]*14
    return "".join(map(str,sx+sz+[v%3 for v in algebra.mul(a,b)[:46]]))


def mutate(row,kind,previous):
    if kind=="stale":
        return previous
    changes={"single":((0,1),),"persistent":((0,1),),"checkpoint":((0,1),),
             "cancel":((0,1),(1,2)),
             "combined_kernel":((0,1),(10,1),(20,1)),
             "quadratic_kernel":((0,1),(1,1),(3,1),(50,1),(51,2))}
    x=list(map(int,row))
    for i,d in changes.get(kind,()):
        x[i]=(x[i]+d)%3
    return "".join(map(str,x))


def corpus(bridges):
    records=[]
    previous="0"*64
    for mode,kind in enumerate(CLASSES):
        for n in range(100):
            ident=len(records)+1
            seed=f"qada206-integrated-v1:{kind}:{n}"
            raw=hashlib.sha256((seed+":0").encode()).digest()+hashlib.sha256((seed+":1").encode()).digest()
            data="".join(str(v%3) for v in raw[:36])
            expected=oracle(data)
            saved=data if kind!="checkpoint" else str((int(data[0])+1)%3)+data[1:]
            guard=bridges["guard" if kind=="guard" else "continue"]["result"]["status"]=="continue"
            tape=f"{mode:02d}{int(guard)}{data}{saved}{expected}"
            initial=mutate(expected,kind,previous)
            previous=expected
            flags=[int(tomo.dense_key(initial,m)!=tomo.dense_key(expected,m)) for m in (0,3,4)]
            initial_ok=initial==expected and kind not in ("codec","temporal")
            checkpoint=saved==data
            retry=not initial_ok and checkpoint
            exact_final=initial_ok or retry and kind!="persistent"
            codec_ok=kind!="codec" or retry
            temporal_ok=kind!="temporal" or retry
            accepted=exact_final and checkpoint and codec_ok and temporal_ok and guard and kind!="blocked"
            flags += [int(v) for v in (initial_ok,retry,checkpoint,codec_ok,temporal_ok,accepted,guard)]
            result="".join(map(str,flags))
            if accepted:
                s=3*int(data[0])+int(data[1])
                t=3*int(data[2])+int(data[3])
                r=hilbert.Graph().route(3,s,t)
                require(r[0]=="FOUND","oracle route")
                result+=" ACCEPTED "+expected+" "+" ".join(map(str,(r[1],len(r[3]),*r[3])))
            else:
                result+=" REFUSED"
            records.append({"id":ident,"class":kind,"snapshot":data,"checkpoint":saved,
                            "expected":expected,"initial":initial,"tape":tape,"result":result})
    return records


def native(mode,rows=()):
    rows=tuple(rows)
    require(mode in ("scalar","opt","gate") and len(rows)<=1200,"native mode/count")
    require((mode=="gate" and not rows) or (mode!="gate" and all(
        type(r) is str and len(r)==139 and re.fullmatch(r"[0-9]+",r) for r in rows)),
        "invalid native tape")
    opts=dict(executable=str(BINARY.resolve(strict=True)),cwd=ROOT,
              input="".join(r+"\n" for r in rows).encode("ascii"),
              capture_output=True,check=True,shell=False,timeout=120)
    start=time.perf_counter_ns()
    if mode=="scalar":
        p=subprocess.run(["qec_resilient_cli","scalar"],**opts)
    elif mode=="opt":
        p=subprocess.run(["qec_resilient_cli","opt"],**opts)
    else:
        p=subprocess.run(["qec_resilient_cli","gate"],**opts)
    elapsed=time.perf_counter_ns()-start
    result=[" ".join(l.split()) for l in p.stdout.decode("ascii").splitlines()]
    require(len(result)==(64 if mode=="gate" else len(rows)),"native row count")
    return result,elapsed


def legacy_probe(records):
    # Same released source blobs, rebuilt here, not historical executable.
    rows=records[:1024]
    tape="".join(r["snapshot"]+"\n" for r in rows).encode("ascii")
    expected=[r["expected"][:18] for r in rows]
    fixture=json.loads((ROOT/"fixtures/qutrit-css-decoupling-v1.json").read_bytes())
    require(legacy.expected_output(tape,3,3,fixture).decode().splitlines()==expected,
            "independent toric oracle mismatch")
    times={"scalar":[],"opt":[]}
    opts=dict(executable=str(PERF.resolve(strict=True)),cwd=ROOT,input=tape,
              capture_output=True,check=True,shell=False,timeout=90)
    for n in range(4):
        for mode in (("scalar","opt") if n%2==0 else ("opt","scalar")):
            start=time.perf_counter_ns()
            if mode=="scalar":
                p=subprocess.run(["qec_perf","scalar","3","3","1024"],**opts)
            else:
                p=subprocess.run(["qec_perf","opt","3","3","1024"],**opts)
            elapsed=time.perf_counter_ns()-start
            lines=p.stdout.decode().splitlines()
            require(lines[4:]==expected,"released kernel comparison")
            fields={k:int(v) for k,v in (l.split("=") for l in lines[:4])}
            require(set(fields)=={"prepare_ns","kernel_ns","rss_kib","count"} and
                    fields["count"]==1024 and fields["rss_kib"]>0,"legacy metrics")
            times[mode].append({**fields,"process_ns":elapsed})
    return {"inputs":1024,"syndrome_sha256":sha(canonical(expected)),
            "comparison":"toric-only unprotected subset; not equivalent to integrated work"},times


def journal_records(records):
    # Snapshot includes exact input, checkpoint and protocol-bound expected result.
    return [(canonical({k:r[k] for k in ("id","class","snapshot","checkpoint","expected","tape")}),
             r["result"].encode("ascii")) for r in records]


def journal_run(path,binding,records,create=False,interrupt_at=None):
    if create:
        journal.provision(path,binding)
    status=Counter()
    start=time.perf_counter_ns()
    with closing(journal.open_existing(path)) as c:
        journal.audit(c,binding,records,allow_prefix=True)
        for ident,(snapshot,result) in enumerate(records,1):
            status[journal.stage(c,binding,ident,snapshot)]+=1
            try:
                status[journal.finish(c,binding,ident,snapshot,result,
                                      interrupt=ident==interrupt_at)]+=1
            except InterruptedError:
                require(ident==interrupt_at,"unexpected interruption")
                status["INTERRUPTED"]+=1
                break
        journal.audit(c,binding,records,allow_prefix=interrupt_at is not None)
    return dict(status),time.perf_counter_ns()-start


def persist(action,path,binding,records):
    require(action in ("init","resume"),"invalid journal action")
    if action=="init":
        require(not path.exists(),"journal already exists")
    else:
        require(path.is_file(),"missing journal; explicit init required")
    return journal_run(path,binding,records,create=action=="init")


def journal_experiment(binding,records):
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/"kernel.sqlite3"
        first,t1=journal_run(p,binding,records,True,601)
        second,t2=journal_run(p,binding,records)
        require(first.get("INTERRUPTED")==1 and first.get("COMMITTED")==600
                and second.get("COMMITTED")==600,"restart inventory")
        # Two separate SQLite connections compete on the same already
        # staged ID in a fresh journal; only one result is committed.
        q=Path(tmp)/"race.sqlite3"
        journal.provision(q,binding)
        snapshot,result=records[0]
        with closing(journal.open_existing(q)) as c:
            journal.stage(c,binding,1,snapshot)
        def contender():
            with closing(journal.open_existing(q)) as c:
                return journal.finish(c,binding,1,snapshot,result)
        with ThreadPoolExecutor(max_workers=2) as pool:
            raced=sorted(pool.map(lambda _:contender(),range(2)))
        require(raced==["COMMITTED","EXISTING"],"duplicate commit")
        with closing(journal.open_existing(q)) as c:
            journal.audit(c,binding,records[:1])
            try:
                journal.finish(c,binding,1,snapshot,b"forged")
            except ValueError:
                pass
            else:
                raise ValueError("changed immutable result admitted")
        return {"first":first,"restart":second,"duplicate_race":raced,
                "committed":1200,"records_sha256":sha(canonical(
                    [[sha(a),sha(b)] for a,b in records]))}, {"first_ns":t1,"restart_ns":t2}


def experiment(s):
    bridges=bridge_controls()
    records=corpus(bridges)
    tape=[r["tape"] for r in records]
    expected=[r["result"] for r in records]
    gate,_=native("gate")
    require(gate==["0"]*63+["1"],"native gate truth table")
    # Validate full native outputs against independent oracle before
    # accepting any journal entry. Timing samples remain separate.
    samples={"scalar":[],"opt":[]}
    for n in range(4):
        for mode in (("scalar","opt") if n%2==0 else ("opt","scalar")):
            actual,elapsed=native(mode,tape)
            require(actual==expected,"native integrated result mismatch: "+mode)
            samples[mode].append(elapsed)
    summary={}
    for kind in CLASSES:
        cohort=[r for r in records if r["class"]==kind]
        c=Counter(trials=len(cohort))
        for r in cohort:
            flag,status,*payload=r["result"].split()
            c["accepted"]+=status=="ACCEPTED"
            c["refused"]+=status=="REFUSED"
            c["retried"]+=flag[4]=="1"
            c["effective_result_fault"]+=r["initial"]!=r["expected"]
            c["initial_failed"]+=flag[3]=="0"
            if r["initial"]!=r["expected"]:
                for k,j in (("scalar_missed",0),("combined_missed",1),("quadratic_missed",2)):
                    c[k]+=flag[j]=="0"
            if status=="ACCEPTED":
                require(payload[0]==r["expected"],"incorrect accepted payload")
        summary[kind]=dict(c)
    totals=sum((Counter(v) for v in summary.values()),Counter())
    require(totals["trials"]==1200 and totals["accepted"]+totals["refused"]==1200,
            "cohort inventory")
    require(all(summary[k]["refused"]==100 for k in ("persistent","checkpoint","blocked","guard")),
            "refusal gate")
    binding=sha(canonical({"source":s,"protocol":sha(PROTOCOL.read_bytes()),
                           "tape":sha(canonical(tape))}))
    ledger,journal_times=journal_experiment(binding,journal_records(records))
    baseline,baseline_times=legacy_probe(records)
    body={"summary":summary,"totals":dict(totals),"wrong_accepted":0,
          "tape_sha256":sha(canonical(tape)),"transcript_sha256":sha(canonical(expected)),
          "records":records,"bridge_receipts":bridges,"journal":ledger,
          "journal_binding":binding,"legacy":baseline,"gate_cases":64}
    observations={"protected_process_ns":samples,
                  "protected_median_ns":{k:statistics.median(v) for k,v in samples.items()},
                  "legacy_toric_only":baseline_times,"journal":journal_times,
                  "timings_not_authenticated":True}
    return body,observations


def receipt():
    protocol()
    s=source()
    e,t=experiment(s)
    require(source()==s,"source changed")
    body={"schema":"qec-ada.qada206.receipt.v1","source":s,
          "protocol_sha256":sha(PROTOCOL.read_bytes()),"evidence":e}
    return {**body,"sha256":sha(canonical(body))},t


def verify(path):
    with path.open("rb") as stream:
        raw=stream.read(LIMIT+1)
    require(len(raw)<=LIMIT,"receipt limit")
    r,_=receipt()
    require(raw==canonical(r),"semantic replay mismatch")
    return r


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("create","verify","init","resume"))
    p.add_argument("path",type=Path)
    p.add_argument("--observations",type=Path)
    a=p.parse_args()
    if a.action!="create" and a.observations:
        p.error("observations only on create")
    try:
        if a.action=="create":
            r,t=receipt()
            outputs=[]
            if a.observations:
                outputs.append((a.observations,canonical({"receipt":r["sha256"],"observations":t})))
            outputs.append((a.path,canonical(r)))
            publish_many(outputs)
            print("Observed process and journal costs",json.dumps(t,sort_keys=True))
        elif a.action=="verify":
            r=verify(a.path)
        else:
            # Opt-in persistent research journal; re-evaluate native work
            # and compare prior bytes before resuming. No trust effects.
            r,_=receipt()
            e=r["evidence"]
            result,_=persist(a.action,a.path,e["journal_binding"],journal_records(e["records"]))
            print("Journal",json.dumps(result,sort_keys=True))
        print(json.dumps({k:r["evidence"][k] for k in
              ("summary","totals","wrong_accepted","journal","legacy","gate_cases")},sort_keys=True))
        print("PASS QADA-206",r["sha256"])
    except (OSError,ValueError,TypeError,subprocess.SubprocessError) as exc:
        p.exit(1,f"FAIL QADA-206: {exc}\n")


if __name__=="__main__":
    main()
