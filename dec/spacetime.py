# SPDX-License-Identifier: MPL-2.0
"""Phase 1J: bounded phenomenological spacetime decoding, no planted truth."""
from dataclasses import dataclass
from types import MappingProxyType
import sys
from .interface import Code, answer, digits, require, syndrome, loaded_source
from . import joint
from .joint_search import affine, affine_candidates, reliability
from .reference import basis, reduce_vector

LOADED_SHA=loaded_source(__file__,sys._getframe().f_code)
DATA_COST=6
READOUT_COST=3
ROUNDS=6


@dataclass(frozen=True,slots=True)
class Observation:
    noisy: tuple
    terminal: tuple

    def __post_init__(self):
        require(type(self.noisy) is tuple and 1<=len(self.noisy)<=3
                and all(type(row) is tuple for row in self.noisy)
                and type(self.terminal) is tuple,"immutable bounded observation")


def admit(code,obs):
    require(type(code) is Code and type(obs) is Observation,"admitted code/observation required")
    p,n,m,t=code.p,code.n,len(code.rows),len(obs.noisy)
    for row in (*obs.noisy,obs.terminal):
        digits(row,m,p)
    require(t*(n+m)<=128 and (t+1)*m<=128,"spacetime graph capacity")
    return p,n,m,t


def detectors(code,obs):
    p,_,m,_=admit(code,obs)
    prev=(0,)*m
    out=[]
    for y in (*obs.noisy,obs.terminal):
        out.extend((a-b)%p for a,b in zip(y,prev))
        prev=y
    return tuple(out)


def prepare(code,obs):
    p,n,m,t=admit(code,obs)
    width=t*(n+m)
    rows=[]
    for r in range(t+1):
        for c,s in enumerate(code.rows):
            row=[0]*width
            if r<t:
                for i,(x,z) in enumerate(zip(s[:n],s[n:])):
                    row[r*n+i]=p*(-z%p)+x
                row[t*n+r*m+c]=1
            if r:
                row[t*n+(r-1)*m+c]=p-1
            rows.append(tuple(row))
    # Readout variables carry scalar z. Their unused x component has
    # a strictly positive penalty and never participates in constraints.
    data=(0,)+(DATA_COST,)*(p*p-1)
    readout=tuple((16 if x else 0)+(READOUT_COST if z else 0)
                  for x in range(p) for z in range(p))
    priors=(data,)*(t*n)+(readout,)*(t*m)
    return joint.Request(p,tuple(rows),detectors(code,obs),priors,ROUNDS)


def reconstruct(code,obs,states):
    """Direct cumulative history validation, separate from detector graph."""
    p,n,m,t=admit(code,obs)
    states=digits(states,t*(n+m),p*p)
    if any(s>=p for s in states[t*n:]):
        return None
    accumulated=(0,)*(2*n)
    cost=0
    for r in range(t):
        local=states[r*n:(r+1)*n]
        error=joint.unpack(p,local)
        accumulated=tuple((a+b)%p for a,b in zip(accumulated,error))
        readout=states[t*n+r*m:t*n+(r+1)*m]
        predicted=tuple((a+b)%p for a,b in zip(syndrome(code,accumulated),readout))
        if predicted!=obs.noisy[r]:
            return None
        cost+=DATA_COST*sum(bool(v) for v in local)+READOUT_COST*sum(bool(v) for v in readout)
    if syndrome(code,accumulated)!=obs.terminal:
        return None
    return cost,tuple(-a%p for a in accumulated)


def single_histories(code,obs,req):
    """All feasible zero/one-event histories using sparse detector columns."""
    p,n,m,t=admit(code,obs)
    width=len(req.priors)
    columns=[[] for _ in range(width)]
    for c,v,k in req.edges:
        columns[v].append((c,k))
    target=tuple((i,a) for i,a in enumerate(req.target) if a)
    if not target:
        yield (0,)*width
    for v,col in enumerate(columns):
        for s in range(1,p*p if v<t*n else p):
            induced=tuple((c,r) for c,k in col if (r:=joint.contribution(p,k,s)))
            if induced==target:
                vector=[0]*width
                vector[v]=s
                yield tuple(vector)


def affine_histories(code,obs,req,trace):
    p,n,m,t=admit(code,obs)
    width=len(req.priors)
    # Drop spectator x coordinates of every readout variable.
    active=tuple(range(t*n))+tuple(range(width,2*width))
    rows=tuple(tuple((r[j]//p if j<width else r[j-width]%p) for j in active)
               for r in req.rows)
    total=joint.beliefs(req,joint.messages(req,trace["trace"][-1]))
    gaps=reliability(p,total)
    order=tuple(sorted(range(len(active)),key=lambda i:(gaps[active[i]],i)))
    plan=affine(rows,req.target,p,order)
    hard=joint.unpack(p,tuple(map(int,trace["trace"][-3].split()[2])))
    for compact in affine_candidates(plan,tuple(hard[j] for j in active),p):
        full=[0]*(2*width)
        for j,v in zip(active,compact):
            full[j]=v
        yield joint.pack(p,full)


@dataclass(frozen=True,slots=True,init=False)
class Decoder:
    """Request-local bounded inference; no evaluator, persistent cache or truth."""
    code: Code
    pivots: object

    def __init__(self,code):
        require(type(code) is Code,"admitted code required")
        object.__setattr__(self,"code",code)
        object.__setattr__(self,"pivots",MappingProxyType(basis(code)))

    def select(self,obs,req,trace,policy="spacetime_osd"):
        require(policy in ("spacetime_bp","spacetime_osd"),"policy")
        code=self.code
        require(req==prepare(code,obs),"request identity")
        require(len(trace["trace"])==3*(req.rounds+1),"trace inventory")
        attempts=[]
        feasible={}

        def offer(source,states):
            states=digits(states,len(req.priors),code.p**2)
            decoded=reconstruct(code,obs,states)
            attempts.append((source,states,decoded))
            if decoded is not None:
                require(joint.satisfied(req,states),"direct/graph feasibility mismatch")
                feasible[states]=decoded

        for r in range(req.rounds+1):
            offer("bp:"+str(r),tuple(map(int,trace["trace"][3*r].split()[2])))
        if policy=="spacetime_osd":
            for i,states in enumerate(single_histories(code,obs,req)):
                offer("single:"+str(i),states)
                require(attempts[-1][2] is not None,"single event feasibility mismatch")
            for i,states in enumerate(affine_histories(code,obs,req,trace)):
                offer("affine:"+str(i),states)
                require(attempts[-1][2] is not None,"affine feasibility mismatch")
        ranked=tuple(sorted((cost,correction,states)
                            for states,(cost,correction) in feasible.items()))
        best=tuple(row for row in ranked if row[0]==ranked[0][0])
        cosets=tuple(sorted({reduce_vector(row[1],self.pivots,code.p) for row in best}))
        status="UNRESOLVED" if not best else "AMBIGUOUS" if len(cosets)>1 else "FOUND"
        result=answer(code,policy,obs.terminal,status,best[0][1] if status=="FOUND" else None)
        return result,{"attempts":tuple(attempts),"ranked":ranked,"best_cosets":cosets,
                       "best_cost":best[0][0] if best else None,
                       "selected_history":best[0][2] if status=="FOUND" else None}

    def decode(self,obs,policy="spacetime_osd",backend="native"):
        require(backend in ("native","reference"),"backend")
        req=prepare(self.code,obs)
        trace=joint.native(req) if backend=="native" else joint.reference(req)
        result,search=self.select(obs,req,trace,policy)
        return result,{"trace":trace,"search":search}
