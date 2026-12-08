"""QADA-504: independent interval oracle, observation admission and sealed replay."""
import argparse
from collections import Counter
import hashlib
import itertools
import json
from pathlib import Path
import random
import subprocess
import qada500_audit
import qada502_verify as qec

ROOT = Path(__file__).resolve().parents[1]
MODES = ("strowger", "panel", "crossbar", "ess", "tdm", "packet")
FAULTS = ("none", "drop", "duplicate", "delay", "corrupt", "late", "misroute")
PIN = {"commit":"c514a4ecd2a9bd815558010e1b3f7821f3bce588",
       "tree":"98b9818bd1043fd784a0f5336059b764536344dc",
       "files":{
           "LICENSE":"453a36ac037066d6506ae380d55d3e4a24674f1d",
           "LICENSE_POLICY.md":"f7bb6c5930c861c04fabc417229fbbaf6a42a58d",
           "docs/STROWGER_SYNDROME_EXCHANGE.md":"29a4c59694f050221a111b2c9281c8e31a9b2c23",
           "docs/PANEL_SEPARATED_CONTROL_EXCHANGE.md":"4e3923039d56473e99887ddeee9e5cba91ff77d8",
           "docs/CROSSBAR_CONTENTION.md":"a0ae5f3bd709afb19035742b2e8d551c68d1cbaa",
           "docs/CROSSBAR_CONTINUITY.md":"33af2b11cb8547e1b3784124e530acfa0d164e88",
           "docs/ESS_CALL_PROCESSING.md":"d278b17c60b42ecffb150a1bcbae90cce8ecbd41",
           "docs/DIGITAL_TIME_DIVISION_SWITCHING.md":"19ac6639dc3e78cfeef0b2599860fd9e488d07ac",
           "docs/PACKET_FABRIC_AND_SOFTSWITCH.md":"1b94da367358598092037550f460eb437a7e480b",
           "src/qec/routing/strowger/exchange.py":"f849e1bf136b74707b6499792a371391b40b1d68",
           "src/qec/routing/panel/core.py":"1da57a3d5f9a4440c6fe29daedef0e7fe2638f3b",
           "src/qec/routing/packet/core.py":"bb2c2627c8efdc7d8da97c53815407c4c39f02f5",
           "src/qec/routing/ess/lifecycle.py":"8d496a165fcffb0401c815ceb77f6cb75ff7df59"}}

def require(ok, why):
    if not ok:
        raise ValueError(why)

def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")

def sha(x):
    return hashlib.sha256(canonical(x)).hexdigest()

def integer(x, lo, hi):
    return type(x) is int and lo <= x <= hi

def validate(batch):
    require(type(batch) is dict and set(batch)=={"mode","epoch","capacity","ttl","requests"},"batch shape")
    require(batch["mode"] in MODES and integer(batch["epoch"],0,65535)
            and integer(batch["capacity"],0,4) and integer(batch["ttl"],1,16),"batch bounds")
    rows=batch["requests"]
    require(type(rows) is list and 1<=len(rows)<=64,"batch size")
    previous=0
    for r in rows:
        require(type(r) is list and len(r)==6 and
                all(integer(x,0,h) for x,h in zip(r,(4095,3,3,1,255,6))),"request")
        require(r[0]>=previous,"noncanonical arrival order")
        previous=r[0]
    return batch

def encode(batch):
    validate(batch)
    head=[MODES.index(batch["mode"]),batch["epoch"],len(batch["requests"]),batch["capacity"],batch["ttl"]]
    return "".join(" ".join(map(str,row))+"\n" for row in [head,*batch["requests"]])

def resources(mode,src,dst,route):
    # Independent graph description: two middle nodes, four ingress and egress ports.
    links={2*src+route,8+4*route+dst,16+src,20+dst}
    if mode in ("strowger","panel","tdm","packet"):
        links.add(24+route)
    if mode=="panel":
        links.add(26+src%2)
    return links

def routes(mode,dst):
    if mode=="tdm": return [dst%2]
    preferred=dst//2 if mode=="panel" else dst%2 if mode=="ess" else 0
    return [preferred,1-preferred]

