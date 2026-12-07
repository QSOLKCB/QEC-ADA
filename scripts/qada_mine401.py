#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Pre-QADA-401 research controls; no imported or executed donor code."""
from __future__ import annotations

import argparse
from fractions import Fraction
from itertools import product
from math import prod, tanh
from pathlib import Path
import subprocess
import sys

import qada_mine as mine

SUPPLEMENT=mine.ROOT/"research/mine/QADA401_EXCAVATION.json"
DOC=mine.ROOT/"research/mine/QADA401_EXCAVATION.md"
POLY={2:7,3:11,4:19}
require=mine.require


def field_mul(a,b,e):
    # Shift/reduce, independent of donor multiplication tables.
    out=0
    while b:
        if b&1:
            out^=a
        a<<=1
        if a&(1<<e):
            a^=POLY[e]
        b>>=1
    return out


def companion(a,e):
    return tuple(tuple((field_mul(a,1<<j,e)>>i)&1 for j in range(e))
                 for i in range(e))


def transpose(a):
    return tuple(zip(*a))


def matrix_mul(a,b):
    return tuple(tuple(sum(x*y for x,y in zip(r,c))%2 for c in zip(*b)) for r in a)


def matrix_xor(a,b):
    return tuple(tuple(x^y for x,y in zip(r,s)) for r,s in zip(a,b))


def field_controls():
    counts={}
    for e in POLY:
        q=1<<e
        for a,b in product(range(q),repeat=2):
            A,B=companion(a,e),companion(b,e)
            require(companion(a^b,e)==matrix_xor(A,B),"companion addition")
            require(companion(field_mul(a,b,e),e)==matrix_mul(A,B),"companion product")
            block=matrix_mul(A,transpose(B))
            require(not any(map(any,matrix_xor(block,block))),"paired column cancellation")
        for a in range(1,q):
            require(sum(field_mul(a,b,e)==1 for b in range(q))==1,"inverse")
        counts[str(q)]=q*q
    # GF(8) orthogonal field pair whose same-basis transposed expansion fails.
    require(field_mul(2,5,3)==1,"field witness")
    result=matrix_xor(matrix_mul(companion(1,3),transpose(companion(1,3))),
                      matrix_mul(companion(2,3),transpose(companion(5,3))))
    require(result==((1,1,0),(1,0,1),(1,0,1)),"transpose counterexample")
    A=((1,1,0),(0,1,1),(1,0,1))
    det=A[0][0]*(A[1][1]*A[2][2]-A[1][2]*A[2][1])-A[0][1]*(
        A[1][0]*A[2][2]-A[1][2]*A[2][0])+A[0][2]*(
        A[1][0]*A[2][1]-A[1][1]*A[2][0])
    span={tuple(sum(c*r[i] for c,r in zip(co,A))%2 for i in range(3))
          for co in product(range(2),repeat=3)}
    require(det==2 and len(span)==4,"rank counterexample")
    return {"field_pairs":counts,"total_pairs":sum(counts.values()),
            "paired_column_block_checks":sum(counts.values()),
            "transpose_witness":{"field":8,"BX":[1,2],"BZ":[1,5],
                                 "expanded_product":result},
            "rank_witness":{"matrix":A,"real_determinant":det,"gf2_rank":2,"real_rank":3}}


def binary_scalar(values,target):
    return tuple((-1 if (target+sum(x<0 for j,x in enumerate(values) if j!=i))%2
                  else 1)*min(abs(x) for j,x in enumerate(values) if j!=i)
                 for i in range(len(values)))


def binary_two_min(values,target):
    first,second=sorted(range(len(values)),key=lambda i:(abs(values[i]),i))[:2]
    sign=(-1)**(target+sum(x<0 for x in values))
    return tuple(sign*(-1 if x<0 else 1)*abs(values[second if i==first else first])
                 for i,x in enumerate(values))


def ternary_scalar(costs,coefficients,target):
    return min(sum(v[x] for v,x in zip(costs,assignment))
               for assignment in product(range(3),repeat=len(costs))
               if sum(c*x for c,x in zip(coefficients,assignment))%3==target)


def ternary_convolution(costs,coefficients):
    state=[0,None,None]
    for v,c in zip(costs,coefficients):
        state=[min(state[(r-c*x)%3]+v[x] for x in range(3)
                   if state[(r-c*x)%3] is not None) for r in range(3)]
    return state


