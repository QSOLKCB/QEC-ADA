# SPDX-License-Identifier: MPL-2.0
"""Evaluator-only geometry cohort and independent exhaustive history controls."""
from itertools import product, combinations
import hashlib
import sys
from .interface import Code, answer, require, loaded_source
from .models import fixed, toric
from .bp_models import binary_toric
from .spacetime import Observation
from .spacetime_eval import HistoryEvaluator

LOADED_SHA=loaded_source(__file__,sys._getframe().f_code)
CLASSES=("clean","single","adjacent_pair","nonmatched_pair","pair_readout",
         "separate_rounds","readout_only","pair_extra")


def chain(p,n):
    rows=[]
    for i in range(n-1):
        z=[0]*n
        z[i],z[i+1]=1,p-1
        rows.append((0,)*n+tuple(z))
    return Code(f"chain{n}-"+("binary" if p==2 else "ternary"),p,n,tuple(rows))


def inventory():
    return ((Code("tiny-binary",2,2,((0,0,1,1),)),"control",2),
            (Code("tiny-ternary",3,2,((0,0,1,1),)),"control",2),
            (binary_toric(2),"development",2),(toric(2,2),"development",2),
            (chain(2,4),"heldout-chain",2),(chain(3,5),"heldout-chain",2),
            (fixed(),"heldout-mixed",2),(toric(3,3),"heldout-size",2))


def samples(lab,pairs):
    p,n,m,t=lab.code.p,lab.code.n,len(lab.code.rows),lab.horizon
    require(t==2 and n>=4 and bool(pairs),"sample model")
    others=tuple(pair for pair in combinations(range(n),2) if pair not in pairs)
    for i in range(48):
        label=CLASSES[i%8]
        h=hashlib.sha256(f"qada404-frozen-v1:{lab.code.name}:{i}".encode("ascii")).digest()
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


def independent_cost(lab,states,pairs):
    """Physical coordinates, explicit pair blocks, independent of decoder cost."""
    value=lab.unpack_history(states)
    if value is None:
        return None
    obs,net,base=value
    n,p,t=lab.code.n,lab.code.p,lab.horizon
    # Each block contributes 0,6,7,12. Unpaired sites cost 0 or 6.
    used={i for pair in pairs for i in pair}
    data_cost=0
    for r in range(t):
        row=states[r*n:(r+1)*n]
        data_cost+=sum(6 for i in range(n) if i not in used and row[i])
        for a,b in pairs:
            u,v=row[a],row[b]
            data_cost+=7 if u==v and u else 6*sum(bool(x) for x in (u,v))
    readout_cost=3*sum(bool(s) for s in states[t*n:])
    return obs,net,data_cost+readout_cost


def exact_census(lab,pairs):
    p,n,m,t=lab.code.p,lab.code.n,len(lab.code.rows),lab.horizon
    count=p**(2*n*t+m*t)
    require(count<=60000 and lab.ev.small_span is not None,"exact history bound")
    table={}
    frames={}
    for states in product(*(range(p*p) for _ in range(n*t)),
                          *(range(p) for _ in range(m*t))):
        obs,net,cost=independent_cost(lab,states,pairs)
        v=tuple(-a%p for a in net)
        frames[(obs,net)]=frames.get((obs,net),0)+1
        old=table.get(obs)
        if old is None or cost<old[0]:
            table[obs]=(cost,v,False)
        elif cost==old[0]:
            diff=tuple((a-b)%p for a,b in zip(v,old[1]))
            table[obs]=(cost,min(v,old[1]),old[2] or diff not in lab.ev.small_span)
    require(sum(frames.values())==count,"census multiplicity")
    return table,frames


def oracle_result(lab,obs,table):
    row=table.get(obs)
    if row is None:
        return answer(lab.code,"exact_geometry_small",obs.terminal,"NO_REPRESENTATIVE")
    return answer(lab.code,"exact_geometry_small",obs.terminal,
                  "AMBIGUOUS" if row[2] else "FOUND",None if row[2] else row[1])