def schedule(batch):
    validate(batch)
    mode=batch["mode"]
    ttl=batch["ttl"]
    duration=dict(zip(MODES,(3,4,2,2,1,2)))[mode]
    ledger=[]  # (owner, start, finish, resource set); no mutable donor state
    alloc=[]; wire=[]
    for i,(tick,src,dst,kind,byte,fault) in enumerate(batch["requests"],1):
        if mode in MODES[:3]: starts=[tick]
        elif mode=="ess": starts=[tick,tick+2]
        elif mode=="tdm": starts=range(tick+(dst-tick)%4,tick+ttl+1,4)
        else: starts=range(tick,tick+ttl+1)
        candidates=((start,route,resources(mode,src,dst,route))
                    for start in starts if start+duration<=tick+ttl
                    for route in routes(mode,dst))
        # A future reservation owns the ordered resource timeline until finish.
        selected=next((x for x in candidates
                       if all(end<=x[0] or not (links & x[2]) for _,_,end,links in ledger)),None)
        status=1 if mode in MODES[:3] and duration<=ttl else 3
        if selected is not None:
            start,route,links=selected
            waiting=sum(a[2]>tick and a[1]==0 and batch["requests"][a[0]-1][1]==src for a in alloc)
            if mode=="packet" and start>tick and waiting>=batch["capacity"]:
                status=2
            else:
                status=0
                finish=start+duration
                ledger.append((i,start,finish,links))
        if status:
            alloc.append([i,status,-1,-1,-1,0]); continue
        alloc.append([i,0,start,finish,route,sum(1<<r for r in links)])
        if fault==1: continue
        at=finish+(8 if fault==3 else ttl+1 if fault==5 else 0)
        wire.append([i,batch["epoch"],src,(dst+1)%4 if fault==6 else dst,kind,at,byte^1 if fault==4 else byte])
        if fault==2:
            wire.append([i,batch["epoch"],src,dst,kind,finish+1,byte])
    return alloc,wire

def continuity(batch,alloc):
    """Walk actual selected edges and independently check exclusive time intervals."""
    require(len(alloc)==len(batch["requests"]),"allocation count")
    intervals={r:[] for r in range(28)}
    witnesses=[]
    for i,(r,a) in enumerate(zip(batch["requests"],alloc),1):
        tick,src,dst,kind,byte,fault=r
        require(a[0]==i and a[1] in range(4),"allocation identity")
        if a[1]:
            require(a[2:]==[-1,-1,-1,0],"refusal allocated resources"); continue
        _,_,start,end,path,mask=a
        require(tick<=start<end<=tick+batch["ttl"] and path in (0,1),"allocation bounds")
        require(0<=mask<2**28,"resource mask")
        selected={j for j in range(28) if mask>>j&1}
        first=[j for j in selected if j<8]
        second=[j for j in selected if 8<=j<16]
        require(len(first)==len(second)==1,"path length")
        ingress,middle=divmod(first[0],2)
        middle2,egress=divmod(second[0]-8,4)
        require((ingress,middle,middle2,egress)==(src,path,path,dst),"disconnected route")
        require(selected==resources(batch["mode"],src,dst,path),"resource substitution")
        for res in selected:
            require(all(end<=a0 or start>=b0 for a0,b0,_ in intervals[res]),"resource contention")
            intervals[res].append((start,end,i))
        witnesses.append({"id":i,"path":[src,4+path,6+dst],"start":start,"release":end,
                          "resources":sorted(selected)})
    # Every reservation has a finite release, no ambient active ledger.
    return witnesses

