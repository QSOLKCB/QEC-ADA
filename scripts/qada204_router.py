#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Independent algebra, scheduling and temporal observation qualification."""
import argparse
from collections import Counter
from fractions import Fraction
import hashlib
import itertools
import json
from pathlib import Path
import re
import statistics
import subprocess
import time

import qada202_oracle as algebra
import qada203_network as hilbert
import inv_tomo002 as tomo
from qada201_fault_lab import publish_many

ROOT=Path(__file__).resolve().parents[1]
BINARY=ROOT/"build/bin/qec_zero_router_cli"
PROTOCOL=ROOT/"fixtures/qada204_protocol.json"
PROTOCOL_BLOB="a279045b3c3a09b6faa55efc6bdbc67ff6e03edc"
MODES=("first_free","shortest","load_balance","mask_only","annihilation")
PATHS=("routing/qec_zero_router.ads","routing/qec_zero_router.adb",
       "routing/qec_zero_router_gate.ads","routing/qec_zero_router_gate.adb",
       "routing/qec_hilbert.ads","routing/qec_hilbert.adb",
       "routing/qec_hilbert_primitives.ads","routing/qec_hilbert_primitives.adb",
       "routing/qec_strowger.ads","routing/qec_strowger.adb",
       "codes/qec_dixon.ads","codes/qec_dixon.adb",
       "codes/qec_dixon_primitives.ads","codes/qec_dixon_primitives.adb",
       "codes/qec_tomo.ads","codes/qec_tomo.adb",
       "codes/qec_tomo_primitives.ads","codes/qec_tomo_primitives.adb",
       "src/qec_zero_router_cli.adb","spark/qec_zero_router.gpr",
       "scripts/qada204_router.py","tests/test_qada204.py",
       "scripts/qada202_oracle.py","scripts/qada203_network.py",
       "scripts/inv_tomo002.py","scripts/qada201_fault_lab.py",
       "scripts/qada201_diagnostics.py","fixtures/qada204_protocol.json",
       "research/QADA204_PROTOCOL.md","qec_ada.gpr",
       ".github/workflows/validate.yml",".github/workflows/proof.yml")
LIMIT=8_000_000


def require(ok,msg):
    if not ok:
        raise ValueError(msg)


def canonical(x):
    return (json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,
                       allow_nan=False)+"\n").encode("ascii")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def protocol():
    raw=PROTOCOL.read_bytes()
    blob=hashlib.sha1(b"blob "+str(len(raw)).encode("ascii")+b"\0"+raw).hexdigest()
    require(blob==PROTOCOL_BLOB,"protocol identity mismatch")
    return json.loads(raw)


def native(mode,rows=()):
    rows=tuple(rows)
    require(mode in MODES+("graph","witness","observe"),"invalid native mode")
    if mode in ("graph","witness"):
        require(not rows,"static probe accepts no tape")
    else:
        width=64 if mode=="observe" else 576
        require(len(rows)<=(20_000 if mode=="observe" else 128) and
                all(type(r) is str and len(r)==width and
                    re.fullmatch(r"[0-9]+",r) for r in rows),"invalid native tape")
    opts=dict(executable=str(BINARY.resolve(strict=True)),cwd=ROOT,
              input="".join(r+"\n" for r in rows).encode("ascii"),
              capture_output=True,check=True,shell=False,timeout=120)
    if mode=="graph":
        p=subprocess.run(["qec_zero_router_cli","graph"],**opts)
    elif mode=="witness":
        p=subprocess.run(["qec_zero_router_cli","witness"],**opts)
    elif mode=="observe":
        p=subprocess.run(["qec_zero_router_cli","observe"],**opts)
    elif mode=="first_free":
        p=subprocess.run(["qec_zero_router_cli","first_free"],**opts)
    elif mode=="shortest":
        p=subprocess.run(["qec_zero_router_cli","shortest"],**opts)
    elif mode=="load_balance":
        p=subprocess.run(["qec_zero_router_cli","load_balance"],**opts)
    elif mode=="mask_only":
        p=subprocess.run(["qec_zero_router_cli","mask_only"],**opts)
    else:
        p=subprocess.run(["qec_zero_router_cli","annihilation"],**opts)
    return [" ".join(l.split()) for l in p.stdout.decode("ascii").splitlines()]


