#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Baseline Python one-shot and finite persistent-batch orchestration."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

# Bind loaded code to actual bytes, not a potentially stale cached module.
_loaded=Path(__file__).read_bytes()
_code=sys._getframe().f_code
if compile(_loaded,_code.co_filename,"exec",dont_inherit=True,
           optimize=sys.flags.optimize)!=_code:
    raise RuntimeError("loaded tooling source mismatch")
LOADED_SHA=hashlib.sha256(_loaded).hexdigest()
del _loaded,_code

ROOT=Path(__file__).resolve().parents[1]
MAX_INPUT=4_000_000
MAX_OUTPUT=32_000_000


def require(ok,message):
    if not ok:
        raise ValueError(message)


def validate(groups):
    require(type(groups) is list and 1<=len(groups)<=6,"group bound")
    for g in groups:
        require(type(g) is dict and set(g)=={"engine","args","payloads"},"group shape")
        engine=g["engine"]
        require(engine in ("bp","joint"),"engine")
        args=g["args"]
        require(type(args) is list and len(args)==(5 if engine=="bp" else 4)
                and all(type(x) is str and x.isascii() and x.isdigit() and
                        len(x)<=3 for x in args[:4]),"arguments")
        p,n,m,rounds=map(int,args[:4])
        require(p in (2,3) and 1<=n<=(256 if engine=="bp" else 128)
                and 1<=m<=128 and 1<=rounds<=(32 if engine=="bp" else 6),
                "argument bounds")
        require(engine=="joint" or args[4] in ("native","reuse"),"split policy")
        payloads=g["payloads"]
        require(type(payloads) is list and 1<=len(payloads)<=64,"frame count")
        for payload in payloads:
            require(type(payload) is str and len(payload)<=40000 and payload.endswith("\n"),
                    "frame bound")
            lines=payload[:-1].split("\n")
            q=p if engine=="bp" else p*p
            require(len(lines)==m+1+n and
                    all(len(row)==n and all(c in "012345678" and int(c)<q for c in row)
                        for row in lines[:m]) and
                    sum(c!="0" for row in lines[:m] for c in row)<=2048 and
                    len(lines[m])==m and all(c in "012" and int(c)<p for c in lines[m]),
                    "matrix or syndrome")
            for row in lines[m+1:]:
                require(len(row)==2*q and all(c in "0123456789" for c in row),
                        "prior shape")
                costs=[int(row[j:j+2]) for j in range(0,len(row),2)]
                require(min(costs)==0 and max(costs)<=31,"prior range")
    return groups


def launch(group,payloads,batch):
    kind=group["engine"]
    exe=ROOT/f"build/bin/qec_{kind}_{'batch' if batch else 'cli'}"
    args=[str(exe),*group["args"]]
    if batch:
        args.append(str(len(payloads)))
    proc=subprocess.run(args,input="".join(payloads).encode("ascii"),
                        capture_output=True,check=True,timeout=45,cwd=ROOT)
    require(not proc.stderr and len(proc.stdout)<=MAX_OUTPUT,"native output bound/diagnostics")
    return proc.stdout.decode("ascii")


def dispatch(groups,mode):
    require(mode in ("A","C"),"Python mode")
    validate(groups)
    outputs=[]
    launches=0
    for group in groups:
        if mode=="A":
            pieces=[launch(group,[p],False) for p in group["payloads"]]
            launches+=len(pieces)
            outputs.append("".join(pieces))
        else:
            outputs.append(launch(group,group["payloads"],True))
            launches+=1
    return outputs,launches


def main():
    require(len(sys.argv)==2 and sys.argv[1] in ("A","C"),"driver mode")
    start=time.perf_counter_ns()
    raw=sys.stdin.buffer.read(MAX_INPUT+1)
    require(len(raw)<=MAX_INPUT,"input bound")
    groups=json.loads(raw)
    validate(groups)
    parse_ns=time.perf_counter_ns()-start
    start=time.perf_counter_ns()
    outputs,launches=dispatch(groups,sys.argv[1])
    dispatch_ns=time.perf_counter_ns()-start
    start=time.perf_counter_ns()
    body=json.dumps(outputs,separators=(",",":"),ensure_ascii=True)
    encode_ns=time.perf_counter_ns()-start
    header=json.dumps({"parse_ns":parse_ns,"dispatch_ns":dispatch_ns,
                       "encode_ns":encode_ns,"launches":launches},separators=(",",":"))
    print(header[:-1]+',"outputs":'+body+"}")


if __name__=="__main__":
    main()
