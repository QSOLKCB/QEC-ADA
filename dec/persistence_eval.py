# SPDX-License-Identifier: MPL-2.0
"""Evaluator-side training provenance, independent scoring, and held-out cohort."""
from collections import Counter
from itertools import combinations
import hashlib
import json
import sys
from .interface import canonical, require, loaded_source
from .geometry import consecutive
from .geometry_eval import inventory, samples, independent_cost
from .spacetime_eval import HistoryEvaluator
from .persistence import Archive, Record

LOADED_SHA=loaded_source(__file__,sys._getframe().f_code)
CLASSES=("clean","single","adjacent_pair","nonmatched_pair","pair_readout",
         "separate_rounds","readout_only","pair_extra")


def train():
    rows=[]
    for code,group,t in inventory():
        if group!="development":
            continue
        lab=HistoryEvaluator(code,t)
        for i,(label,obs,_,count) in enumerate(samples(lab,consecutive(code).pairs)):
            require(count==1,"historical row multiplicity")
            rows.append(Record(code.name,code.identity,i,code.p,obs,label))
    rows.sort(key=lambda r:(r.model,r.sample))
    archive=Archive(tuple(rows))
    require(len(archive.rows)==96 and Counter(r.label for r in archive.rows)==
            {label:12 for label in CLASSES},"training inventory")
    # Round-trip the persisted representation before inference.
    return Archive.from_record(json.loads(canonical(archive.record())),archive.identity)


def observation_key(obs):
    # Independently compute the clipped feature using explicit value sets.
    terminal=sum(x!=0 for x in obs.terminal)
    initial=sum(x!=0 for x in obs.noisy[0])
    mismatch=len([i for i in range(len(obs.terminal)) if obs.terminal[i]!=obs.noisy[-1][i]])
    return tuple(0 if n==0 else 1 if n==1 else 2 for n in (terminal,initial,mismatch))


def independent_counts(archive,obs,policy):
    counts=Counter()
    for r in archive.rows:
        if policy!="global_frequency" and observation_key(r.observation)!=observation_key(obs):
            continue
        label=r.label
        if policy=="shuffled_history":
            label=CLASSES[(CLASSES.index(label)+1)%8]
        counts[label]+=1
    return tuple(counts[k] for k in CLASSES)


def independent_label(lab,states,pairs):
    n,t=lab.code.n,lab.horizon
    layers=[{i:s for i,s in enumerate(states[r*n:(r+1)*n]) if s} for r in range(t)]
    sizes=[len(d) for d in layers]
    weight=sum(sizes)
    measurements=len([s for s in states[t*n:] if s])
    matched=[False]*t
    for r,row in enumerate(layers):
        matched[r]=any(a in row and b in row and row[a]==row[b] for a,b in pairs)
    if weight==0 and measurements<=1:
        return ("clean","readout_only")[measurements]
    if weight==1 and measurements==0:
        return "single"
    if weight==2 and 2 in sizes:
        r=sizes.index(2)
        if matched[r] and measurements<=1:
            return ("adjacent_pair","pair_readout")[measurements]
        if measurements==0 and len(set(layers[r].values()))==1 and not matched[r]:
            return "nonmatched_pair"
    if weight==2 and max(sizes)==1 and measurements==0:
        events=[next(iter(row.items())) for row in layers if row]
        (i,a),(j,b)=events
        if a==b and (min(i,j),max(i,j)) in pairs:
            return "separate_rounds"
    if weight==3 and 2 in sizes and 1 in sizes and measurements==0 and matched[sizes.index(2)]:
        return "pair_extra"
    return "other"


