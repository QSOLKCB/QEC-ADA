# SPDX-License-Identifier: MPL-2.0
"""QADA-401 split-CSS syndrome-only BP; fixed integer flooding semantics."""
from dataclasses import dataclass, field
from pathlib import Path
import subprocess
import sys
from .interface import Code, answer, digits, require, loaded_source

LOADED_SHA=loaded_source(__file__,sys._getframe().f_code)
ROOT=Path(__file__).resolve().parents[1]
BINARY=ROOT/"build/bin/qec_bp_cli"
CAP=63
INF=1_000_000


@dataclass(frozen=True,slots=True)
class Request:
    p: int
    rows: tuple
    target: tuple
    priors: tuple
    rounds: int=12
    _edges: tuple=field(init=False,repr=False,compare=False)

    def __post_init__(self):
        require(type(self.p) is int and self.p in (2,3),"field")
        require(type(self.priors) is tuple and 1<=len(self.priors)<=256,"variables")
        require(type(self.rows) is tuple and 1<=len(self.rows)<=128,"checks")
        require(type(self.rounds) is int and 1<=self.rounds<=32,"rounds")
        for row in self.rows:
            require(type(row) is tuple,"immutable rows")
            digits(row,len(self.priors),self.p)
        edges=tuple((c,v,a) for c,row in enumerate(self.rows)
                    for v,a in enumerate(row) if a)
        require(len(edges)<=2048,"edge capacity")
        object.__setattr__(self,"_edges",edges)
        require(type(self.target) is tuple,"immutable target")
        digits(self.target,len(self.rows),self.p)
        for prior in self.priors:
            require(type(prior) is tuple and len(prior)==self.p
                    and all(type(x) is int and 0<=x<=31 for x in prior)
                    and min(prior)==0,"normalized prior")

    @property
    def edges(self):
        return self._edges


def prepare(code,target,rounds=12,priors=None):
    require(type(code) is Code,"expected admitted code")
    target=digits(target,len(code.rows),code.p)
    p,n=code.p,code.n
    if any(any(row[:n]) and any(row[n:]) for row in code.rows):
        return None
    if priors is None:
        priors=((0,)+(6,)*(p-1),)*(2*n)
    require(type(priors) is tuple and len(priors)==2*n,"prior width")
    return Request(p,tuple(tuple(-a%p for a in row[n:])+row[:n] for row in code.rows),
                   tuple(-v%p for v in target),priors,rounds)


def norm(cost):
    low=min(cost)
    require(low!=INF,"empty message domain")
    return tuple(min(CAP,v-low) for v in cost)


def word(values):
    return "".join(map(str,values))


def message_line(values):
    return "M"+"".join(f"{v:02d}" for row in values for v in row)


def satisfied(request,hard):
    sums=[0]*len(request.rows)
    for c,v,a in request.edges:
        sums[c]+=a*hard[v]
    return tuple(s%request.p for s in sums)==request.target


def encode(request):
    return ("\n".join([*(word(r) for r in request.rows),word(request.target),
                        *(message_line((r,))[1:] for r in request.priors)])+"\n")


def reference(request):
    """Direct excluded-edge residue DP, independently ordered from native prefix/suffix."""
    p=request.p
    edges=request.edges
    checks=[[] for _ in request.rows]
    variables=[[] for _ in request.priors]
    for i,(c,v,a) in enumerate(edges):
        checks[c].append(i)
        variables[v].append(i)
    incoming=[request.priors[v] for _,v,_ in edges]
    outgoing=[(0,)*p for _ in edges]
    trace=[]
    work=0
    for step in range(request.rounds+1):
        if step:
            new=[]
            for i,(c,v,a) in enumerate(edges):
                state=(0,)+(INF,)*(p-1)
                for j in checks[c]:
                    if j==i:
                        continue
                    k=edges[j][2]
                    # Direct inverse-residue gather for each output residue.
                    state=tuple(min((state[(r-k*x)%p]+incoming[j][x]
                                     for x in range(p)
                                     if state[(r-k*x)%p]!=INF),default=INF)
                                for r in range(p))
                    work+=p*p
                new.append(norm(tuple(state[(request.target[c]-a*x)%p]
                                      for x in range(p))))
            outgoing=new
        total=[tuple(prior[x]+sum(outgoing[j][x] for j in variables[v])
                     for x in range(p)) for v,prior in enumerate(request.priors)]
        hard=tuple(min(range(p),key=t.__getitem__) for t in total)
        if step:
            incoming=[norm(tuple(total[v][x]-outgoing[i][x] for x in range(p)))
                      for i,(_,v,_) in enumerate(edges)]
        trace.extend((f"R {step} {word(hard)}",message_line(incoming),message_line(outgoing)))
        if satisfied(request,hard):
            return {"status":"FOUND","rounds":step,"hard":hard,"trace":tuple(trace),
                    "work":work}
    return {"status":"UNRESOLVED","rounds":request.rounds,"hard":hard,
            "trace":tuple(trace),"work":work}