def family():
    out=[algebra.add(algebra.basis(0),algebra.basis(i,s))
         for i in range(1,64) if algebra.basis_product(i,i)==(0,1)
         for s in (1,-1)]
    out.extend([algebra.add(algebra.basis(2),algebra.basis(11,-1)),
                algebra.basis(4)])
    require(len(out)==64 and len({tuple(x) for x in out})==64 and
            all(any(x) for x in out),"invalid algebra inventory")
    return out


def relations(elements):
    support=[sum(1<<i for i,v in enumerate(x) if v) for x in elements]
    products=[[algebra.mul(x,y) for y in elements] for x in elements]
    zero=[[not any(p) for p in row] for row in products]
    disjoint=[[not (x&y) for y in support] for x in support]
    return products,zero,disjoint


def render(x):
    return " ".join(map(str,x))


def graph_experiment():
    elements=family()
    products,z,d=relations(elements)
    expected=[render(x) for x in elements]
    edges=[]
    counter=Counter()
    for i,j in itertools.product(range(64),repeat=2):
        expected.append(f"{str(z[i][j]).upper()} {str(d[i][j]).upper()} "+
                        render(products[i][j]))
        counter[f"zero_{int(z[i][j])}_disjoint_{int(d[i][j])}"]+=1
        if z[i][j]:
            edges.append([i,j])
    require(native("graph")==expected,"native directed graph/product mismatch")
    asym=[[i,j] for i,j in edges if not z[j][i]]
    x=algebra.add(algebra.basis(0),algebra.basis(9))
    y=elements[62]
    w=elements[63]
    xy,yx=algebra.mul(x,y),algebra.mul(y,x)
    left,right=algebra.mul(xy,w),algebra.mul(x,algebra.mul(y,w))
    control=[xy,yx,left,right,algebra.mul(algebra.basis(1),algebra.basis(2))]
    require(not any(xy) and any(yx) and not any(left) and any(right) and
            any(control[-1]) and asym,"algebra negative control failed")
    require(native("witness")==[render(v) for v in control],"native witness mismatch")
    return {"elements":elements,"directed_zero_edges":edges,
            "asymmetric_zero_edges":asym,"predicate_cross_counts":dict(counter),
            "witnesses":control,"product_transcript_sha256":sha(canonical(expected))},z,d


def draw(*args):
    return hashlib.sha256(":".join(map(str,("qada204-holdout-v1",*args))).encode()).digest()


def corpus():
    rows=[]
    x_label=family().index(algebra.add(algebra.basis(0),algebra.basis(9)))
    for batch in range(128):
        jobs=[]
        for i in range(8):
            h=draw(batch,i,"job")
            s,t,kind,bank,service=h[0]%64,h[1]%64,h[2]%64,h[3]%4,1+h[4]%4
            # Prespecified adversarial stratum: directional annihilators
            # share an exclusive bank, while equal algebra labels can
            # use different banks. Shared directed endpoints induce load.
            if batch%4==0 and i<4:
                s,t=0,1
                kind=(x_label,62,x_label,62)[i]
                bank=(0,0,1,2)[i]
                service=4
            raw=draw(batch,i,"payload",0)+draw(batch,i,"payload",1)
            data="".join(str(v%3) for v in raw)
            jobs.append((s,t,kind,bank,service,data))
        rows.append(jobs)
    return rows


def tape(rows):
    return ["".join(f"{s:02d}{t:02d}{k:02d}{b}{service}{data}"
                    for s,t,k,b,service,data in jobs) for jobs in rows]


