#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Independent finite-field catalog, native conformance and observational costs."""
import argparse
from collections import Counter
from functools import lru_cache
import hashlib
import itertools
import json
import os
from pathlib import Path
import statistics
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
BINARY = ROOT / "build/bin/qec_tomo_cli"
MODES = ("scalar", "positional", "bucket", "combined", "quadratic")
WIDTHS = (1, 5, 5, 9, 9)
# The preregistered baseline remains immutable in Git history. The
# approved QADA-202 evidence-hardening commit changed only two of these
# ten pinned paths; the active checkout must match its exact new blobs.
HISTORICAL_COMMIT = "43b17da6ea202283d6b5d6ed69d7d31b0f29ca9a"
HISTORICAL_TREE = "598839a9b4b4b3a8b6097c5516941590f510e01f"
CORRECTIVE_COMMIT = "ddd8decf1de181ad8e075fc921ed5cc26ffca9bd"
CORRECTIVE_TREE = "c3cc8314143e1d81f7e975eb72ce3c2a89e2f013"
HISTORICAL_PINNED = {
    "codes/qec_dixon.adb":"9118ea1a60aa19369521e113afc423a6852942cd",
    "codes/qec_dixon.ads":"a28315f7735518b6a822aebba8b882c8a09bf4bd",
    "codes/qec_dixon_primitives.adb":"ff52a1bdbc5052a9c792d54c64de9e99d7306567",
    "codes/qec_dixon_primitives.ads":"23d06b9931af4fc8af7f2ce774296c870182d363",
    "fixtures/qada202_protocol.json":"5c9acbf1fc762c9f9fe86f343fa72f47c2c3ae97",
    "scripts/qada202_experiment.py":"cabd7e21fef99b2aff432deefe51224b0b70492d",
    "scripts/qada202_oracle.py":"a5586141ea2581b9780315369ca008035d98496c",
    "spark/qec_dixon.gpr":"996b40546dbb6ab04b8d79bc9effb5010452c1b0",
    "src/qec_dixon_cli.adb":"4068e2014f297e511d90aed3bb2e8184178525e7",
    "tests/test_qada202.py":"6c22354fbbb46b6509e8cc16f6314dbf1ee30ff0",
}
PINNED = {
    **HISTORICAL_PINNED,
    "scripts/qada202_experiment.py":"78b3493ee580b135be30c0e2898c3d504ad608d0",
    "tests/test_qada202.py":"212fcfb5d728233a612964ec6109c588326784ed",
}
PATHS = ("codes/qec_tomo.ads","codes/qec_tomo.adb","codes/qec_tomo_primitives.ads",
         "codes/qec_tomo_primitives.adb","src/qec_tomo_cli.adb","spark/qec_tomo.gpr",
         "scripts/inv_tomo002.py","tests/test_inv_tomo002.py",
         "fixtures/inv_tomo002_protocol.json","research/INV-TOMO-002.md",
         ".github/workflows/validate.yml",".github/workflows/proof.yml","qec_ada.gpr")
LIMIT = 4_000_000


def require(ok, message):
    if not ok:
        raise ValueError(message)


def canonical(x):
    return (json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,
                       allow_nan=False)+"\n").encode("ascii")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def frozen():
    for path,expected in PINNED.items():
        raw=(ROOT/path).read_bytes()
        actual=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
        require(actual==expected,"QADA-202 frozen blob changed: "+path)
    return PINNED.copy()


