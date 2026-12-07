# SPDX-License-Identifier: MPL-2.0
"""Bounded independent catalog oracle; exact search is not scalable BP."""
from itertools import product
from types import MappingProxyType
from dataclasses import dataclass
from .interface import Code, answer, digits, require, loaded_source
import sys

LOADED_SHA=loaded_source(__file__,sys._getframe().f_code)


def reference_syndrome(code,error):
    # Direct coordinate gather, distinct from common interface pairing.
    x,z=error[:code.n],error[code.n:]
    return tuple((sum(a*b for a,b in zip(row[:code.n],z))-
                  sum(a*b for a,b in zip(row[code.n:],x)))%code.p for row in code.rows)


def weight(error,n):
    return sum(a!=0 or b!=0 for a,b in zip(error[:n],error[n:]))


def radius_candidates(code):
    yield (0,)*(2*code.n)
    for i in range(code.n):
        for x,z in product(range(code.p),repeat=2):
            if x or z:
                v=[0]*(2*code.n)
                v[i],v[code.n+i]=x,z
                yield tuple(v)


def exact_candidates(code):
    require((code.p==2 and code.n<=7) or (code.p==3 and code.n<=5),
            "exact enumeration outside bounded domain")
    return product(range(code.p),repeat=2*code.n)


def basis(code):
    # Incremental first-nonzero pivot map, not interface.rank.
    pivots={}
    for row in code.rows:
        row=reduce_vector(row,pivots,code.p)
        if any(row):
            i=next(j for j,v in enumerate(row) if v)
            inv=pow(row[i],-1,code.p)
            pivots[i]=tuple(v*inv%code.p for v in row)
    return pivots


def reduce_vector(row,pivots,p):
    work=list(row)
    for i,b in sorted(pivots.items()):
        factor=work[i]
        if factor:
            work=[(a-factor*v)%p for a,v in zip(work,b)]
    return tuple(work)


def span(code,pivots):
    # Explicit enumeration on tiny codes only.
    require(code.p**len(pivots)<=243,"stabilizer span enumeration bound")
    rows=tuple(pivots.values())
    return frozenset(tuple(sum(c*r[i] for c,r in zip(coefficients,rows))%code.p
                           for i in range(2*code.n))
                     for coefficients in product(range(code.p),repeat=len(rows)))


def difference(a,b,p):
    return tuple((x-y)%p for x,y in zip(a,b))


@dataclass(frozen=True,init=False)
class PreparedDecoder:
    code: object
    policy: str
    _table: object
    _code_refused: bool

    def __init__(self,code,policy):
        require(type(code) is Code,"expected admitted code")
        require(policy in ("radius_one","exact_small","config_radius_one"),
                "unsupported decoder policy")
        if policy=="config_radius_one":
            require(code.p==3 and code.n<=5 and len(code.rows)<=4,
                    "configurable backend outside bounds")
        pivots=basis(code)
        table={}
        candidates=exact_candidates(code) if policy=="exact_small" else radius_candidates(code)
        for error in candidates:
            target=reference_syndrome(code,error)
            w=weight(error,code.n)
            old=table.get(target)
            # Radius-one uses the whole catalog (including identity collisions);
            # exact compares only minimum-weight candidates.
            if old is None or (policy=="exact_small" and w<old[0]):
                table[target]=(w,error,False)
            elif policy!="exact_small" or w==old[0]:
                conflict=old[2] or any(reduce_vector(difference(error,old[1],code.p),
                                                       pivots,code.p))
                table[target]=(old[0],old[1],conflict)
        refused=(policy=="config_radius_one" and
                 (len(pivots)!=len(code.rows) or len(code.rows)>code.n
                  or any(v[2] for v in table.values())))
        object.__setattr__(self,"code",code)
        object.__setattr__(self,"policy",policy)
        object.__setattr__(self,"_table",MappingProxyType(table))
        object.__setattr__(self,"_code_refused",refused)

    def decode(self,target):
        target=digits(target,len(self.code.rows),self.code.p)
        if self._code_refused:
            return answer(self.code,self.policy,target,"CODE_REFUSED")
        leader=self._table.get(target)
        if leader is None:
            return answer(self.code,self.policy,target,"NO_REPRESENTATIVE")
        if leader[2]:
            return answer(self.code,self.policy,target,"AMBIGUOUS")
        return answer(self.code,self.policy,target,"FOUND",
                      tuple(-v%self.code.p for v in leader[1]))
