#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Bounded exact codecs, sparse multiplication and temporal evidence."""
import argparse
import hashlib
import itertools
import json
from pathlib import Path
import re
import statistics
import subprocess
import time

import qada202_oracle as algebra
import qada204_router as temporal
import inv_tomo002 as tomo
from qada201_fault_lab import publish_many

ROOT=Path(__file__).resolve().parents[1]
BINARY=ROOT/"build/bin/qec_codec_cli"
PROTOCOL=ROOT/"fixtures/qada205_protocol.json"
PROTOCOL_BLOB="a60c38113647c6bf4bb1252360baba1f96401412"
MODES=("dense","sparse","masked","adaptive")
DENSITIES=(0,1,4,8,16,24,32,48,64)
PATHS=("codes/qec_codec.ads","codes/qec_codec.adb",
       "codes/qec_codec_primitives.ads","codes/qec_codec_primitives.adb",
       "codes/qec_dixon_opt.ads","codes/qec_dixon_opt.adb",
       "codes/qec_temporal.ads","codes/qec_temporal.adb",
       "codes/qec_dixon.ads","codes/qec_dixon.adb",
       "codes/qec_dixon_primitives.ads","codes/qec_dixon_primitives.adb",
       "codes/qec_tomo.ads","codes/qec_tomo.adb",
       "codes/qec_tomo_primitives.ads","codes/qec_tomo_primitives.adb",
       "src/qec_codec_cli.adb","spark/qec_codec.gpr","qec_ada.gpr",
       "scripts/qada205_compression.py","tests/test_qada205.py",
       "scripts/qada202_oracle.py","scripts/qada204_router.py",
       "scripts/qada203_network.py","scripts/inv_tomo002.py",
       "scripts/qada201_fault_lab.py","scripts/qada201_diagnostics.py",
       "fixtures/qada205_protocol.json",".github/workflows/validate.yml",
       ".github/workflows/proof.yml")
LIMIT=8_000_000


def require(ok,msg):
    if not ok:
        raise ValueError(msg)


def canonical(x):
    return (json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,
                       allow_nan=False)+"\n").encode("ascii")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def protocol():
    raw=PROTOCOL.read_bytes()
    blob=hashlib.sha1(b"blob "+str(len(raw)).encode("ascii")+b"\0"+raw).hexdigest()
    require(blob==PROTOCOL_BLOB,"frozen protocol changed")
    return json.loads(raw)


def encode(x,mode):
    require(len(x)==64 and all(type(v) is int and -1_000_000<=v<=1_000_000
                                for v in x),"invalid coefficient vector")
    items=[(i,v) for i,v in enumerate(x) if v]
    n=len(items)
    sizes=(196,4+4*n,12+3*n)
    m=min(range(3),key=lambda i:(sizes[i],i)) if mode=="adaptive" else MODES.index(mode)
    header=bytes((81,1,m,n))
    def coefficient(v):
        return (v+1_000_000).to_bytes(3,"big")
    if m==0:
        return header+b"".join(coefficient(v) for v in x)
    if m==1:
        return header+b"".join(bytes((i,))+coefficient(v) for i,v in items)
    bits=sum(1<<i for i,_ in items)
    return header+bits.to_bytes(8,"little")+b"".join(coefficient(v) for _,v in items)


def input_row(x):
    return "".join(f"{v+1_000_000:07d}" for v in x)