def receive(batch,alloc,wire):
    """Validate observed identity and payload against the sealed intake, not planted errors."""
    observations=sorted(wire,key=lambda w:(w[5],w[0]))
    by_id={i:[] for i in range(1,len(alloc)+1)}
    for w in observations:
        require(len(w)==7 and w[0] in by_id,"unknown observation identity")
        by_id[w[0]].append(w)
    rows=[]; eligible=[]
    for i,r in enumerate(batch["requests"],1):
        tick,src,dst,kind,byte,_=r
        envelope={"epoch":batch["epoch"],"id":i,"source":src,"destination":dst,
                  "readout":"ideal" if kind==0 else "imperfect","syndrome_hex":f"{byte:02x}"}
        ws=by_id[i]
        a=alloc[i-1]
        if a[1]:
            require(not ws,"wire emitted for refused allocation")
            status={1:"busy",2:"queue_full",3:"allocation_timeout"}[a[1]]
        elif not ws: status="drop"
        elif len(ws)!=1: status="duplicate"
        else:
            w=ws[0]
            if w[1:5]!=[batch["epoch"],src,dst,kind]: status="identity_mismatch"
            elif not a[3]<=w[5]<=tick+batch["ttl"]: status="delivery_timeout"
            elif w[6]!=byte: status="payload_mismatch"
            else:
                status="delivered"
                eligible.append((i,src,dst,w[5]))
        rows.append({"envelope":envelope,"envelope_sha256":sha(envelope),"observations":ws,"status":status})
    # Refuse both sides of an inversion within the same endpoint stream.
    reordered=set()
    for (i,s,d,t),(j,s2,d2,t2) in itertools.combinations(eligible,2):
        if (s,d)==(s2,d2) and t>t2:
            reordered.update((i,j))
    for i in reordered:
        rows[i-1]["status"]="reordered"
    return rows

def simulate(batch,native=None):
    alloc,wire=schedule(batch)
    if native is not None:
        p=subprocess.run([str(Path(native).resolve())],input=encode(batch),text=True,
                         capture_output=True,timeout=10,check=True)
        actual=[]
        for a in alloc:
            actual.append("A "+" ".join(map(str,a))+"\n")
            actual.extend("W "+" ".join(map(str,w))+"\n" for w in wire if w[0]==a[0])
        require(p.stdout=="".join(actual),"native/reference transcript mismatch")
    result={"input":batch,"allocations":alloc,"wire":wire,"continuity":continuity(batch,alloc),
            "admission":receive(batch,alloc,wire)}
    return {**result,"sha256":sha(result)}

def readout_cases():
    _,synd,_,_,_=qec.model()
    for p in (0,1,3,1026,2**20-1):
        true=synd[p&1023]+16*synd[p>>10]
        for mask in (0,1,128,255):
            yield p,true,mask,true^mask

def campaign():
    """Prespecified bounded coverage: every byte, all fault classes and pressure."""
    for m,mode in enumerate(MODES):
        for block in range(4):
            yield {"mode":mode,"epoch":m*100+block,"capacity":2,"ttl":16,
                   "requests":[[8*i,i%4,i%4,i%2,block*64+i,0] for i in range(64)]}
        for fault in range(1,7):
            yield {"mode":mode,"epoch":m*100+10+fault,"capacity":2,"ttl":16,
                   "requests":[[0,0,0,0,17,fault],[4,0,0,0,33,0]]}
        # Same-arrival pressure, then deadline too short for any TDM slot.
        yield {"mode":mode,"epoch":m*100+20,"capacity":1,"ttl":16,
               "requests":[[0,0,0,0,i,0] for i in range(12)]}
        yield {"mode":mode,"epoch":m*100+21,"capacity":0,"ttl":1,
               "requests":[[0,0,3,1,255,0]]}
        rng=random.Random(504+m)
        for seed in range(16):
            ticks=sorted(rng.randrange(20) for _ in range(24))
            yield {"mode":mode,"epoch":m*100+30+seed,"capacity":seed%5,"ttl":1+seed%16,
                   "requests":[[tick,rng.randrange(4),rng.randrange(4),rng.randrange(2),
                                rng.randrange(256),rng.randrange(7)] for tick in ticks]}

        # Real measured syndrome bytes, isolated from the evaluator's planted truth.
        yield {"mode":mode,"epoch":m*100+50,"capacity":2,"ttl":16,
               "requests":[[8*i,i%4,i%4,int(mask!=0),measured,0]
                           for i,(_,_,mask,measured) in enumerate(readout_cases())]}

def readout_demo(decoder,batches):
    # Truth only in this separate evaluator; transport sees measured bytes.
    _,_,_,_,expected=qec.model()
    table=qec.native_table(decoder) if decoder is not None else expected
    require(table==expected,"decoder table drift")
    result=[]
    for batch in batches:
        if batch["input"]["epoch"]%100!=50: continue
        for (p,true,mask,measured),admission in zip(readout_cases(),batch["admission"]):
            require(admission["status"]=="delivered","readout transport refused")
            received=int(admission["envelope"]["syndrome_hex"],16)
            require(received==measured and admission["observations"][0][6]==measured,"readout byte changed")
            require(admission["envelope"]["readout"]==("imperfect" if mask else "ideal"),"readout identity changed")
            result.append({"mode":batch["input"]["mode"],"pattern_evaluator_only":p,
                           "ideal_syndrome":true,"readout_mask":mask,"measured_syndrome":measured,
                           "received_syndrome":received,"decoder_decision":table.get(received)})
    require(len(result)==120,"readout coverage")
    return result

