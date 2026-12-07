# SPDX-License-Identifier: MPL-2.0
"""Independent final-cohort evaluation and scoped cost controls."""
from itertools import combinations, product
import hashlib
import subprocess
from pathlib import Path
import sys
from .interface import require, loaded_source
from .geometry_eval import CLASSES, independent_cost

LOADED_SHA=loaded_source(__file__,sys._getframe().f_code)
PROBE=Path(__file__).resolve().parents[1]/"build/bin/qec_history_cost_probe"


def block(a,b):
    return 6*int(a!=0)+6*int(b!=0)-5*int(a==b and a!=0)


def cost_controls():
    expected=[]
    count=0
    for p in (2,3):
        for a in range(p*p):
            expected.append(f"S {p} {a} {6*int(a!=0)}")
            for b in range(p*p):
                c=block(a,b)
                require((c==0)==(a==b==0) and (c==0 or c>=6),"positive pair block")
                expected.append(f"P {p} {a} {b} {c}")
                count+=1
        for a in range(p):
            expected.append(f"R {p} {a} {3*int(a!=0)}")
    got=subprocess.run([str(PROBE.resolve(strict=True))],capture_output=True,
                       check=True,timeout=10,encoding="ascii")
    require(not got.stderr and got.stdout=="\n".join(expected)+"\n","native cost probe mismatch")
    return {"pair_cases":count,"single_cases":13,"readout_cases":5,
            "probe_sha256":hashlib.sha256(PROBE.read_bytes()).hexdigest(),
            "formal_discharge":"SEPARATE_CI_REQUIRED"}


def check_exact(lab,obs,base,actual,detail,req):
    require((actual.status,actual.correction)==(base.status,base.correction),
            "adaptive exact result differs from frozen geometry")
    zero=all(v==0 for row in (*obs.noisy,obs.terminal) for v in row)
    require(detail["route"]==("ZERO_HISTORY" if zero else "GEOMETRY") and
            detail["native_calls"]==int(not zero),"adaptive route accounting")
    if actual.status=="FOUND":
        value=lab.unpack_history(detail["history"])
        require(value is not None and value[0]==obs and
                tuple(-v%lab.code.p for v in value[1])==actual.correction,
                "adaptive history reconstruction")
        if zero:
            require(detail["history"]==(0,)*len(req.priors) and value[2]==0,
                    "zero cost witness")
    else:
        require(detail["history"] is None,"refusal carries history")


def check_consensus(lab,obs,base,temporal,guarded,actual,detail):
    def equivalent(a,b):
        return lab.ev.classify(tuple((x-y)%lab.code.p for x,y in zip(a,b)))==(
            "STABILIZER_EQUIVALENT_SUCCESS")
    if base.status!="FOUND":
        status,reason=base.status,"BASE_REFUSAL"
    elif temporal.status!="FOUND" or guarded.status!="FOUND":
        status,reason="UNRESOLVED","COMPARATOR_REFUSAL"
    elif not (equivalent(base.correction,temporal.correction) and
              equivalent(base.correction,guarded.correction)):
        status,reason="UNRESOLVED","COSET_DISAGREEMENT"
    else:
        status,reason="FOUND","AGREEMENT"
    require(actual.status==status and actual.correction==(base.correction if status=="FOUND" else None)
            and detail["reason"]==reason and detail["route"]=="CONSENSUS"
            and detail["native_calls"]==1 and detail["geometry"]==base.record()
            and detail["temporal"]==temporal.record() and detail["guarded"]==guarded.record(),
            "independent consensus admission")
    if status=="FOUND":
        v=lab.unpack_history(detail["history"])
        require(v is not None and v[0]==obs and
                tuple(-a%lab.code.p for a in v[1])==actual.correction,
                "consensus history reconstruction")
    else:
        require(detail["history"] is None,"consensus refusal carries history")


def final_samples(lab,pairs):
    p,n,m,t=lab.code.p,lab.code.n,len(lab.code.rows),lab.horizon
    require(t==2 and n>=4 and bool(pairs),"sample model")
    others=tuple(pair for pair in combinations(range(n),2) if pair not in pairs)
    for i in range(48):
        label=CLASSES[i%8]
        h=hashlib.sha256(f"qada406-final-v1:{lab.code.name}:{i}".encode("ascii")).digest()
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


