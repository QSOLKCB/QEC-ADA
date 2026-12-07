# SPDX-License-Identifier: MPL-2.0
"""Qualification-only materialization; never shared between candidate and oracle."""
from collections import Counter
from dataclasses import dataclass
from types import MappingProxyType
import sys
from .interface import answer, digits, require, loaded_source
from .reference import reduce_vector
from . import geometry as geo, spacetime as st
from . import persistence as ps, persistence_eval as pe
from .spacetime_eval import HistoryEvaluator

LOADED_SHA=loaded_source(__file__,sys._getframe().f_code)
POLICIES=geo.POLICIES+ps.POLICIES
ZERO_COUNTS=(0,)*8


@dataclass(frozen=True,slots=True,init=False)
class HistoryIndex:
    """One immutable archive, two independent feature/count implementations."""
    archive: ps.Archive
    identity: str
    candidate_global: tuple
    candidate_buckets: object
    oracle_global: tuple
    oracle_buckets: object

    def __init__(self,archive):
        require(type(archive) is ps.Archive,"admitted immutable archive")
        # Candidate side: positional integer histograms.
        totals=[0]*8
        buckets={}
        for row in archive.rows:
            i=ps.CLASSES.index(row.label)
            totals[i]+=1
            bucket=buckets.setdefault(ps.feature(row.observation),[0]*8)
            bucket[i]+=1
        object.__setattr__(self,"archive",archive)
        object.__setattr__(self,"identity",archive.identity)
        object.__setattr__(self,"candidate_global",tuple(totals))
        object.__setattr__(self,"candidate_buckets",
                           MappingProxyType({k:tuple(v) for k,v in buckets.items()}))
        # Evaluator side: label-keyed counters and independent feature extraction.
        all_labels=Counter(r.label for r in archive.rows)
        groups={}
        for r in archive.rows:
            groups.setdefault(pe.observation_key(r.observation),Counter())[r.label]+=1
        object.__setattr__(self,"oracle_global",tuple(all_labels[k] for k in pe.CLASSES))
        object.__setattr__(self,"oracle_buckets",MappingProxyType({
            k:tuple(v[label] for label in pe.CLASSES) for k,v in groups.items()}))

    def candidate(self,obs):
        key=ps.feature(obs)
        counts=self.candidate_buckets.get(key,ZERO_COUNTS)
        return key,{"global_frequency":self.candidate_global,
                    "conditional_history":counts,"guarded_history":counts,
                    "shuffled_history":counts[-1:]+counts[:-1]}

    def oracle(self,obs):
        key=pe.observation_key(obs)
        counts=self.oracle_buckets.get(key,ZERO_COUNTS)
        return key,{"global_frequency":self.oracle_global,
                    "conditional_history":counts,"guarded_history":counts,
                    "shuffled_history":tuple(counts[(i-1)%8] for i in range(8))}