def native(request,policy="native"):
    require(policy in ("native","reuse"),"invalid native policy")
    require(type(request) is Request,"expected bounded request")
    args=[str(BINARY.resolve(strict=True)),str(request.p),str(len(request.priors)),
          str(len(request.rows)),str(request.rounds),policy]
    p=subprocess.run(args,input=encode(request),text=True,encoding="ascii",
                     capture_output=True,check=True,timeout=30,shell=False,cwd=ROOT)
    require(not p.stderr and len(p.stdout)<=2_000_000,"native diagnostics or output bound")
    lines=p.stdout.splitlines()
    require(bool(lines),"empty native output")
    parts=lines[-1].split()
    require(len(parts)==6 and parts[0]=="END" and parts[1] in ("FOUND","UNRESOLVED")
            and all(x.isascii() and x.isdigit() and len(x)<=12 for x in parts[2:]),
            "invalid native result")
    rounds,hits,misses,work=map(int,parts[2:])
    require(rounds<=request.rounds and len(lines)==3*(rounds+1)+1,"native trace length")
    e=len(request.edges)
    for i in range(rounds+1):
        fields=lines[3*i].split()
        require(len(fields)==3 and fields[:2]==["R",str(i)]
                and len(fields[2])==len(request.priors)
                and all(c in "012" and int(c)<request.p for c in fields[2]),
                "invalid hard trace")
        require(lines[3*i]==f"R {i} {fields[2]}","noncanonical hard trace")
        if i<rounds:
            require(not satisfied(request,tuple(map(int,fields[2]))),
                    "native passed an earlier exact stop")
        for line in lines[3*i+1:3*i+3]:
            require(line.startswith("M") and len(line)==1+2*request.p*e
                    and all(c in "0123456789" for c in line[1:])
                    and all(int(line[j:j+2])<=CAP for j in range(1,len(line),2)),
                    "invalid message trace")
            require(all(min(int(line[k:k+2]) for k in range(j,j+2*request.p,2))==0
                        for j in range(1,len(line),2*request.p)),
                    "unnormalized native message")
    hard=tuple(map(int,lines[3*rounds].split()[2]))
    require((parts[1]=="FOUND")==satisfied(request,hard),"native syndrome disposition")
    require(parts[1]=="FOUND" or rounds==request.rounds,"premature refusal")
    nonempty=sum(any(row) for row in request.rows)
    require(hits+misses==rounds*nonempty and (policy=="reuse" or hits==0)
            and work<=3*e*request.p**2*rounds,"work accounting")
    return {"status":parts[1],"rounds":rounds,"hard":hard,"trace":tuple(lines[:-1]),
            "hits":hits,"misses":misses,"work":work}


def decode(code,target,policy="native",rounds=12,priors=None):
    require(policy in ("reference","native","reuse"),"unknown policy")
    req=prepare(code,target,rounds,priors)
    if req is None:
        return answer(code,policy,target,"CODE_REFUSED"),None
    transcript=reference(req) if policy=="reference" else native(req,policy)
    result=answer(code,policy,target,transcript["status"],
                  transcript["hard"] if transcript["status"]=="FOUND" else None)
    return result,transcript