def native(mode,rows):
    rows=tuple(rows)
    valid=MODES+tuple("decode_"+m for m in MODES)+(
        "scalar","opt","packed","reconstruct","decode_trits","decode_key")
    require(mode in valid and 1<=len(rows)<=2048,"invalid native mode/count")
    require(all(type(r) is str and len(r)<=896 and
                re.fullmatch(r"[0-9a-f]+",r) for r in rows),"invalid native input")
    opts=dict(executable=str(BINARY.resolve(strict=True)),cwd=ROOT,
              input="".join(r+"\n" for r in rows).encode("ascii"),
              capture_output=True,check=True,shell=False,timeout=90)
    n=str(len(rows))
    # Closed mode allowlist, count is derived solely from bounded batch size.
    start=time.perf_counter_ns()
    if mode=="dense":
        p=subprocess.run(["qec_codec_cli","dense",n],**opts)
    elif mode=="sparse":
        p=subprocess.run(["qec_codec_cli","sparse",n],**opts)
    elif mode=="masked":
        p=subprocess.run(["qec_codec_cli","masked",n],**opts)
    elif mode=="adaptive":
        p=subprocess.run(["qec_codec_cli","adaptive",n],**opts)
    elif mode=="decode_dense":
        p=subprocess.run(["qec_codec_cli","decode_dense",n],**opts)
    elif mode=="decode_sparse":
        p=subprocess.run(["qec_codec_cli","decode_sparse",n],**opts)
    elif mode=="decode_masked":
        p=subprocess.run(["qec_codec_cli","decode_masked",n],**opts)
    elif mode=="decode_adaptive":
        p=subprocess.run(["qec_codec_cli","decode_adaptive",n],**opts)
    elif mode=="scalar":
        p=subprocess.run(["qec_codec_cli","scalar",n],**opts)
    elif mode=="opt":
        p=subprocess.run(["qec_codec_cli","opt",n],**opts)
    elif mode=="packed":
        p=subprocess.run(["qec_codec_cli","packed",n],**opts)
    elif mode=="reconstruct":
        p=subprocess.run(["qec_codec_cli","reconstruct",n],**opts)
    elif mode=="decode_trits":
        p=subprocess.run(["qec_codec_cli","decode_trits",n],**opts)
    else:
        p=subprocess.run(["qec_codec_cli","decode_key",n],**opts)
    elapsed=time.perf_counter_ns()-start
    lines=p.stdout.decode("ascii").splitlines()
    fields={}
    while lines and "=" in lines[0]:
        k,v=lines.pop(0).split("=",1)
        require(k not in fields and v.isdigit(),"invalid native measurement")
        fields[k]=int(v)
    require(len(lines)==len(rows),"native row count mismatch")
    fields["process_ns"]=elapsed
    return [line.strip() for line in lines],fields


def draw(*parts):
    return hashlib.sha256(":".join(map(str,("qada205-density-v1",*parts))).encode()).digest()


def vector(density,n,side,small=False):
    order=sorted(range(64),key=lambda i:draw(density,n,side,i,"position"))
    x=[0]*64
    for i in order[:density]:
        raw=draw(density,n,side,i,"value")
        magnitude=1+int.from_bytes(raw[:4],"big")%(3 if small else 1_000_000)
        x[i]=magnitude if raw[4]%2 else -magnitude
    return x


def exhaustive():
    return [list(v)+[0]*60 for v in itertools.product((-1,0,1),repeat=4)]


def boundary():
    return [[0]*64,[1_000_000]*64,[-1_000_000]*64,
            algebra.basis(63,-1_000_000),algebra.basis(0,1_000_000)]


def codec_expected(rows,mode):
    return [encode(x,mode).hex()+" "+input_row(x) for x in rows]


def check_codec(rows,mode):
    inputs=[input_row(x) for x in rows]
    expected=codec_expected(rows,mode)
    actual,metrics=native(mode,inputs)
    require(actual==expected,"native canonical codec mismatch: "+mode)
    require(set(metrics)=={"prepare_ns","encode_ns","decode_ns","rss_kib",
            "element_bits","element_alignment","wire_record_bits",
            "wire_record_alignment","element_stride_bits","wire_stride_bits","process_ns"}
            and metrics["rss_kib"]>0,"missing codec measurement")
    return actual,metrics