def check_selection(lab,obs,pool,pairs,archive,base,policy,result,detail):
    """Full independent candidate reconstruction, ranking and coset admission."""
    counts=independent_counts(archive,obs,policy)
    support=sum(counts)
    ranked=[]
    for states in pool:
        physical=independent_cost(lab,states,pairs)
        require(physical is not None and physical[0]==obs,"history reconstruction")
        _,net,cost=physical
        label=independent_label(lab,states,pairs)
        count=counts[CLASSES.index(label)] if label in CLASSES else 0
        extra=(6*(max(counts)-count)//max(counts)) if support>=3 else 0
        ranked.append((cost+extra,tuple(-v%lab.code.p for v in net),states,cost,label,extra))
    ranked=tuple(sorted(ranked))
    require(detail["archive_sha256"]==archive.identity and
            detail["feature"]==observation_key(obs) and detail["counts"]==counts and
            detail["support"]==support and detail["abstained"]==(support<3) and
            detail["ranked"]==ranked,"independent ranking mismatch")

    def same(a,b):
        return lab.ev.classify(tuple((x-y)%lab.code.p for x,y in zip(a,b)))=="STABILIZER_EQUIVALENT_SUCCESS"

    best=tuple(r for r in ranked if r[0]==ranked[0][0])
    conflict=bool(best) and any(not same(best[0][1],r[1]) for r in best[1:])
    proposal="UNRESOLVED" if not best else "AMBIGUOUS" if conflict else "FOUND"
    changed=base.status=="FOUND" and proposal=="FOUND" and not same(base.correction,best[0][1])
    if base.status!="FOUND":
        status,reason=base.status,"BASE_REFUSAL"
    elif proposal!="FOUND":
        status,reason=proposal,"PROPOSAL_REFUSAL"
    elif policy=="guarded_history" and changed:
        status,reason="UNRESOLVED","COSET_CHANGE_REFUSED"
    else:
        status,reason="FOUND","ADMITTED"
    require(detail["proposal_status"]==proposal and detail["changed_coset"]==changed and
            detail["reason"]==reason and result.status==status and
            result.correction==(best[0][1] if status=="FOUND" else None) and
            detail["selected_history"]==(best[0][2] if status=="FOUND" else None) and
            (not detail["best_cosets"] if not best else
             len(detail["best_cosets"])>1 if conflict else len(detail["best_cosets"])==1),
            "independent persistence admission mismatch")


def archive_summary(archive):
    buckets={}
    for row in archive.rows:
        buckets.setdefault(observation_key(row.observation),Counter())[row.label]+=1
    return {"rows":len(archive.rows),"models":sorted({r.model for r in archive.rows}),
            "feature_buckets":len(buckets),
            "ambiguous_label_buckets":sum(len(v)>1 for v in buckets.values()),
            "unsupported_buckets":sum(sum(v.values())<3 for v in buckets.values()),
            "buckets":[{"feature":k,"counts":dict(v)} for k,v in sorted(buckets.items())]}


def evaluation_samples(lab,pairs):
    p,n,m,t=lab.code.p,lab.code.n,len(lab.code.rows),lab.horizon
    require(t==2 and n>=4 and bool(pairs),"sample model")
    others=tuple(pair for pair in combinations(range(n),2) if pair not in pairs)
    for i in range(48):
        label=CLASSES[i%8]
        h=hashlib.sha256(f"qada405-eval-v1:{lab.code.name}:{i}".encode("ascii")).digest()
        data=[[0]*(2*n) for _ in range(t)]
        readout=[[0]*m for _ in range(t)]
        a,b=pairs[h[0]%len(pairs)]
        r=h[1]%t
        state=1+h[2]%(p*p-1)

        def put(round_,site,s):
            data[round_][site],data[round_][n+site]=divmod(s,p)

        if label=="single":
            put(r,h[3]%n,state)
        elif label=="nonmatched_pair":
            a,b=others[h[4]%len(others)]
            put(r,a,state)
            put(r,b,state)
        elif label=="separate_rounds":
            put(r,a,state)
            put(1-r,b,state)
        elif label in ("adjacent_pair","pair_readout","pair_extra"):
            put(r,a,state)
            put(r,b,state)
            if label=="pair_extra":
                put(1-r,h[5]%n,1+h[6]%(p*p-1))
        if label in ("pair_readout","readout_only"):
            readout[h[7]%t][h[8]%m]=1+h[9]%(p-1)
        obs,net,_=lab.simulate(tuple(map(tuple,data)),tuple(map(tuple,readout)))
        yield label,obs,net,1


