# SPDX-License-Identifier: MPL-2.0
"""Independent phenomenological history generation and evaluator-only truth."""
from itertools import product
import hashlib
import sys
from .interface import Code, digits, require, answer, loaded_source
from .evaluator import Evaluator
from .spacetime import Observation
from .bp_models import models
from .models import fixed

LOADED_SHA=loaded_source(__file__,sys._getframe().f_code)


def inventory():
    old={c.name:c for c in models()}
    return ((Code("tiny-binary",2,2,((0,0,1,1),)),2),
            (Code("tiny-ternary",3,2,((0,0,1,1),)),2),
            (old["css4"],3),(old["steane7"],3),(fixed(),3),
            (old["toric22"],3),(old["toric33"],2))


class HistoryEvaluator:
    def __init__(self,code,horizon):
        require(type(code) is Code and type(horizon) is int and 1<=horizon<=3,
                "history model")
        self.code=code
        self.horizon=horizon
        self.ev=Evaluator(code)

    def simulate(self,data,readout):
        """Physical coordinates, not detector matrix; measured syndrome from cumulative error."""
        code=self.code
        p,n,m=code.p,code.n,len(code.rows)
        require(type(data) is tuple and len(data)==self.horizon
                and type(readout) is tuple and len(readout)==self.horizon,"history shape")
        net=[0]*(2*n)
        noisy=[]
        cost=0
        for e,r in zip(data,readout):
            e=digits(e,2*n,p)
            r=digits(r,m,p)
            for j,v in enumerate(e):
                net[j]=(net[j]+v)%p
            noisy.append(tuple((a+b)%p for a,b in zip(self.ev.measured(tuple(net)),r)))
            cost+=6*sum(bool(e[j] or e[n+j]) for j in range(n))+3*sum(bool(v) for v in r)
        return Observation(tuple(noisy),self.ev.measured(tuple(net))),tuple(net),cost

    def unpack_history(self,states):
        p,n,m,t=self.code.p,self.code.n,len(self.code.rows),self.horizon
        states=digits(states,t*(n+m),p*p)
        if any(s>=p for s in states[t*n:]):
            return None
        data=tuple(tuple(states[r*n+j]//p for j in range(n))+
                   tuple(states[r*n+j]%p for j in range(n)) for r in range(t))
        readout=tuple(states[t*n+r*m:t*n+(r+1)*m] for r in range(t))
        return self.simulate(data,readout)

    def classify(self,net,obs,result):
        return self.ev.evaluate(net,obs.terminal,result)


def exact_census(lab):
    """Enumerate every physical fault history in the tiny declared domain."""
    p,n,m,t=lab.code.p,lab.code.n,len(lab.code.rows),lab.horizon
    count=p**(2*n*t+m*t)
    require(count<=60000 and lab.ev.small_span is not None,"exact history capacity")
    table={}
    # Retain multiplicity of each (observation, net error), not every history.
    frames={}
    for raw in product(range(p),repeat=2*n*t+m*t):
        data=tuple(raw[2*n*r:2*n*(r+1)] for r in range(t))
        readout=tuple(raw[2*n*t+m*r:2*n*t+m*(r+1)] for r in range(t))
        obs,net,cost=lab.simulate(data,readout)
        v=tuple(-a%p for a in net)
        frames[(obs,net)]=frames.get((obs,net),0)+1
        old=table.get(obs)
        if old is None or cost<old[0]:
            table[obs]=(cost,v,False)
        elif cost==old[0]:
            diff=tuple((a-b)%p for a,b in zip(v,old[1]))
            table[obs]=(cost,min(v,old[1]),old[2] or diff not in lab.ev.small_span)
    require(sum(frames.values())==count,"history census cardinality")
    return table,frames


def exact_result(lab,obs,table):
    row=table.get(obs)
    if row is None:
        return answer(lab.code,"exact_history_small",obs.terminal,"NO_REPRESENTATIVE")
    return answer(lab.code,"exact_history_small",obs.terminal,
                  "AMBIGUOUS" if row[2] else "FOUND",None if row[2] else row[1])


def sample_cases(lab):
    """Frozen finite cohort with distinct named fault classes; not IID noise."""
    p,n,m,t=lab.code.p,lab.code.n,len(lab.code.rows),lab.horizon
    for i in range(48):
        seed=hashlib.sha256(f"qada403-frozen-v1:{lab.code.name}:{i}".encode("ascii")).digest()
        data=[[0]*(2*n) for _ in range(t)]
        readout=[[0]*m for _ in range(t)]
        count_data=(0,1,0,2)[i%4]
        count_readout=(0,0,1,2)[i%4]
        used=set()
        for j in range(count_data):
            pos=int.from_bytes(seed[2*j:2*j+2],"big")%(n*t)
            while pos in used:
                pos=(pos+1)%(n*t)
            used.add(pos)
            r,v=divmod(pos,n)
            x,z=divmod(1+seed[8+j]%(p*p-1),p)
            data[r][v],data[r][n+v]=x,z
        used=set()
        for j in range(count_readout):
            pos=int.from_bytes(seed[12+2*j:14+2*j],"big")%(m*t)
            while pos in used:
                pos=(pos+1)%(m*t)
            used.add(pos)
            r,c=divmod(pos,m)
            readout[r][c]=1+seed[20+j]%(p-1)
        obs,net,_=lab.simulate(tuple(map(tuple,data)),tuple(map(tuple,readout)))
        yield ("clean","data_only","readout_only","mixed")[i%4],obs,net


def check_search(lab,obs,result,search):
    """Recompute each offered history and compare selected cumulative cosets."""
    unique={}
    for source,states,reported in search["attempts"]:
        value=lab.unpack_history(states)
        if value is not None and value[0]==obs:
            _,net,cost=value
            expected=(cost,tuple(-a%lab.code.p for a in net))
            unique[states]=expected
        else:
            expected=None
        require(expected==reported,"independent history reconstruction mismatch: "+source)
    ranked=tuple(sorted((cost,correction,states) for states,(cost,correction) in unique.items()))
    require(ranked==search["ranked"],"history score/inventory mismatch")
    if not ranked:
        require(result.status=="UNRESOLVED" and search["best_cost"] is None
                and search["selected_history"] is None and not search["best_cosets"],
                "empty history admission")
        return
    cost,first,history=ranked[0]
    require(search["best_cost"]==cost,"history minimum")
    # Independent stabilizer membership, never decoder's pivot map.
    conflict=any(lab.ev.classify(tuple((a-b)%lab.code.p for a,b in zip(v,first)))
                 !="STABILIZER_EQUIVALENT_SUCCESS" for c,v,_ in ranked
                 if c==cost and v!=first)
    require(result.status==("AMBIGUOUS" if conflict else "FOUND") and
            result.correction==(None if conflict else first) and
            search["selected_history"]==(None if conflict else history) and
            (len(search["best_cosets"])>1 if conflict else len(search["best_cosets"])==1),
            "cumulative logical coset admission mismatch")