def schedule(jobs,batch,mode,z,d):
    g=hilbert.Graph()
    if batch%3==0:
        g.closed.update(((0,1),(2,3)))
    waiting=set(range(8))
    active={}
    result=[None]*8
    tick=0
    ident=0
    searches=explored=blocked=peak=peak_use=0
    while waiting or active:
        for i in sorted(active):
            end,rid=active[i]
            if end==tick:
                require(g.release(rid)=="RELEASED "+jobs[i][5],"oracle release mismatch")
                del active[i]
        while len(active)<4:
            candidates=[]
            for i in sorted(waiting):
                s,t,k,b,service,data=jobs[i]
                if any(jobs[j][3]==b for j in active):
                    continue
                r=g.route(1 if mode==0 else 3,s,t)
                searches+=1
                explored+=r[2]
                if mode==0 and r[0]!="FOUND":
                    blocked+=1
                    r=g.route(3,s,t)
                    searches+=1
                    explored+=r[2]
                if r[0]!="FOUND":
                    blocked+=1
                if not g.valid(s,t,r):
                    continue
                load=sum(g.used[a,b] for a,b in zip(r[3],r[3][1:]))
                penalty=0
                if mode==3:
                    penalty=sum(not d[k][jobs[j][2]] for j in active)
                elif mode==4:
                    penalty=sum(int(not z[k][jobs[j][2]])+
                                int(not z[jobs[j][2]][k]) for j in active)
                score=(0,0,0) if mode==0 else (0,0,r[1]) if mode==1 else (
                    penalty,load,r[1])
                candidates.append((score,i,r))
            if not candidates:
                break
            _,i,r=min(candidates,key=lambda item:(item[0],item[1]))
            s,t,_,bank,service,data=jobs[i]
            require(all(jobs[j][3]!=bank for j in active),"exclusive bank conflict")
            g.pending=(s,t,r)
            ident+=1
            require(g.reserve(ident,data)=="ACCEPTED","oracle reserve mismatch")
            active[i]=(tick+service,ident)
            waiting.remove(i)
            result[i]=(tick,tick+service,r[1],r[2],len(r[3]),*r[3])
            peak=max(peak,len(active))
            peak_use=max(peak_use,max(g.used.values(),default=0))
        c=g.stats()
        require(c[5]==len(active) and c[-2:]==(0,0),"oracle ledger mismatch")
        if not waiting and not active:
            break
        require(active and tick<32,"bounded scheduling deadlock")
        tick+=1
    require(all(x is not None for x in result) and c[4]==0 and not g.active,
            "oracle final capacity mismatch")
    return result,(searches,explored,blocked,peak,peak_use,c[4],c[-2],c[-1])


def routing_experiment(z,d):
    rows=corpus()
    inputs=tape(rows)
    expected={}
    stats={}
    conflicts=Counter()
    for jobs in rows:
        for a,b in itertools.combinations(jobs,2):
            x,y=a[2],b[2]
            conflict=a[3]==b[3]
            conflicts[f"bank_conflict_{int(conflict)}_mask_disjoint_{int(d[x][y])}"]+=1
            conflicts[f"bank_conflict_{int(conflict)}_mutual_zero_{int(z[x][y] and z[y][x])}"]+=1
    for m,name in enumerate(MODES):
        records=[]
        summaries=[]
        lines=[]
        for batch,jobs in enumerate(rows):
            result,summary=schedule(jobs,batch,m,z,d)
            records.extend(result)
            summaries.append(summary)
            lines.extend(render(r) for r in result)
            lines.append(render(summary))
        expected[name]=lines
        ends=[r[1] for r in records]
        reciprocal=[Fraction(1,t) for t in ends]
        jain=sum(reciprocal)**2/(len(ends)*sum(x*x for x in reciprocal))
        stats[name]={"completed":len(records),"total_latency":sum(ends),
                     "max_latency":max(ends),"total_wait":sum(r[0] for r in records),
                     "jain_reciprocal_latency":[jain.numerator,jain.denominator],
                     "route_cost":sum(r[2] for r in records),
                     "searches":sum(s[0] for s in summaries),
                     "explored":sum(s[1] for s in summaries),
                     "blocked_proposals":sum(s[2] for s in summaries),
                     "peak_active":max(s[3] for s in summaries),
                     "peak_edge_use":max(s[4] for s in summaries),
                     "final_use":sum(s[5] for s in summaries),
                     "leakage":sum(s[6] for s in summaries),
                     "debt":sum(s[7] for s in summaries),
                     "transcript_sha256":sha(canonical(lines))}
        require(len(records)==1024 and all(s[5:]==(0,0,0) for s in summaries),
                "route acceptance gate failed")
    samples={name:[] for name in MODES}
    for rotation in range(5):
        for name in MODES[rotation:]+MODES[:rotation]:
            start=time.perf_counter_ns()
            actual=native(name,inputs)
            elapsed=time.perf_counter_ns()-start
            require(actual==expected[name],"native scheduling mismatch: "+name)
            samples[name].append(elapsed)
    medians={k:statistics.median(v) for k,v in samples.items()}
    a,b=stats["annihilation"],stats["load_balance"]
    primary=a["total_latency"]<b["total_latency"] and a["max_latency"]<=b["max_latency"]
    timing_pass=medians["annihilation"]<=2*medians["load_balance"]
    return {"requests":1024,"batches":128,"tape_sha256":sha(canonical(inputs)),
            "policies":stats,"resource_predicate_counts":dict(conflicts),
            "latency_criterion_met":primary}, {
                "process_ns":samples,"median_ns":medians,"overhead_criterion_met":timing_pass,
                "disposition":"QUALIFIED_EXPERIMENTAL" if primary and timing_pass else "NEGATIVE",
                "timing_not_authenticated":True}