def digits(a,n):
    return tuple(a//3**i%3 for i in range(n))


def pack(x):
    return sum(v*3**i for i,v in enumerate(x))


def field_add(a,b):
    return pack(tuple((x+y)%3 for x,y in zip(digits(a,4),digits(b,4))))


@lru_cache(maxsize=6561)
def field_mul(a,b):
    # Shift-and-reduce independent of native coefficient convolution.
    result=0
    for d in digits(b,4):
        for _ in range(d):
            result=field_add(result,a)
        high,a=divmod(a,27)
        a=field_add(3*a,(0,7,5)[high])
    return result



def divisible(poly, divisor):
    p=list(poly)
    for i in range(len(p)-1,len(divisor)-2,-1):
        factor=p[i]%3
        for j,v in enumerate(divisor):
            p[i-len(divisor)+1+j]=(p[i-len(divisor)+1+j]-factor*v)%3
    return not any(p)


def field_control():
    poly=(2,1,0,0,1)
    require(all(not divisible(poly,c+(1,)) for d in (1,2)
                for c in itertools.product(range(3),repeat=d)),"reducible polynomial")
    products=[field_mul(a,b) for a,b in itertools.product(range(81),repeat=2)]
    require(all(1 in products[a*81:(a+1)*81] for a in range(1,81)),
            "noninvertible field element")
    return products


@lru_cache(maxsize=64)
def columns(i):
    p=(1,)+digits(i,4)
    b=tuple(int(i%5==j) for j in range(5))
    return ((1,),p,b,p+b[:4],p+digits(field_mul(i,i),4))


def rank(matrix):
    a=[list(r) for r in matrix]
    r=0
    for c in range(len(a[0])):
        pivot=next((j for j in range(r,len(a)) if a[j][c]),None)
        if pivot is None:
            continue
        a[r],a[pivot]=a[pivot],a[r]
        a[r]=[v*a[r][c]%3 for v in a[r]]
        for j in range(r+1,len(a)):
            k=a[j][c]
            a[j]=[(x-k*y)%3 for x,y in zip(a[j],a[r])]
        r+=1
        if r==len(a):
            break
    return r


def faults(weight):
    for indices in itertools.combinations(range(64),weight):
        for changes in itertools.product((1,2),repeat=weight):
            yield tuple(zip(indices,changes))


# Independent oracle uses coordinate dot products. Precompute only
# signed columns to keep exhaustive triple enumeration bounded.
COLS=tuple(tuple(columns(i)[m] for i in range(64)) for m in range(5))


def key(f,m):
    return pack(tuple(sum(d*COLS[m][i][j] for i,d in f)%3
                      for j in range(WIDTHS[m])))


def keys(f):
    return tuple(key(f,m) for m in range(5))


def dense_key(row,m):
    return key(tuple((i,int(d)) for i,d in enumerate(row) if d!="0"),m)


def native(mode,rows=()):
    rows=tuple(rows)
    require(len(rows)<=20_000 and all(type(x) is str and len(x)==64 and
            set(x)<=set("012") for x in rows),"invalid native input")
    require(mode in ("field","catalog")+MODES,"invalid native mode")
    require(mode in MODES or not rows,"static probe accepts no rows")
    options=dict(executable=str(BINARY.resolve(strict=True)),cwd=ROOT,
                 input="".join(r+"\n" for r in rows).encode("ascii"),
                 capture_output=True,check=True,shell=False,timeout=120)
    if mode=="field":
        result=subprocess.run(["qec_tomo_cli","field"],**options)
    elif mode=="catalog":
        result=subprocess.run(["qec_tomo_cli","catalog"],**options)
    elif mode=="scalar":
        result=subprocess.run(["qec_tomo_cli","scalar"],**options)
    elif mode=="positional":
        result=subprocess.run(["qec_tomo_cli","positional"],**options)
    elif mode=="bucket":
        result=subprocess.run(["qec_tomo_cli","bucket"],**options)
    elif mode=="combined":
        result=subprocess.run(["qec_tomo_cli","combined"],**options)
    else:
        result=subprocess.run(["qec_tomo_cli","quadratic"],**options)
    return [tuple(map(int,line.split())) for line in result.stdout.decode("ascii").splitlines()]


def lookup(catalog,k):
    candidates=catalog.get(k,())
    return ("NONE" if not candidates else "UNIQUE" if len(candidates)==1 else
            "AMBIGUOUS"),candidates


def catalog_bytes(catalog):
    # Concrete portable record stream: 2-byte big-endian key, 1-byte
    # weight, then one byte per (index, delta) using 2*index+delta-1.
    return b"".join(k.to_bytes(2,"big")+bytes([len(f)])+
                    bytes(2*i+d-1 for i,d in f)
                    for k in sorted(catalog) for f in catalog[k])


def run():
    frozen()
    products=field_control()
    require(native("field")==[(x,) for x in products],"native field mismatch")
    actual=native("catalog")
    require(len(actual)==341505,"native catalog length mismatch")
    catalogs=[{} for _ in MODES]
    triple=[Counter() for _ in MODES]
    misses=[0]*5
    aliases=[0]*5
    witnesses=[None]*5
    alias_witness=[None]*5
    offset=0
    start=time.perf_counter_ns()
    for w in range(3):
        for f in faults(w):
            expected=keys(f)
            require(actual[offset]==expected,"native bounded catalog mismatch")
            for m,k in enumerate(expected):
                catalogs[m].setdefault(k,[]).append(f)
            offset+=1
    build_ns=time.perf_counter_ns()-start
    require(len(catalogs[4])==8193 and all(len(v)==1 for v in catalogs[4].values()),
            "quadratic collision including identity")
    start=time.perf_counter_ns()
    checked=0
    for f in itertools.chain.from_iterable(faults(w) for w in range(3)):
        status,candidate=lookup(catalogs[4],key(f,4))
        require(status=="UNIQUE" and len(candidate)==1 and candidate[0]==f,
                "bounded localization mismatch")
        checked+=1
    lookup_ns=time.perf_counter_ns()-start
    for f in faults(3):
        expected=keys(f)
        require(actual[offset]==expected,"native triple mismatch")
        for m,k in enumerate(expected):
            triple[m][k]+=1
            misses[m]+=k==0
            if k==0 and witnesses[m] is None:
                witnesses[m]=f
            if k in catalogs[m]:
                aliases[m]+=1
                if alias_witness[m] is None:
                    alias_witness[m]={"fault":f,"key":k,"candidate":catalogs[m][k][0]}
        offset+=1
    require(offset==len(actual) and misses[4]==0,"triple gate failed")
    report={}
    for m,name in enumerate(MODES):
        cat=catalogs[m]
        counts=Counter(len(v)-int(k==0) for k,v in cat.items())
        counts.pop(0,None)
        nonzero_fault_classes=[len(v)-int(k==0) for k,v in cat.items()
                               if len(v)>int(k==0)]
        encoded=catalog_bytes(cat)
        report[name]={"rank":rank(tuple(zip(*COLS[m]))),
                      "width":WIDTHS[m],
                      "packed_bits":(3**WIDTHS[m]-1).bit_length(),
                      "catalog_records":8193,"catalog_bytes":len(encoded),
                      "catalog_sha256":sha(encoded),
                      "distinct_fault_signatures":len(nonzero_fault_classes),
                      "max_collision":max(nonzero_fault_classes),
                      "unique_faults":sum(len(v)==1 and k!=0 for k,v in cat.items()),
                      "weight12_misses":len(cat.get(0,()))-1,
                      "collision_histogram":{str(k):v for k,v in sorted(counts.items())},
                      "triple_misses":misses[m],
                      "triple_aliases_to_weight_le2":aliases[m],
                      "triple_distinct":len(triple[m]),
                      "triple_max_collision":max(triple[m].values()),
                      "invisible_triple":witnesses[m],
                      "triple_alias_example":alias_witness[m]}
        report[name]["nullity"]=64-report[name]["rank"]
    require([report[m]["rank"] for m in MODES]==[1,5,5,9,9],"rank mismatch")
    # Explicit dense controls: all possible single-coordinate values,
    # representative paired faults and dense mixed-sparsity inputs.
    rows=[]
    for n in range(1024):
        h=hashlib.sha256(f"inv-tomo002-cost-v1:{n}:0".encode()).digest()+hashlib.sha256(
            f"inv-tomo002-cost-v1:{n}:1".encode()).digest()
        rows.append("".join(str(v%3 if n%4==3 or v%4<=n%4 else 0) for v in h))
    expected=[[ (dense_key(row,m),) for row in rows] for m in range(5)]
    times=[]
    for reverse in (False,True):
        order=list(range(5))[::(-1 if reverse else 1)]
        for rotation in range(5):
            ordered=order[rotation:]+order[:rotation]
            for m in ordered:
                start=time.perf_counter_ns()
                got=native(MODES[m],rows)
                elapsed=time.perf_counter_ns()-start
                require(got==expected[m],"native dense signature mismatch")
                times.append({"reverse":reverse,"rotation":rotation,"method":MODES[m],
                              "process_ns":elapsed})
    # Full independent exact comparison of candidate residuals, separate
    # from the signature catalog (not a recovery/authorization operation).
    start=time.perf_counter_ns()
    verified=0
    for f in itertools.chain.from_iterable(faults(w) for w in range(3)):
        _,c=lookup(catalogs[4],key(f,4))
        expected_row=[0]*64
        candidate_row=[0]*64
        for i,d in f:
            expected_row[i]=d
        for i,d in c[0]:
            candidate_row[i]=d
        require(candidate_row==expected_row,"full candidate mismatch")
        verified+=1
    compare_ns=time.perf_counter_ns()-start
    deterministic={"schema":"qec-ada.inv-tomo002.evidence.v1",
        "field_products":6561,"field_sha256":sha(canonical(products)),
        "weight_counts":[1,128,8064,333312],"native_catalog_sha256":sha(canonical(actual)),
        "methods":report,"candidate_reconstructions":checked,
        "full_candidate_checks":verified,"dense_frames":len(rows),
        "dense_input_sha256":sha(canonical(rows)),
        "dense_output_sha256":{name:sha(canonical(expected[m])) for m,name in enumerate(MODES)}}
    observations={"batch_process_ns":times,
        "median_process_ns":{name:statistics.median(t["process_ns"] for t in times
                    if t["method"]==name) for name in MODES},
        "catalog_build_and_native_comparison_ns":build_ns,
        "python_signature_and_lookup_ns":lookup_ns,
        "python_lookup_and_full_comparison_ns":compare_ns,
        "timings_not_authenticated":True}
    return deterministic,observations


def source():
    subprocess.run(["git","diff","--quiet","HEAD","--"],cwd=ROOT,check=True,timeout=15)
    commit=subprocess.run(["git","rev-parse","HEAD"],cwd=ROOT,check=True,
                          capture_output=True,timeout=15).stdout.decode().strip()
    tree=subprocess.run(["git","rev-parse","HEAD^{tree}"],cwd=ROOT,check=True,
                        capture_output=True,timeout=15).stdout.decode().strip()
    return {"commit":commit,"tree":tree,"binary_sha256":sha(BINARY.read_bytes()),
            "files":{p:sha((ROOT/p).read_bytes()) for p in PATHS},"preserved":frozen(),
            "qada202_lineage":{"historical_commit":HISTORICAL_COMMIT,
                               "historical_tree":HISTORICAL_TREE,
                               "historical_blobs":HISTORICAL_PINNED.copy(),
                               "corrective_commit":CORRECTIVE_COMMIT,
                               "corrective_tree":CORRECTIVE_TREE}}


def receipt():
    s=source()
    evidence,observations=run()
    require(source()==s,"source changed")
    body={"source":s,"evidence":evidence}
    return {**body,"sha256":sha(canonical(body))},observations


def publish(path,raw):
    require(len(raw)<=LIMIT,"receipt bound")
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        temp=Path(f.name)
        try:
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
            os.link(temp,path)
        finally:
            temp.unlink()


def verify(path):
    with path.open("rb") as f:
        raw=f.read(LIMIT+1)
    require(len(raw)<=LIMIT,"receipt bound")
    r,_=receipt()
    require(raw==canonical(r),"semantic replay mismatch")
    return r


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("create","verify"))
    p.add_argument("path",type=Path)
    p.add_argument("--observations",type=Path)
    a=p.parse_args()
    if a.action=="verify" and a.observations:
        p.error("timings not authenticated")
    try:
        if a.action=="create":
            r,t=receipt()
            publish(a.path,canonical(r))
            if a.observations:
                publish(a.observations,canonical({"receipt":r["sha256"],"observations":t}))
            print("Observational median process ns",json.dumps(t["median_process_ns"]))
        else:
            r=verify(a.path)
        print(json.dumps(r["evidence"]["methods"],sort_keys=True))
        print("PASS INV-TOMO-002",r["sha256"])
    except (OSError,ValueError,subprocess.SubprocessError) as exc:
        p.exit(1,f"FAIL INV-TOMO-002: {exc}\n")


if __name__=="__main__":
    main()