def validate_pool(decoder,obs,pool):
    require(type(decoder) is geo.Decoder,"admitted geometry decoder")
    p,n,m,t=st.admit(decoder.code,obs)
    width=t*(n+m)
    limit=1+t*(n+n*(n-1)//2)*(p*p-1)+7+1+t*(n*(p*p-1)+m*(p-1))+33
    require(type(pool) is tuple and len(pool)<=limit and
            all(type(v) is tuple and len(v)==width for v in pool),
            "candidate pool capacity or shape")
    for v in pool:
        digits(v,width,p*p)
    require(pool==tuple(sorted(set(pool))),"canonical candidate pool")
    return p,n,m,t


def candidate_rankings(decoder,obs,pool,index):
    p,n,m,t=validate_pool(decoder,obs,pool)
    require(type(index) is HistoryIndex,"admitted archive index")
    code=decoder.code
    maps=((),decoder.geometry.pairs,decoder.geometry.scrambled())
    key,counts=index.candidate(obs)
    # This cache is local to the admitted code and this one observation.
    # Full exact correction tuples are keys, never digests or syndrome aliases.
    coset_cache={}
    def coset(v):
        if v not in coset_cache:
            coset_cache[v]=reduce_vector(v,decoder.pivots,p)
        return coset_cache[v]

    lanes={policy:[] for policy in geo.POLICIES}
    labels={}
    for states in pool:
        decoded=st.reconstruct(code,obs,states)
        require(decoded is not None,"infeasible history")
        original,correction=decoded
        for policy,pairs in zip(geo.POLICIES,maps):
            discount=5*sum(states[r*n+a]!=0 and states[r*n+a]==states[r*n+b]
                           for r in range(t) for a,b in pairs)
            lanes[policy].append((original-discount,correction,states))
        labels[states]=ps.archetype(code,obs,states,decoder.geometry.pairs)

    selected={}
    for policy,rows in lanes.items():
        ranked=tuple(sorted(rows))
        best=tuple(row for row in ranked if row[0]==ranked[0][0])
        cosets=tuple(sorted({coset(v) for _,v,_ in best}))
        status="UNRESOLVED" if not best else "AMBIGUOUS" if len(cosets)>1 else "FOUND"
        result=answer(code,policy,obs.terminal,status,best[0][1] if status=="FOUND" else None)
        selected[policy]=(result,{"ranked":ranked,"best_cosets":cosets,
                                  "best_cost":best[0][0] if best else None,
                                  "selected_history":best[0][2] if status=="FOUND" else None})
    base,detail=selected["pool_geometry"]
    for policy in ps.POLICIES:
        values=counts[policy]
        support=sum(values)
        ranked=[]
        # Only nine possible labels; reuse exact integer penalties.
        penalties={label:ps.penalty(values,label) for label in (*ps.CLASSES,"other")}
        for original,correction,states in detail["ranked"]:
            label=labels[states]
            extra=penalties[label]
            ranked.append((original+extra,correction,states,original,label,extra))
        ranked=tuple(sorted(ranked))
        best=tuple(row for row in ranked if row[0]==ranked[0][0])
        cosets=tuple(sorted({coset(row[1]) for row in best}))
        proposal="UNRESOLVED" if not best else "AMBIGUOUS" if len(cosets)>1 else "FOUND"
        changed=(base.status=="FOUND" and proposal=="FOUND" and coset(base.correction)!=cosets[0])
        if base.status!="FOUND":
            status,reason=base.status,"BASE_REFUSAL"
        elif proposal!="FOUND":
            status,reason=proposal,"PROPOSAL_REFUSAL"
        elif policy=="guarded_history" and changed:
            status,reason="UNRESOLVED","COSET_CHANGE_REFUSED"
        else:
            status,reason="FOUND","ADMITTED"
        result=answer(code,policy,obs.terminal,status,best[0][1] if status=="FOUND" else None)
        selected[policy]=(result,{"archive_sha256":index.identity,"feature":key,
            "counts":values,"support":support,"abstained":support<ps.MIN_SUPPORT,
            "ranked":ranked,"proposal_status":proposal,"best_cosets":cosets,
            "changed_coset":changed,"reason":reason,
            "selected_history":best[0][2] if status=="FOUND" else None})
    return selected


def audit(lab,decoder,obs,pool,index,selected):
    """Independent physical reconstruction, explicit block costs and span checks."""
    require(type(lab) is HistoryEvaluator and lab.code==decoder.code and
            lab.horizon==len(obs.noisy),"evaluator identity")
    p,n,m,t=validate_pool(decoder,obs,pool)
    require(type(index) is HistoryIndex and set(selected)==set(POLICIES),"policy inventory")
    pairs=decoder.geometry.pairs
    maps=((),pairs,decoder.geometry.scrambled())
    groups=[(mapping,tuple(i for i in range(n) if all(i not in edge for edge in mapping)))
            for mapping in maps]
    key,counts=index.oracle(obs)
    rows={policy:[] for policy in POLICIES}
    for states in pool:
        physical=lab.unpack_history(states)
        require(physical is not None and physical[0]==obs,"history reconstruction")
        _,net,_=physical
        correction=tuple(-v%p for v in net)
        readout=3*sum(s!=0 for s in states[t*n:])
        layers=tuple(states[r*n:(r+1)*n] for r in range(t))
        label=pe.independent_label(lab,states,pairs)
        costs=[]
        for mapping,unpaired in groups:
            value=readout
            for layer in layers:
                value+=sum(6 for i in unpaired if layer[i])
                for a,b in mapping:
                    u,v=layer[a],layer[b]
                    value+=7 if u==v and u else 6*sum(x!=0 for x in (u,v))
            costs.append(value)
        for policy,cost in zip(geo.POLICIES,costs):
            rows[policy].append((cost,correction,states))
        for policy in ps.POLICIES:
            values=counts[policy]
            support=sum(values)
            occurrences=values[pe.CLASSES.index(label)] if label in pe.CLASSES else 0
            extra=6*(max(values)-occurrences)//max(values) if support>=3 else 0
            rows[policy].append((costs[1]+extra,correction,states,costs[1],label,extra))

    # This cache is independent of the candidate pivot map. Membership is
    # computed by the original evaluator (explicit small span or GF rank).
    # Exact full difference tuple and fixed admitted code are sufficient.
    membership={}
    def same(a,b):
        delta=tuple((x-y)%p for x,y in zip(a,b))
        if delta not in membership:
            membership[delta]=lab.ev.classify(delta)=="STABILIZER_EQUIVALENT_SUCCESS"
        return membership[delta]

    def check_cosets(best,claimed):
        # Match the original independent ambiguity gate without quadratic
        # partition construction. The full differential compares exact cosets.
        conflict=bool(best) and any(not same(best[0][1],row[1])
                                    for row in best[1:] if row[1]!=best[0][1])
        require(type(claimed) is tuple and
                (len(claimed)>1 if conflict else len(claimed)==int(bool(best))),
                "independent coset gate")
        return conflict

    for policy in POLICIES:
        result,detail=selected[policy]
        ranked=tuple(sorted(rows[policy]))
        require(detail["ranked"]==ranked,"independent ranking mismatch")
        best=tuple(row for row in ranked if row[0]==ranked[0][0])
        conflict=check_cosets(best,detail["best_cosets"])
        proposal="UNRESOLVED" if not best else "AMBIGUOUS" if conflict else "FOUND"
        if policy in geo.POLICIES:
            status=proposal
            require(detail["best_cost"]==(best[0][0] if best else None),"geometry minimum")
        else:
            base=selected["pool_geometry"][0]
            values=counts[policy]
            support=sum(values)
            changed=(base.status=="FOUND" and proposal=="FOUND" and
                     not same(base.correction,best[0][1]))
            if base.status!="FOUND":
                status,reason=base.status,"BASE_REFUSAL"
            elif proposal!="FOUND":
                status,reason=proposal,"PROPOSAL_REFUSAL"
            elif policy=="guarded_history" and changed:
                status,reason="UNRESOLVED","COSET_CHANGE_REFUSED"
            else:
                status,reason="FOUND","ADMITTED"
            require(detail["archive_sha256"]==index.identity and detail["feature"]==key and
                    detail["counts"]==values and detail["support"]==support and
                    detail["abstained"]==(support<3) and detail["proposal_status"]==proposal and
                    detail["changed_coset"]==changed and detail["reason"]==reason,
                    "independent persistence admission")
        expected=answer(lab.code,policy,obs.terminal,status,best[0][1] if status=="FOUND" else None)
        require(result==expected and
                detail["selected_history"]==(best[0][2] if status=="FOUND" else None),
                "independent selection disposition")


def select_all(lab,decoder,obs,pool,index):
    selected=candidate_rankings(decoder,obs,pool,index)
    audit(lab,decoder,obs,pool,index,selected)
    return selected