class EventOracle:
    """Independent event catalogue based on actual physical simulation."""
    def __init__(self,lab):
        self.lab=lab
        p,n,m,t=lab.code.p,lab.code.n,len(lab.code.rows),lab.horizon
        zero=(0,)*(t*(n+m))
        table={}
        supports=[()]+[(i,) for i in range(n)]+list(combinations(range(n),2))
        for support in supports:
            for state in (range(1,p*p) if support else (0,)):
                for r in (range(t) if support else (0,)):
                    data=list(zero)
                    for i in support:
                        data[r*n+i]=state
                    ideal,_,_=lab.unpack_history(tuple(data))
                    table.setdefault(ideal.terminal,[]).append((tuple(data),ideal.noisy))
        self.table=table

    def histories(self,obs):
        p,n,m,t=self.lab.code.p,self.lab.code.n,len(self.lab.code.rows),self.lab.horizon
        result=set()
        for states,ideal in self.table.get(obs.terminal,()):
            offsets=tuple((a-b)%p for y,x in zip(obs.noisy,ideal) for a,b in zip(y,x))
            v=states[:t*n]+offsets
            require(self.lab.unpack_history(v)[0]==obs,"event oracle reconstruction")
            result.add(v)
        return result


def check_selection(lab,obs,pool,pairs,result,detail):
    ranked=[]
    for states in pool:
        value=independent_cost(lab,states,pairs)
        require(value is not None and value[0]==obs,"candidate reconstruction")
        _,net,cost=value
        ranked.append((cost,tuple(-v%lab.code.p for v in net),states))
    ranked=tuple(sorted(ranked))
    require(ranked==detail["ranked"],"geometry rank or score mismatch")
    if not ranked:
        require(result.status=="UNRESOLVED" and result.correction is None and
                detail["best_cost"] is None and detail["selected_history"] is None
                and not detail["best_cosets"],"empty selection")
        return
    cost,v,history=ranked[0]
    conflict=any(lab.ev.classify(tuple((a-b)%lab.code.p for a,b in zip(v,w)))
                 !="STABILIZER_EQUIVALENT_SUCCESS" for c,w,_ in ranked if c==cost and w!=v)
    require(detail["best_cost"]==cost and
            result.status==("AMBIGUOUS" if conflict else "FOUND") and
            result.correction==(None if conflict else v) and
            detail["selected_history"]==(None if conflict else history) and
            (len(detail["best_cosets"])>1 if conflict else len(detail["best_cosets"])==1),
            "independent geometry coset gate")


def finite_controls():
    """Hunter-inspired exact finite witnesses; not execution of donor Hunter."""
    checks=0
    for p in (2,3):
        q=p*p
        for a,b in product(range(q),repeat=2):
            cost=lambda x,y: 7 if x==y and x else 6*sum(bool(v) for v in (x,y))
            require(cost(a,b)==cost(b,a),"endpoint swap")
            checks+=1
    code=Code("key-witness",2,2,((0,0,1,1),))
    lab=HistoryEvaluator(code,2)
    # Same net error, different temporal allocation -> different pair cost.
    together=(2,2,0,0,0,0)
    separate=(2,0,0,2,0,0)
    a=independent_cost(lab,together,((0,1),))
    b=independent_cost(lab,separate,((0,1),))
    require(a[1]==b[1] and (a[2],b[2])==(7,12),"net-only key counterexample")
    # Same observations, inequivalent logical errors: Z on one site.
    zero=(0,)*6
    logical=(1,0,0,0,0,0)
    a=lab.unpack_history(zero)
    b=lab.unpack_history(logical)
    require(a[0]==b[0] and lab.ev.classify(b[1])=="NONTRIVIAL_LOGICAL",
            "observation-only logical key counterexample")
    # Fixed state with different pairing gives different prior cost.
    code=chain(2,4)
    lab=HistoryEvaluator(code,2)
    states=(2,2,0,0,0,0,0,0)+(0,)*6
    a=independent_cost(lab,states,((0,1),(2,3)))
    b=independent_cost(lab,states,((0,3),(1,2)))
    require((a[2],b[2])==(7,12),"geometry identity witness")
    return {"endpoint_swap_cases":checks,"net_only_key":"REFUTED",
            "observation_only_logical_key":"REFUTED","geometry_free_cost_key":"REFUTED",
            "authority":"NONE","proof":"NOT_EVALUATED"}
