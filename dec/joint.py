# SPDX-License-Identifier: MPL-2.0
"""Syndrome-only joint Pauli min-sum. Costs are on additive corrections."""
from dataclasses import dataclass, field
from pathlib import Path
import subprocess
import sys
from .interface import Code, digits, require, loaded_source

LOADED_SHA=loaded_source(__file__,sys._getframe().f_code)
ROOT=Path(__file__).resolve().parents[1]
BINARY=ROOT/"build/bin/qec_joint_cli"
CAP=63
INF=1_000_000


def pack(p,vector):
    n=len(vector)//2
    return tuple(p*x+z for x,z in zip(vector[:n],vector[n:]))


def unpack(p,states):
    return tuple(s//p for s in states)+tuple(s%p for s in states)


def contribution(p,k,s):
    a,b=divmod(k,p)
    x,z=divmod(s,p)
    return (a*x+b*z)%p


@dataclass(frozen=True,slots=True)
class Request:
    p: int
    rows: tuple
    target: tuple
    priors: tuple
    rounds: int=6
    edges: tuple=field(init=False,repr=False,compare=False)

    def __post_init__(self):
        require(type(self.p) is int and self.p in (2,3),"field")
        q=self.p**2
        require(type(self.priors) is tuple and 1<=len(self.priors)<=128,"sites")
        require(type(self.rows) is tuple and 1<=len(self.rows)<=128,"checks")
        require(type(self.rounds) is int and 1<=self.rounds<=6,"rounds")
        for row in self.rows:
            require(type(row) is tuple,"immutable rows")
            digits(row,len(self.priors),q)
        edges=tuple((c,v,k) for c,row in enumerate(self.rows)
                    for v,k in enumerate(row) if k)
        require(len(edges)<=2048,"edge capacity")
        object.__setattr__(self,"edges",edges)
        require(type(self.target) is tuple,"immutable syndrome")
        digits(self.target,len(self.rows),self.p)
        for prior in self.priors:
            require(type(prior) is tuple and len(prior)==q and
                    all(type(x) is int and 0<=x<=31 for x in prior)
                    and min(prior)==0,"normalized joint prior")


def prepare(code,target,priors=None,rounds=6):
    require(type(code) is Code,"expected admitted code")
    p,n=code.p,code.n
    target=digits(target,len(code.rows),p)
    if priors is None:
        priors=((0,)+(6,)*(p*p-1),)*n
    require(type(priors) is tuple and len(priors)==n,"prior width")
    rows=tuple(tuple(p*(-z%p)+x for x,z in zip(row[:n],row[n:]))
               for row in code.rows)
    return Request(p,rows,tuple(-s%p for s in target),priors,rounds)


def satisfied(req,states):
    totals=[0]*len(req.rows)
    for c,v,k in req.edges:
        totals[c]+=contribution(req.p,k,states[v])
    return tuple(t%req.p for t in totals)==req.target


def norm(costs):
    low=min(costs)
    require(low<INF,"empty cost domain")
    return tuple(min(CAP,v-low) for v in costs)


def word(values):
    return "".join(map(str,values))


def message_line(messages):
    return "M"+"".join(f"{v:02d}" for row in messages for v in row)


def messages(req,line):
    q=req.p**2
    require(len(line)==1+2*q*len(req.edges) and line.startswith("M")
            and all(x in "0123456789" for x in line[1:]),"message shape")
    rows=tuple(tuple(int(line[i+2*j:i+2*j+2]) for j in range(q))
               for i in range(1,len(line),2*q))
    require(all(min(r)==0 and max(r)<=CAP for r in rows),"message range")
    return rows


def beliefs(req,outgoing):
    totals=[list(r) for r in req.priors]
    for (_,v,_),msg in zip(req.edges,outgoing):
        totals[v]=[a+b for a,b in zip(totals[v],msg)]
    return tuple(tuple(r) for r in totals)


def reference(req):
    """Independent excluded-edge residue gather, no prefix/suffix code reuse."""
    p,q=req.p,req.p**2
    edges=req.edges
    checks=[[] for _ in req.rows]
    for i,(c,_,_) in enumerate(edges):
        checks[c].append(i)
    incoming=tuple(req.priors[v] for _,v,_ in edges)
    outgoing=((0,)*q,)*len(edges)
    trace=[]
    work=0
    for step in range(req.rounds+1):
        if step:
            new=[]
            for i,(c,_,k) in enumerate(edges):
                state=(0,)+(INF,)*(p-1)
                for j in checks[c]:
                    if j==i:
                        continue
                    a=edges[j][2]
                    state=tuple(min((state[(r-contribution(p,a,s))%p]+incoming[j][s]
                                     for s in range(q)
                                     if state[(r-contribution(p,a,s))%p]<INF),default=INF)
                                for r in range(p))
                    work+=p*q
                new.append(norm(tuple(state[(req.target[c]-contribution(p,k,s))%p]
                                      for s in range(q))))
            outgoing=tuple(new)
        total=beliefs(req,outgoing)
        hard=tuple(min(range(q),key=r.__getitem__) for r in total)
        if step:
            incoming=tuple(norm(tuple(total[v][s]-outgoing[i][s] for s in range(q)))
                           for i,(_,v,_) in enumerate(edges))
        trace.extend((f"R {step} {word(hard)}",message_line(incoming),message_line(outgoing)))
    return {"trace":tuple(trace),"work":work,"status":"FOUND" if satisfied(req,hard) else "UNRESOLVED"}


def native(req):
    require(type(req) is Request,"expected joint request")
    payload="\n".join([*(word(r) for r in req.rows),word(req.target),
                       *(message_line((r,))[1:] for r in req.priors)])+"\n"
    args=[str(BINARY.resolve(strict=True)),str(req.p),str(len(req.priors)),
          str(len(req.rows)),str(req.rounds)]
    proc=subprocess.run(args,input=payload,text=True,encoding="ascii",capture_output=True,
                        check=True,timeout=30,shell=False,cwd=ROOT)
    require(not proc.stderr and len(proc.stdout)<=1_000_000,"native output")
    lines=proc.stdout.splitlines()
    require(len(lines)==3*(req.rounds+1)+1,"trace length")
    for step in range(req.rounds+1):
        fields=lines[3*step].split()
        require(len(fields)==3 and fields[:2]==["R",str(step)] and
                lines[3*step]==f"R {step} {fields[2]}" and
                len(fields[2])==len(req.priors) and
                all(c in "012345678" and int(c)<req.p**2 for c in fields[2]),
                "invalid hard decision")
        for line in lines[3*step+1:3*step+3]:
            messages(req,line)
    hard=tuple(map(int,lines[-4].split()[2]))
    status="FOUND" if satisfied(req,hard) else "UNRESOLVED"
    expected=req.rounds*len(req.edges)*(2*req.p**3+req.p**2)
    require(lines[-1]==f"END {status} {req.rounds} {expected}","native disposition/work")
    return {"trace":tuple(lines[:-1]),"work":expected,"status":status}