def message_controls():
    binary=0
    for degree in range(2,6):
        for values in product(range(-2,3),repeat=degree):
            for target in (0,1):
                require(binary_scalar(values,target)==binary_two_min(values,target),
                        "binary exclusion mismatch")
                binary+=1
    costs=[v for v in product(range(3),repeat=3) if min(v)==0]
    ternary=0
    for degree in (1,2,3):
        for inputs in product(costs,repeat=degree):
            for coefficients in product((1,2),repeat=degree):
                expected=[ternary_scalar(inputs,coefficients,t) for t in range(3)]
                require(ternary_convolution(inputs,coefficients)==expected,
                        "ternary convolution mismatch")
                ternary+=1
    require(binary==7800 and ternary==56354,"control inventory")
    # Donor-style singleton message zero leaves positive prior hard0.
    require(int(4+0<0)==0 and 0!=1,"singleton witness")
    # Direct exclusion of a zero tanh factor differs from total/epsilon.
    # Exact rational factors witness the algebra without float tolerance.
    factors=(Fraction(0),Fraction(1,2),Fraction(3,4))
    direct=prod(factors[1:])
    quotient=prod(factors)/(factors[0]+Fraction(1,10**30))
    require(direct==Fraction(3,8) and quotient==0,"zero exclusion witness")
    return {"binary_exclusion_cases":binary,"ternary_convolution_cases":ternary,
            "ternary_normalized_cost_vectors":len(costs),
            "singleton_witness":{"H":[[1]],"syndrome":[1],"positive_prior":4,
                                 "zero_check_message":0,"hard":0,"required":1},
            "zero_factor_witness":{"direct":[3,8],"quotient":[0,1]}}


def boundary_controls():
    p=Fraction(1,10)
    y=p/3
    independent=(2*p/3)**2
    require(y==Fraction(1,30) and independent==Fraction(1,225),"joint prior witness")
    damped=tuple((1-Fraction(1,2))*4+Fraction(1,2)*old for old in (0,2))
    require(damped==(2,3),"damping context witness")
    # Equal signs, different check-node updates.
    require(binary_scalar((1,2),0)!=binary_scalar((1,3),0),"sign alias witness")
    # A residual Z on site 2 commutes with Z on site 1 but is not a stabilizer.
    stabilizer=(0,0,1,0)
    residual=(0,0,0,1)
    syndrome=(stabilizer[0]*residual[2]+stabilizer[1]*residual[3]-
              stabilizer[2]*residual[0]-stabilizer[3]*residual[1])%2
    require(syndrome==0 and residual not in ((0,0,0,0),stabilizer),
            "logical residual witness")
    orbit=[0,1,0,1]
    require(all(orbit[i+1]==1-orbit[i] for i in range(3)),"cycle witness")
    return {"joint_prior":{"p":[1,10],"actual_Y":[1,30],"independent_Y":[1,225]},
            "damped_outputs":[int(v) for v in damped],
            "sign_alias_inputs":[[1,2],[1,3]],"bounded_orbit":orbit,
            "logical_witness":{"stabilizer":stabilizer,"residual":residual,
                               "syndrome":[syndrome],"logical":"NONTRIVIAL_LOGICAL"}}


def controls():
    return {"field":field_controls(),"messages":message_controls(),
            "boundaries":boundary_controls(),"authority":"NONE",
            "execution":"INDEPENDENT_BOUNDED_MATHEMATICAL_CONTROLS",
            "native_bp":"NOT_IMPLEMENTED","proof":"NOT_EVALUATED"}


def combined():
    old,inventory,_,hashes=mine.load()
    raw=mine.bounded_read(SUPPLEMENT)
    supplement=mine.parse(raw)
    require(type(supplement) is dict and set(supplement)==set(old)
            and supplement["schema"]=="qada-mine-supplement-v1","supplement schema")
    for key in ("repository","commit","tree","authority"):
        require(supplement[key]==old[key],"supplement identity")
    require(type(supplement["claims"]) is list and
            [c["id"] for c in supplement["claims"]]==
            [f"MINE-{n:03d}" for n in range(17,32)],"supplement claim inventory")
    catalogue={**old,"claims":[*old["claims"],*supplement["claims"]]}
    entries=mine.check(catalogue,inventory)
    return catalogue,inventory,entries,{**hashes,"supplement_sha256":mine.sha(raw)}


def report(root):
    catalogue,inventory,entries,hashes=combined()
    return {"schema":"qada-mine401-audit-v1",**hashes,
            "tool_sha256":mine.sha(mine.bounded_read(Path(__file__))),
            "base_tool_sha256":mine.sha(mine.bounded_read(Path(mine.__file__))),
            "dossier_sha256":mine.sha(mine.bounded_read(DOC)),
            "sources":mine.audit_checkout(root,catalogue,inventory,entries),
            "controls":controls()}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="command",required=True)
    sub.add_parser("controls")
    sub.add_parser("dossier")
    for name in ("audit","verify"):
        cmd=sub.add_parser(name)
        cmd.add_argument("--donor",type=Path,required=True)
        if name=="verify":
            cmd.add_argument("receipt",type=Path)
    args=parser.parse_args()
    try:
        if args.command=="controls":
            result=controls()
        elif args.command=="dossier":
            result=mine.dossier(combined()[0],"QADA-401")
        else:
            result=report(args.donor)
            if args.command=="verify":
                replay=mine.canonical(result)
                require(mine.bounded_read(args.receipt)==replay,"supplement replay differs")
                result={"status":"PASS","receipt_sha256":mine.sha(replay)}
        sys.stdout.buffer.write(mine.canonical(result))
    except (ValueError,OSError,TypeError,KeyError,RecursionError,subprocess.SubprocessError) as exc:
        parser.exit(1,f"QADA-MINE-002: {exc}\n")


if __name__=="__main__":
    main()