def native_negatives(native):
    if native is None: return {"status":"NOT_RUN","cases":0}
    cases=[
        "6 0 1 2 16\n0 0 0 0 0 0\n",
        "0 0 0 2 16\n",
        "0 0 65 2 16\n",
        "0 0 1 5 16\n0 0 0 0 0 0\n",
        "0 0 1 2 0\n0 0 0 0 0 0\n",
        "0 0 1 2 16\n0 0 0 0 256 0\n",
        "0 0 1 2 16\n0 4 0 0 0 0\n",
        "0 0 1 2 16\n0 0 0 0 0 7\n",
        "0 0 1 2 16\n0 0 0 0 00 0\n",
        "0 0 1 2 16\n0 0 0 0 -1 0\n",
        "0 0 2 2 16\n1 0 0 0 0 0\n0 0 0 0 0 0\n",
        "0 0 1 2 16\n0 0 0 0 0 0\nextra\n",
        "0 0 1 2 16\n",
        "0 0 1 2 16\n0 0 0 0 0 0 "+("1"*200)+"\n",
    ]
    for case in cases:
        p=subprocess.run([str(Path(native).resolve())],input=case,text=True,
                         capture_output=True,timeout=10,check=False)
        require(p.returncode!=0 and not p.stdout,"native malformed input admitted")
    return {"status":"PASS","cases":len(cases)}

def make_report(native=None,decoder=None,donor=None):
    batches=[simulate(b,native) for b in campaign()]
    counts={mode:dict(sorted(Counter(row["status"] for b in batches if b["input"]["mode"]==mode
                                  for row in b["admission"]).items())) for mode in MODES}
    # Every fault and control must actually be observed, not merely declared.
    all_counts=Counter(row["status"] for b in batches for row in b["admission"])
    require(set(all_counts)=={"delivered","busy","queue_full","allocation_timeout","drop","duplicate",
                              "reordered","identity_mismatch","delivery_timeout","payload_mismatch"},"missing outcome coverage")
    for b in batches:
        if b["input"]["epoch"]%100<4:
            require(all(r["status"]=="delivered" for r in b["admission"]),"clean byte coverage")
    result={"schema":"qada504.transport.v1","status":"PASS","batches":batches,"batch_count":len(batches),
            "request_count":sum(len(b["admission"]) for b in batches),"counts":counts,
            "outcomes":dict(sorted(all_counts.items())),"readout_evaluator":readout_demo(decoder,batches),
            "native_negative_controls":native_negatives(native),
            "native":"PASS" if native is not None else "NOT_RUN",
            "decoder_table":"PASS" if decoder is not None else "NOT_RUN",
            "donor_objects":qada500_audit.verify_row(PIN,donor) if donor is not None else None,
            "donor_execution":"NOT_RUN","physical_claim":False}
    return {**result,"sha256":sha(result)}

def verify_report(receipt,native=None,decoder=None,donor=None):
    # Reconstruct full frozen inputs and outputs; a self-consistent rehash is insufficient.
    require(canonical(receipt)==canonical(make_report(native,decoder,donor)),"receipt replay mismatch")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--native",type=Path,required=True)
    p.add_argument("--decoder",type=Path,required=True)
    p.add_argument("--donor",type=Path)
    p.add_argument("--verify",type=Path)
    args=p.parse_args()
    if args.verify:
        require(args.verify.stat().st_size<=32*1024*1024,"oversize receipt")
        def unique(pairs):
            out={}
            for k,v in pairs:
                require(k not in out,"duplicate receipt key")
                out[k]=v
            return out
        verify_report(json.loads(args.verify.read_text(),object_pairs_hook=unique),args.native,args.decoder,args.donor)
        print("PASS: complete receipt replay")
    else:
        print(json.dumps(make_report(args.native,args.decoder,args.donor),sort_keys=True,indent=2,allow_nan=False))
if __name__=="__main__":
    main()
