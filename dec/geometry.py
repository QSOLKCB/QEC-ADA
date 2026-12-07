# SPDX-License-Identifier: MPL-2.0
"""Geometry-aware history proposals and pair-cost ablation; no truth input."""
from dataclasses import dataclass
from itertools import combinations
from types import MappingProxyType
import sys
from .interface import Code, answer, digits, require, syndrome, loaded_source
from . import joint, spacetime as st
from .reference import basis, reduce_vector

LOADED_SHA=loaded_source(__file__,sys._getframe().f_code)
POLICIES=("pool_independent","pool_geometry","pool_scrambled")


@dataclass(frozen=True,slots=True)
class Geometry:
    code_sha256: str
    sites: int
    pairs: tuple

    def __post_init__(self):
        require(type(self.code_sha256) is str and len(self.code_sha256)==64
                and all(c in "0123456789abcdef" for c in self.code_sha256),"code identity")
        require(type(self.sites) is int and 2<=self.sites<=18,"geometry capacity")
        require(type(self.pairs) is tuple and all(type(pair) is tuple and len(pair)==2
                and all(type(v) is int and 0<=v<self.sites for v in pair)
                and pair[0]<pair[1] for pair in self.pairs),"geometry pair")
        require(self.pairs==tuple(sorted(self.pairs)) and
                len({v for pair in self.pairs for v in pair})==2*len(self.pairs),
                "disjoint canonical pairs")

    def scrambled(self):
        if len(self.pairs)<2:
            return self.pairs
        left,right=zip(*self.pairs)
        return tuple(sorted(tuple(sorted((a,b))) for a,b in zip(left,right[1:]+right[:1])))


def consecutive(code):
    return Geometry(code.identity,code.n,tuple((i,i+1) for i in range(0,code.n-1,2)))


def cost(code,obs,states,pairs):
    decoded=st.reconstruct(code,obs,states)
    require(decoded is not None,"infeasible history")
    value,correction=decoded
    for r in range(len(obs.noisy)):
        local=states[r*code.n:(r+1)*code.n]
        value-=5*sum(local[a]!=0 and local[a]==local[b] for a,b in pairs)
    return value,correction


@dataclass(frozen=True,slots=True,init=False)
class Decoder:
    code: Code
    geometry: Geometry
    temporal: object
    pivots: object
    events: object

    def __init__(self,code,geometry):
        require(type(code) is Code and type(geometry) is Geometry and
                geometry.code_sha256==code.identity and geometry.sites==code.n,"geometry binding")
        object.__setattr__(self,"code",code)
        object.__setattr__(self,"geometry",geometry)
        object.__setattr__(self,"temporal",st.Decoder(code))
        object.__setattr__(self,"pivots",MappingProxyType(basis(code)))
        # Geometry-blind event inventory: all sites and all unordered site pairs.
        p,n,m=code.p,code.n,len(code.rows)
        columns=tuple(tuple(tuple((row[i]*z-row[n+i]*x)%p for row in code.rows)
                            for x,z in (divmod(s,p) for s in range(p*p))) for i in range(n))
        table={(0,)*m:[((),0)]}
        for support in (*((i,) for i in range(n)),*combinations(range(n),2)):
            for s in range(1,p*p):
                key=tuple(sum(columns[i][s][c] for i in support)%p for c in range(m))
                table.setdefault(key,[]).append((support,s))
        object.__setattr__(self,"events",MappingProxyType({k:tuple(v) for k,v in table.items()}))

    def event_histories(self,obs):
        p,n,m,t=st.admit(self.code,obs)
        for support,s in self.events.get(obs.terminal,()):
            for r in (range(t) if support else (0,)):
                data=[0]*(n*t)
                for i in support:
                    data[r*n+i]=s
                # One impulse, constant cumulative syndrome thereafter.
                readout=tuple((y-(obs.terminal[c] if step>=r else 0))%p
                              for step,row in enumerate(obs.noisy) for c,y in enumerate(row))
                yield tuple(data)+readout

    def pool(self,obs,req,trace):
        result,search=self.temporal.select(obs,req,trace,"spacetime_osd")
        candidates={states for _,_,states in search["ranked"]}
        events=tuple(self.event_histories(obs))
        for states in events:
            require(st.reconstruct(self.code,obs,states) is not None and
                    joint.satisfied(req,states),"event feasibility")
        candidates.update(events)
        return result,search,tuple(sorted(candidates)),events

    def select(self,obs,pool,policy):
        require(policy in POLICIES,"geometry policy")
        pairs=(() if policy=="pool_independent" else self.geometry.pairs
               if policy=="pool_geometry" else self.geometry.scrambled())
        p,n,m,t=st.admit(self.code,obs)
        width=t*(n+m)
        # Fixed bounded search: event lane + seven BP proposals +
        # zero/single-event temporal lane + at most 33 affine proposals.
        limit=1+t*(n+n*(n-1)//2)*(p*p-1)+7+1+t*(n*(p*p-1)+m*(p-1))+33
        require(type(pool) is tuple and len(pool)<=limit and
                all(type(v) is tuple and len(v)==width for v in pool),
                "candidate pool capacity or shape")
        for v in pool:
            digits(v,width,p*p)
        require(pool==tuple(sorted(set(pool))),"canonical candidate pool")
        ranked=[]
        for states in pool:
            value,correction=cost(self.code,obs,states,pairs)
            ranked.append((value,correction,states))
        ranked=tuple(sorted(ranked))
        best=tuple(row for row in ranked if row[0]==ranked[0][0])
        cosets=tuple(sorted({reduce_vector(v,self.pivots,self.code.p) for _,v,_ in best}))
        status="UNRESOLVED" if not best else "AMBIGUOUS" if len(cosets)>1 else "FOUND"
        result=answer(self.code,policy,obs.terminal,status,best[0][1] if status=="FOUND" else None)
        return result,{"ranked":ranked,"best_cosets":cosets,
                       "best_cost":best[0][0] if best else None,
                       "selected_history":best[0][2] if status=="FOUND" else None}

    def decode(self,obs,policy="pool_geometry",backend="native"):
        require(backend in ("native","reference"),"backend")
        req=st.prepare(self.code,obs)
        trace=joint.native(req) if backend=="native" else joint.reference(req)
        base,search,pool,events=self.pool(obs,req,trace)
        result,detail=self.select(obs,pool,policy)
        return result,{"trace":trace,"baseline":base.record(),"baseline_search":search,
                       "events":events,"selection":detail}