def echelon(rows):
    pivots={}
    selected=[]
    for n,row in enumerate(rows):
        r=list(row)
        for i in range(64):
            if not r[i]:
                continue
            if i in pivots:
                d=r[i]
                r=[(a-d*b)%3 for a,b in zip(r,pivots[i])]
            else:
                pivots[i]=[(a*r[i])%3 for a in r]
                selected.append(n)
                break
    return pivots,selected


def observation_rows(name,horizon):
    if name=="scalar":
        b=[[1]*64]
    elif name=="coordinate":
        b=[[1]+[0]*63]
    else:
        b=[list(r) for r in zip(*tomo.COLS[3 if name=="combined" else 4])]
    return [r[k:]+r[:k] for k in range(horizon) for r in b]


def inverse(matrix):
    a=[list(r)+[int(i==j) for j in range(64)] for i,r in enumerate(matrix)]
    for i in range(64):
        p=next((j for j in range(i,64) if a[j][i]),None)
        require(p is not None,"singular selected observation matrix")
        a[i],a[p]=a[p],a[i]
        a[i]=[v*a[i][i]%3 for v in a[i]]
        for j in range(64):
            if j!=i and a[j][i]:
                d=a[j][i]
                a[j]=[(x-d*y)%3 for x,y in zip(a[j],a[i])]
    require(all(row[:64]==[int(i==j) for j in range(64)] for i,row in enumerate(a)),
            "inverse elimination failure")
    return [r[64:] for r in a]


def apply(rows,state):
    return [sum(a*b for a,b in zip(r,state))%3 for r in rows]


def reconstruct(inv,selected,rows,observed):
    candidate=apply(inv,[observed[i] for i in selected])
    return candidate if apply(rows,candidate)==observed else None


