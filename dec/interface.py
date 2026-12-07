# SPDX-License-Identifier: MPL-2.0
"""Immutable syndrome-only model and result contract; no evaluator truth."""
from dataclasses import dataclass, field
from pathlib import Path
import sys
import hashlib
import json

def loaded_source(path,code):
    raw=Path(path).read_bytes()
    if compile(raw,code.co_filename,"exec",dont_inherit=True,
               optimize=sys.flags.optimize)!=code:
        raise RuntimeError("loaded decoder source differs: "+str(path))
    return hashlib.sha256(raw).hexdigest()


LOADED_SHA=loaded_source(__file__,sys._getframe().f_code)

STATUSES=("FOUND","AMBIGUOUS","NO_REPRESENTATIVE","CODE_REFUSED","UNRESOLVED")


def require(condition,message):
    if not condition:
        raise ValueError(message)


def digits(values,width,p):
    require(type(values) in (tuple,list) and len(values)==width
            and all(type(v) is int and 0<=v<p for v in values),"invalid field vector")
    return tuple(values)


def canonical(value):
    return (json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=True,
                       allow_nan=False)+"\n").encode("ascii")


def pairing(a,b,n,p):
    return sum(a[i]*b[n+i]-a[n+i]*b[i] for i in range(n))%p


def rank(rows,width,p):
    # Forward row reduction, independent of evaluator's incremental span.
    work=[list(row) for row in rows]
    r=0
    for col in range(width):
        pivot=next((i for i in range(r,len(work)) if work[i][col]),None)
        if pivot is None:
            continue
        work[r],work[pivot]=work[pivot],work[r]
        inverse=pow(work[r][col],-1,p)
        work[r]=[v*inverse%p for v in work[r]]
        for i in range(r+1,len(work)):
            factor=work[i][col]
            work[i]=[(a-factor*b)%p for a,b in zip(work[i],work[r])]
        r+=1
        if r==len(work):
            break
    return r


@dataclass(frozen=True,slots=True)
class Code:
    name: str
    p: int
    n: int
    rows: tuple
    _rank: int = field(init=False,repr=False,compare=False)
    _identity: str = field(init=False,repr=False,compare=False)

    def __post_init__(self):
        require(type(self.name) is str and 1<=len(self.name)<=64
                and all(c.isascii() and (c.isalnum() or c in "-_") for c in self.name),
                "invalid model name")
        require(type(self.p) is int and self.p in (2,3)
                and type(self.n) is int and 1<=self.n<=128,"invalid code dimensions")
        require(type(self.rows) is tuple and 1<=len(self.rows)<=128
                and all(type(row) is tuple for row in self.rows),"immutable check rows required")
        for row in self.rows:
            digits(row,2*self.n,self.p)
        require(all(pairing(a,b,self.n,self.p)==0 for i,a in enumerate(self.rows)
                    for b in self.rows[i+1:]),"noncommuting stabilizer checks")
        r=rank(self.rows,2*self.n,self.p)
        require(r<=self.n,"negative logical dimension")
        object.__setattr__(self,"_rank",r)
        object.__setattr__(self,"_identity",hashlib.sha256(canonical(self.definition())).hexdigest())

    @property
    def rank(self):
        return self._rank

    @property
    def logical_sites(self):
        return self.n-self.rank

    def definition(self):
        return {"name":self.name,"field":self.p,"sites":self.n,"rows":self.rows}

    @property
    def identity(self):
        return self._identity


def syndrome(code,error):
    error=digits(error,2*code.n,code.p)
    return tuple(pairing(row,error,code.n,code.p) for row in code.rows)


@dataclass(frozen=True)
class Result:
    code_sha256: str
    policy: str
    syndrome: tuple
    status: str
    correction: tuple | None

    def record(self):
        return {"code_sha256":self.code_sha256,"policy":self.policy,
                "syndrome":self.syndrome,"status":self.status,
                "correction":self.correction}


def validate_result(code,target,result):
    target=digits(target,len(code.rows),code.p)
    require(type(result) is Result and result.code_sha256==code.identity
            and type(result.policy) is str and 1<=len(result.policy)<=64
            and type(result.syndrome) is tuple and result.syndrome==target
            and result.status in STATUSES,"result identity or status mismatch")
    digits(result.syndrome,len(code.rows),code.p)
    if result.status=="FOUND":
        require(type(result.correction) is tuple,"immutable correction required")
        correction=digits(result.correction,2*code.n,code.p)
        require(syndrome(code,correction)==tuple(-v%code.p for v in target),
                "correction syndrome mismatch")
    else:
        require(result.correction is None,"refused result carries correction")
    return result


def answer(code,policy,target,status,correction=None):
    return validate_result(code,target,Result(code.identity,policy,tuple(target),
                                              status,correction))
