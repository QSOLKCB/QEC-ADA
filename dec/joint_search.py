# SPDX-License-Identifier: MPL-2.0
"""Bounded reliability-ordered affine candidate search and coset ambiguity."""
from itertools import combinations, product
from dataclasses import dataclass
from types import MappingProxyType
import sys
from .interface import Code, answer, digits, require, syndrome, loaded_source
from .reference import PreparedDecoder, basis, reduce_vector
from .joint import prepare, pack, unpack, beliefs, messages, satisfied, native, reference

LOADED_SHA=loaded_source(__file__,sys._getframe().f_code)
FREE_LIMIT=4


def score(p,priors,vector):
    return sum(r[s] for r,s in zip(priors,pack(p,vector)))


def reliability(p,totals):
    # Marginal min-cost gap, not a calibrated probability.
    gaps=[]
    for component in (0,1):
        for row in totals:
            marginal=[min(row[p*x+z] for x,z in product(range(p),repeat=2)
                          if (x,z)[component]==symbol) for symbol in range(p)]
            a,b=sorted(marginal)[:2]
            gaps.append(b-a)
    return tuple(gaps)


def affine(rows,target,p,order):
    """Sparse exact GF(p) row reduction; pivot order is reliability order."""
    width=len(order)
    work=[({j:a for j,a in enumerate(row) if a},s) for row,s in zip(rows,target)]
    pivots=[]
    rank=0
    for j in order:
        pivot=next((i for i in range(rank,len(work)) if j in work[i][0]),None)
        if pivot is None:
            continue
        work[rank],work[pivot]=work[pivot],work[rank]
        row,rhs=work[rank]
        inv=pow(row[j],-1,p)
        row={k:a*inv%p for k,a in row.items()}
        rhs=rhs*inv%p
        work[rank]=(row,rhs)
        for i,(other,b) in enumerate(work):
            if i==rank or j not in other:
                continue
            f=other[j]
            updated=dict(other)
            for k,a in row.items():
                v=(updated.get(k,0)-f*a)%p
                if v:
                    updated[k]=v
                else:
                    updated.pop(k,None)
            work[i]=(updated,(b-f*rhs)%p)
        pivots.append(j)
        rank+=1
        if rank==len(work):
            break
    if any(not row and rhs for row,rhs in work):
        return None
    free=tuple(j for j in order if j not in pivots)
    # RREF rows contain only their own pivot and free variables.
    equations=tuple((j,tuple(sorted((k,a) for k,a in row.items() if k!=j)),rhs)
                    for j,(row,rhs) in zip(pivots,work))
    require(len(free)+len(pivots)==width,"affine inventory")
    return equations,free


def affine_candidates(plan,hard,p):
    if plan is None:
        return
    equations,free=plan
    lane=free[:FREE_LIMIT]
    for weight in range(3):
        for positions in combinations(lane,weight):
            for changes in product(range(1,p),repeat=weight):
                v=list(hard)
                for j,a in zip(positions,changes):
                    v[j]=(v[j]+a)%p
                for j,row,rhs in equations:
                    v[j]=(rhs-sum(a*v[k] for k,a in row))%p
                yield tuple(v)


@dataclass(frozen=True,slots=True,init=False)
class Decoder:
    code: Code
    radius: object
    pivots: object
    radius_vectors: object

    def __init__(self,code):
        require(type(code) is Code,"expected admitted code")
        object.__setattr__(self,"code",code)
        object.__setattr__(self,"radius",PreparedDecoder(code,"radius_one"))
        object.__setattr__(self,"pivots",MappingProxyType(basis(code)))
        p,n=code.p,code.n
        catalogue={(0,)*len(code.rows):[(0,)*(2*n)]}
        for i in range(n):
            for x,z in product(range(p),repeat=2):
                if not (x or z):
                    continue
                v=[0]*(2*n)
                v[i],v[n+i]=x,z
                # Measured syndrome is the negative correction syndrome.
                target=tuple((row[n+i]*x-row[i]*z)%p for row in code.rows)
                catalogue.setdefault(target,[]).append(tuple(v))
        object.__setattr__(self,"radius_vectors",MappingProxyType(
            {s:tuple(vectors) for s,vectors in catalogue.items()}))

    def select(self,target,req,trace,policy):
        require(policy in ("joint_bp","joint_osd"),"candidate policy")
        code=self.code
        target=digits(target,len(code.rows),code.p)
        require(req==prepare(code,target,req.priors,req.rounds),"request identity")
        p,n=code.p,code.n
        candidates={}
        attempts=[]
        wanted=tuple(-s%p for s in target)

        def offer(source,vector):
            vector=digits(vector,2*n,p)
            feasible=syndrome(code,vector)==wanted
            attempts.append((source,vector,feasible))
            if feasible:
                candidates.setdefault(vector,[]).append(source)

        for i in range(req.rounds+1):
            hard=tuple(map(int,trace["trace"][3*i].split()[2]))
            offer("bp:"+str(i),unpack(p,hard))
        plan=None
        if policy=="joint_osd":
            for i,v in enumerate(self.radius_vectors.get(target,())):
                require(syndrome(code,v)==wanted,"radius candidate failed exact check")
                offer("radius_one:"+str(i),v)
            total=beliefs(req,messages(req,trace["trace"][-1]))
            gaps=reliability(p,total)
            order=tuple(sorted(range(2*n),key=lambda j:(gaps[j],j)))
            rows=tuple(tuple(-a%p for a in row[n:])+row[:n] for row in code.rows)
            plan=affine(rows,wanted,p,order)
            hard=unpack(p,tuple(map(int,trace["trace"][-3].split()[2])))
            for i,v in enumerate(affine_candidates(plan,hard,p)):
                require(syndrome(code,v)==wanted,"affine candidate failed exact check")
                offer("osd:"+str(i),v)
        ranked=tuple(sorted((score(p,req.priors,v),v) for v in candidates))
        best=tuple(v for cost,v in ranked if cost==ranked[0][0])
        keys=tuple(sorted({reduce_vector(v,self.pivots,p) for v in best}))
        status=("UNRESOLVED" if not best else "AMBIGUOUS" if len(keys)>1 else "FOUND")
        result=answer(code,policy,target,status,best[0] if status=="FOUND" else None)
        return result,{"attempts":tuple(attempts),"ranked":ranked,"best_cosets":keys,
                       "best_cost":ranked[0][0] if ranked else None,
                       "affine_consistent":plan is not None if policy=="joint_osd" else None,
                       "free_coordinates":plan[1][:FREE_LIMIT] if plan is not None else ()}

    def decode(self,target,policy="joint_osd",priors=None,backend="native",rounds=6):
        require(backend in ("native","reference"),"backend")
        req=prepare(self.code,target,priors,rounds)
        trace=native(req) if backend=="native" else reference(req)
        result,search=self.select(target,req,trace,policy)
        return result,{"trace":trace,"search":search}