def codec_experiment():
    report={}
    observations={}
    controls=exhaustive()+boundary()
    for mode in MODES:
        expected,_=check_codec(controls,mode)
        require(len({encode(x,mode) for x in exhaustive()})==81,"codec collision")
        decoded,_=native("decode_"+mode,[r.split()[0] for r in expected])
        require(decoded==[input_row(x) for x in controls],"standalone decode mismatch")
    for d in DENSITIES:
        rows=[vector(d,n,"codec") for n in range(128)]
        inputs=[input_row(x) for x in rows]
        expected={mode:codec_expected(rows,mode) for mode in MODES}
        # Byte parity and independent decoding before recording samples.
        for mode in MODES:
            check_codec(rows,mode)
            decoded,_=native("decode_"+mode,[r.split()[0] for r in expected[mode]])
            require(decoded==inputs,"independent wire decoding failed")
        samples={mode:[] for mode in MODES}
        for rotation in range(4):
            for mode in MODES[rotation:]+MODES[:rotation]:
                _,m=check_codec(rows,mode)
                samples[mode].append(m)
        report[str(d)]={mode:{"bytes_per_record":len(encode(rows[0],mode)),
                             "total_bytes":sum(len(encode(x,mode)) for x in rows),
                             "sha256":sha(canonical(expected[mode]))}
                        for mode in MODES}
        observations[str(d)]=samples
    return {"mixed_roundtrips_per_method":1152,"small_exhaustive":81,
            "boundary_controls":5,"by_density":report},observations


def product_experiment():
    evidence={}
    observations={}
    for d in DENSITIES:
        pairs=[(vector(d,n,"left",True),vector(d,n,"right",True)) for n in range(128)]
        inputs=[input_row(a)+input_row(b) for a,b in pairs]
        expected=[input_row(algebra.mul(a,b)) for a,b in pairs]
        for mode in ("scalar","opt"):
            actual,_=native(mode,inputs)
            require(actual==expected,"product preflight mismatch")
        samples={m:[] for m in ("scalar","opt")}
        for i in range(4):
            for mode in (("scalar","opt") if i%2==0 else ("opt","scalar")):
                actual,metrics=native(mode,inputs)
                require(actual==expected,"sparse OPT product mismatch")
                require(set(metrics)=={"prepare_ns","kernel_ns","rss_kib",
                        "plan_bits","process_ns"} and metrics["rss_kib"]>0,
                        "missing product measurement")
                samples[mode].append(metrics)
        evidence[str(d)]={"products":len(pairs),"sha256":sha(canonical(expected))}
        observations[str(d)]=samples
    # Large intermediate terms cancel exactly before final narrowing.
    a=algebra.add(algebra.basis(0,1_000_000),algebra.basis(40,1_000_000))
    b=algebra.add(algebra.basis(0,1_000_000),algebra.basis(40,-1_000_000))
    for mode in ("scalar","opt"):
        actual,_=native(mode,[input_row(a)+input_row(b)])
        require(actual==[input_row([0]*64)],"wide cancellation failed")
    return {"mixed_products":1152,"by_density":evidence,
            "wide_cancellation":True},observations


def trit_wire(x):
    return bytes(sum(v*3**j for j,v in enumerate(x[i:i+5]))
                 for i in range(0,64,5))