def temporal_experiment():
    ranks={}
    minimum={}
    for name in ("scalar","coordinate","combined","quadratic"):
        rows=observation_rows(name,64)
        width=len(rows)//64
        ranks[name]=[len(echelon(rows[:h*width])[0]) for h in range(1,65)]
        minimum[name]=next((i+1 for i,r in enumerate(ranks[name]) if r==64),None)
    h=minimum["quadratic"]
    require(h is not None and h>1 and minimum["scalar"] is None,"rank control")
    rows=observation_rows("quadratic",h)
    short=observation_rows("quadratic",h-1)
    pivots,_=echelon(short)
    free=next(i for i in range(64) if i not in pivots)
    hidden=[0]*64
    hidden[free]=1
    for i in sorted(pivots,reverse=True):
        hidden[i]=-sum(pivots[i][j]*hidden[j] for j in range(i+1,64))%3
    require(any(hidden) and not any(apply(short,hidden)) and any(apply(rows,hidden)),
            "short horizon witness")
    _,selected=echelon(rows)
    inv=inverse([rows[i] for i in selected])
    states=[[int(i==j) for j in range(64)] for i in range(64)]
    states.extend([[v%3 for v in draw("state",i,0)+draw("state",i,1)] for i in range(128)])
    states.append(hidden)
    inputs=[]
    expected=[]
    for state in states:
        x=state[:]
        for _ in range(h):
            row="".join(map(str,x))
            inputs.append(row)
            expected.append(str(tomo.dense_key(row,4)))
            x=x[-1:]+x[:-1]
    actual=native("observe",inputs)
    require(actual==expected,"native temporal readout mismatch")
    for n,state in enumerate(states):
        observed=[v for k in actual[n*h:(n+1)*h] for v in tomo.digits(int(k),9)]
        require(reconstruct(inv,selected,rows,observed)==state,"state reconstruction mismatch")
    redundant=next(i for i in range(len(rows)) if i not in selected)
    corrupted=apply(rows,states[-2])
    corrupted[redundant]=(corrupted[redundant]+1)%3
    require(reconstruct(inv,selected,rows,corrupted) is None,"inconsistent observation accepted")
    return {"ranks":ranks,"minimum_full_rank_horizon":minimum,"short_horizon":h-1,
            "short_horizon_rank":len(pivots),"hidden_witness":hidden,
            "selected_rows":selected,"basis_reconstructions":64,"seeded_reconstructions":128,
            "witness_reconstruction":1,"native_frames":len(inputs),
            "corrupted_observation_refused":True,"readout_sha256":sha(canonical(actual)),
            "state_sha256":sha(canonical(states))}


def source():
    subprocess.run(["git","diff","--quiet","HEAD","--"],cwd=ROOT,
                   check=True,shell=False,timeout=15)
    c=subprocess.run(["git","rev-parse","HEAD"],cwd=ROOT,check=True,
                     capture_output=True,shell=False,timeout=15).stdout.decode().strip()
    t=subprocess.run(["git","rev-parse","HEAD^{tree}"],cwd=ROOT,check=True,
                     capture_output=True,shell=False,timeout=15).stdout.decode().strip()
    require(all(re.fullmatch(r"[0-9a-f]{40}",v) for v in (c,t)),"invalid source identity")
    return {"commit":c,"tree":t,"binary_sha256":sha(BINARY.read_bytes()),
            "files":{p:sha((ROOT/p).read_bytes()) for p in PATHS},
            "approved_qada202_blobs":tomo.frozen(),
            "historical_qada202_blobs":tomo.HISTORICAL_PINNED}


def receipt():
    protocol()
    s=source()
    graph,z,d=graph_experiment()
    route,times=routing_experiment(z,d)
    temporal=temporal_experiment()
    require(s==source(),"source changed")
    body={"schema":"qec-ada.qada204.receipt.v1","source":s,"graph":graph,
          "routing":route,"temporal":temporal}
    return {**body,"sha256":sha(canonical(body))},times


def verify(path):
    with path.open("rb") as stream:
        raw=stream.read(LIMIT+1)
    require(len(raw)<=LIMIT,"receipt size bound")
    r,_=receipt()
    require(raw==canonical(r),"semantic replay mismatch")
    return r


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("create","verify"))
    p.add_argument("path",type=Path)
    p.add_argument("--observations",type=Path)
    a=p.parse_args()
    if a.action=="verify" and a.observations:
        p.error("timings not authenticated")
    try:
        if a.action=="create":
            r,t=receipt()
            outputs=[]
            if a.observations:
                outputs.append((a.observations,canonical({"receipt":r["sha256"],"observations":t})))
            outputs.append((a.path,canonical(r)))
            publish_many(outputs)
            print("Observational costs",json.dumps(t,sort_keys=True))
        else:
            r=verify(a.path)
        print(json.dumps({"graph":{"edges":len(r["graph"]["directed_zero_edges"]),
                                  "asymmetric":len(r["graph"]["asymmetric_zero_edges"]),
                                  "predicates":r["graph"]["predicate_cross_counts"]},
                          "routing":r["routing"],
                          "temporal":r["temporal"]},sort_keys=True))
        print("PASS QADA-204",r["sha256"])
    except (OSError,ValueError,subprocess.SubprocessError) as exc:
        p.exit(1,f"FAIL QADA-204: {exc}\n")


if __name__=="__main__":
    main()