def temporal_experiment():
    rows=temporal.observation_rows("quadratic",18)
    pivots,selected=temporal.echelon(rows)
    require(len(pivots)==64 and len(temporal.echelon(rows[:153])[0])==63,
            "observation rank mismatch")
    inv=temporal.inverse([rows[i] for i in selected])
    states=[[int(i==j) for j in range(64)] for i in range(64)]
    states.extend([[v%3 for v in draw("temporal",i,0)+draw("temporal",i,1)]
                   for i in range(128)])
    trits=["".join(map(str,x)) for x in states]
    actual,_=native("packed",trits)
    expected=[]
    for x,row in zip(states,trits):
        k=tomo.dense_key(row,4)
        expected.append(f"{trit_wire(x).hex()} {row} {k.to_bytes(2,'big').hex()} {k}")
    require(actual==expected,"packed signature/trit mismatch")
    unpacked,_=native("decode_trits",[trit_wire(x).hex() for x in states])
    require(unpacked==trits,"packed decode mismatch")
    # Exhaustive two-byte key decoding; all 3^9 canonical values.
    for start in range(0,19683,2048):
        keys=list(range(start,min(start+2048,19683)))
        actual,_=native("decode_key",[k.to_bytes(2,"big").hex() for k in keys])
        require(actual==list(map(str,keys)),"packed key decode mismatch")
    inputs=[]
    observations=[]
    for x in states:
        o=temporal.apply(rows,x)
        require(temporal.reconstruct(inv,selected,rows,o)==x,"independent solve mismatch")
        observations.append(o)
        inputs.append(b"".join(tomo.pack(o[i:i+9]).to_bytes(2,"big")
                               for i in range(0,162,9)).hex())
    bad=observations[-1][:]
    redundant=next(i for i in range(162) if i not in selected)
    bad[redundant]=(bad[redundant]+1)%3
    require(temporal.reconstruct(inv,selected,rows,bad) is None,"bad control")
    inputs.append(b"".join(tomo.pack(bad[i:i+9]).to_bytes(2,"big")
                           for i in range(0,162,9)).hex())
    actual,metrics=native("reconstruct",inputs)
    require(actual==trits+["INCONSISTENT"],"native temporal reconstruction mismatch")
    return {"states":len(states),"basis":64,"seeded":128,"frames_per_state":18,
            "full_observation_bytes":36,"selected_independent_trits":64,
            "selected_packed_bytes":13,"packed_state_bytes":13,
            "key_decode_cases":19683,"inconsistent_refused":True,
            "output_sha256":sha(canonical(actual))},metrics


def source():
    subprocess.run(["git","diff","--quiet","HEAD","--"],cwd=ROOT,
                   check=True,shell=False,timeout=15)
    c=subprocess.run(["git","rev-parse","HEAD"],cwd=ROOT,check=True,
                     capture_output=True,shell=False,timeout=15).stdout.decode().strip()
    t=subprocess.run(["git","rev-parse","HEAD^{tree}"],cwd=ROOT,check=True,
                     capture_output=True,shell=False,timeout=15).stdout.decode().strip()
    require(all(re.fullmatch(r"[0-9a-f]{40}",x) for x in (c,t)),"invalid source identity")
    return {"commit":c,"tree":t,"binary_sha256":sha(BINARY.read_bytes()),
            "files":{p:sha((ROOT/p).read_bytes()) for p in PATHS},
            "approved_qada202_blobs":tomo.frozen(),
            "historical_qada202_blobs":tomo.HISTORICAL_PINNED}


def receipt():
    protocol()
    s=source()
    codecs,ct=codec_experiment()
    products,pt=product_experiment()
    states,st=temporal_experiment()
    require(source()==s,"source changed during experiment")
    body={"schema":"qec-ada.qada205.receipt.v1","source":s,
          "protocol_sha256":sha(PROTOCOL.read_bytes()),
          "codecs":codecs,"products":products,"temporal":states}
    return {**body,"sha256":sha(canonical(body))},{
        "codec_samples":ct,"product_samples":pt,"temporal_process":st,
        "timings_not_authenticated":True}


def verify(path):
    with path.open("rb") as stream:
        raw=stream.read(LIMIT+1)
    require(len(raw)<=LIMIT,"receipt size bound")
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
            outputs=[]
            if a.observations:
                outputs.append((a.observations,canonical({"receipt":r["sha256"],"observations":t})))
            outputs.append((a.path,canonical(r)))
            publish_many(outputs)
            metrics={}
            for label,group in (("codec",t["codec_samples"]),("product",t["product_samples"])):
                metrics[label]={d:{m:{k:statistics.median(s[k] for s in samples)
                     for k in samples[0]} for m,samples in by_mode.items()}
                     for d,by_mode in group.items()}
            print("Observational medians",json.dumps(metrics,sort_keys=True))
            print("Temporal process",json.dumps(t["temporal_process"],sort_keys=True))
        else:
            r=verify(a.path)
        print(json.dumps({k:r[k] for k in ("codecs","products","temporal")},sort_keys=True))
        print("PASS QADA-205",r["sha256"])
    except (OSError,ValueError,subprocess.SubprocessError) as exc:
        p.exit(1,f"FAIL QADA-205: {exc}\n")


if __name__=="__main__":
    main()
