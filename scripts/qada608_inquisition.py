# SPDX-License-Identifier: MPL-2.0
"""Cross-layer adversarial qualification of the frozen Generation VI interfaces."""
import argparse
from collections import Counter
import itertools
import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

from dec import glass_box as g
from dec import glass_reference as ref
from dec import triple_lattice as lat
from dec import observatory as obs
from dec import coincidence as c
from dec import spectral_invariant as sp
from dec import supervisor as sup
from routing import switchboard as sw

ROOT = Path(__file__).resolve().parents[1]
LIMIT = 8388608


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def rejected(call):
    try:
        call()
    except ValueError:
        return
    raise ValueError("adversarial input accepted")


def rehash(record, key="receipt_sha256"):
    record.pop(key, None)
    record[key] = g.digest(g.canonical(record))
    return g.canonical(record)


def plan(epoch, rows):
    return g.canonical({"schema": sw.PLAN_SCHEMA, "epoch": epoch, "requests": [
        {"id": i+1, "tick": tick, "ttl": ttl, "route": route,
         "request": g.request(syndrome).record()}
        for i,(tick,ttl,route,syndrome) in enumerate(rows)]})


def regular(epoch, values, route):
    return plan(epoch, [(2*i,2,route,v) for i,v in enumerate(values)])


def source_record(source):
    return {"plan": json.loads(source.plan), "wire": json.loads(source.wire),
            "receipt": json.loads(source.receipt)}


def fixture_native():
    p = Path(sys.executable)
    return g.Native(p, g.file_digest(p))


def fixture_execute(value, native):
    # Mock receipt only for zero-call and failure-injection experiments.
    s = value.syndrome
    correction = ref.representatives().get(s)
    output = f"{s} {correction if correction is not None else -1}\n".encode()
    payload = {"schema": g.RECEIPT_SCHEMA, "request": value.record(),
               "request_sha256": g.digest(g.canonical(value.record())),
               "native_sha256": native.sha256, "native_output_sha256": g.digest(output),
               "result": {"status": "FOUND" if correction is not None else "NO_REPRESENTATIVE",
                          "correction": correction, "syndrome_consistent": True if correction is not None else None,
                          "logical_outcome": None}, "scope": "fixed-packed-radius-one", "proof": "NOT_RUN"}
    return {**payload, "receipt_sha256": g.digest(g.canonical(payload))}


def admission_controls():
    records = []
    native = fixture_native()
    good = g.canonical(g.request(0).record())
    with patch.object(g, "execute", side_effect=fixture_execute) as call:
        for name, raw in (
            ("truth", g.canonical({**g.request(0).record(), "error": 0})),
            ("policy", g.canonical({**g.request(0).record(), "policy": "adaptive"})),
            ("bool", g.canonical({**g.request(0).record(), "syndrome": True})),
            ("identity", g.canonical({**g.request(0).record(), "model_sha256": "0"*64})),
            ("duplicate", good.replace(b'"syndrome":0', b'"syndrome":0,"syndrome":0')),
            ("size", b" "*(g.LIMIT+1))):
            rejected(lambda: g.decode_request(raw))
            records.append({"id": "request-"+name, "status": "REJECTED", "input_hex": raw.hex()})
        p = regular(1,(0,),"A")
        w = sw.simulate(p)
        a = obs.capture(p,w,native)
        p = regular(2,(7,9),"B")
        b = obs.capture(p,sw.simulate(p),native)
        future = regular(3,(101,),"A")
        for name, wire in (
            ("shape", b"{}\n"),
            ("binding", a.wire),
            ("size", b" "*(sw.WIRE_LIMIT+1)),
            ("frame-bound", g.canonical({"schema":sw.WIRE_SCHEMA,
                "plan_sha256":g.digest(b.plan),"frames":[json.loads(b.wire)["frames"][0]]*129}))):
            call.reset_mock()
            # Oversize Source itself must fail before replay.
            rejected(lambda: sup.supervise((a,obs.Source(b.plan,wire,b.receipt)),native,future))
            require(call.call_count == 0, "historical wire preflight regression")
            records.append({"id":"wire-"+name,"status":"REJECTED","native_calls":0,
                            "bytes":len(wire),"sha256":g.digest(wire)})
        for name, invoke in (
            ("history-size",lambda: sup.supervise((a,)*9,native,future)),
            ("history-order",lambda: sup.supervise((b,a),native,future)),
            ("epoch-wrap",lambda: sup.supervise((a,b),native,regular(0,(101,),"A"))),
            ("plan-size",lambda: sup.supervise((a,b),native,b" "*(sw.PLAN_LIMIT+1))),
            ("row-bound",lambda: sup.supervise((a,b),native,regular(3,range(65),"A"))),
            ("diagnostic-bound",lambda: c.diagnose((0,)*513,256)),
            ("receipt-bound",lambda: sup.verify((a,b),native,future,b" "*(sup.LIMIT+1)))):
            call.reset_mock()
            rejected(invoke)
            require(call.call_count == 0, "invalid bound executed native")
            records.append({"id":name,"status":"REJECTED","native_calls":0})
        # Receipt verification is a replay operation, not wire/plan preflight.
        # Preserve this adverse resource witness, not a successful admission.
        call.reset_mock()
        malformed = obs.Source(b.plan,b.wire,b"{}\n")
        rejected(lambda: sup.supervise((a,malformed),native,future))
        calls = [x.args[0].syndrome for x in call.call_args_list]
        require(calls == [0,7,9], "receipt replay resource witness changed")
        records.append({"id":"malformed-receipt-late","status":"LIMITATION",
                        "admitted":False,"historical_native_calls":calls,"future_calls":0,
                        "reason":"opaque bounded receipt compared after native replay"})
    return records


def aliases():
    records = []
    # Same syndrome and correction, different logical outcomes.
    for error in (0,31):
        require(ref.measure(error)==0,"zero syndrome witness")
        records.append({"id":"logical-alias","error":error,"syndrome":0,"correction":0,
                        "outcome":ref.evaluate(error,0,0)})
    require([r["outcome"] for r in records]==["CORRECTED","LOGICAL_FAILURE"],"logical alias lost")
    for bits in (2,4):
        for delta in (1,None):
            a = [0]*512
            b = a.copy()
            b[2] = delta
            x,y = lat.pack(8,bits,a),lat.pack(8,bits,b)
            require(x.identity()!=y.identity(),"source alias identity")
            for n in (3,5):
                require(lat.project(x,n)==lat.project(y,n),"projection witness")
                receipt = lat.projection_receipt(x,n)
                rejected(lambda: lat.verify_projection(y,n,lat.canonical(receipt)))
                records.append({"id":"projection-alias","bits":bits,"changed":delta,
                                "target":n,"source_a":x.record(),"source_b":y.record(),
                                "equal_target":receipt["target"],"lossless":False})
    a,b = (0,0,1,1),(1,0,0,1)
    x,y = sp.reconstruct(a,4),sp.reconstruct(b,4)
    require(x["cyclic_equal"]==y["cyclic_equal"] and x["linear_equal"]!=y["linear_equal"],
            "cyclic boundary alias")
    records.append({"id":"cyclic-alias","a":list(a),"b":list(b),
                    "cyclic":x["cyclic_equal"],"linear_a":x["linear_equal"],"linear_b":y["linear_equal"]})
    state = sp.reconstruct((0,None,0,None),4)
    require(state["cyclic_equal"]==state["cyclic_support"],"mask-only periodicity")
    records.append({"id":"mask-alias","slots":[0,None,0,None],
                    "categorical":state["cyclic_equal"],"mask":state["cyclic_support"]})
    return records


def native_controls(native):
    direct = [g.execute(g.request(v),native) for v in range(256)]
    counts = Counter(x["result"]["status"] for x in direct)
    require(counts=={"FOUND":76,"NO_REPRESENTATIVE":180},"native domain")
    rows = []
    for route in ("A","B","AUTO"):
        for offset in range(0,256,64):
            p = regular(offset//64,range(offset,offset+64),route)
            w = sw.simulate(p)
            off,none = obs.run(p,w,native)
            on,record = obs.run(p,w,native,(3,5,8))
            require(none is None and off==on,"observer changed original source")
            result = json.loads(on.receipt)
            require(all(r["transport"]=="DELIVERED" and r["execution"]=="COMPLETED"
                        for r in result["rows"]),"clean route delivery")
            require([r["glass"] for r in result["rows"]]==direct[offset:offset+64],"route parity")
            require(all(r["glass"]["result"]["logical_outcome"] is None for r in result["rows"]),
                    "logical authority leak")
            rows.append({"route":route,"offset":offset,"source":source_record(on),"observation":record})
    # Exercise actual native rejection of a rehashed false logical claim.
    forged = json.loads(g.canonical(direct[0]))
    forged["result"]["logical_outcome"]="CORRECTED"
    rejected(lambda: g.verify(g.request(0),native,rehash(forged)))
    # Two real failed transport batches trigger a future route proposal.
    a = obs.capture(p:=regular(1,(0,7),"A"),sw.simulate(p,{2:"drop"}),native)
    b = obs.capture(p:=regular(2,(0,9),"B"),sw.simulate(p,{2:"duplicate"}),native)
    sources = (a,b)
    future = plan(3,[(0,2,"B",0),(0,1,"A",7)])
    record = sup.supervise(sources,native,future)
    require(record["proposal"]["status"]=="PROPOSED_REVIEW_REQUIRED","proposal missing")
    proposed = g.canonical(record["proposal"]["plan"])
    orig = sw.dispatch(future,sw.simulate(future),native)
    auto = sw.dispatch(proposed,sw.simulate(proposed),native)
    require([r["transport"] for r in orig["rows"]]==["DELIVERED","DELIVERED"],"explicit witness")
    require([r["transport"] for r in auto["rows"]]==["DELIVERED","CAPACITY_TIMEOUT"],"AUTO witness")
    require(orig["rows"][0]["glass"]==auto["rows"][0]["glass"],"common delivered parity")
    require(auto["rows"][1]["glass"] is None,"timeout correction leak")
    raw = g.canonical(record)
    mutations = []
    for name in ("authority","double-vote","syndrome","deadline","history","logical-outcome"):
        fake=json.loads(raw)
        if name=="authority":
            fake["execution_authority"]=True
        elif name=="double-vote":
            fake["evidence_family"]["independent_votes"]=2
            fake["evidence_family"]["statistical_authority"]=True
        elif name=="syndrome":
            fake["proposal"]["plan"]["requests"][0]["request"]["syndrome"]=255
            fake["proposal"]["plan_sha256"]=g.digest(g.canonical(fake["proposal"]["plan"]))
        elif name=="deadline":
            fake["proposal"]["plan"]["requests"][1]["ttl"]=16
            fake["proposal"]["plan_sha256"]=g.digest(g.canonical(fake["proposal"]["plan"]))
        elif name=="history":
            fake["trace"][1]["previous_sha256"]="0"*64
            step=fake["trace"][1]
            step.pop("step_sha256")
            step["step_sha256"]=g.digest(g.canonical(step))
            fake["head_sha256"]=step["step_sha256"]
        else:
            fake["diagnostic"]["correction_authority"]=True
            fake["spectral"]["correction_authority"]=True
            for key in ("diagnostic","spectral"):
                nested=fake[key]
                nested.pop("receipt_sha256")
                nested["receipt_sha256"]=g.digest(g.canonical(nested))
        altered=rehash(fake)
        require(altered!=raw,"mutation unchanged")
        rejected(lambda: sup.verify(sources,native,future,altered))
        mutations.append({"id":name,"status":"REJECTED","mutant_sha256":g.digest(altered)})
    require(sup.verify(sources,native,future,raw),"positive replay")
    # A real native receipt changed after generation must fail replay.
    bad=json.loads(b.receipt)
    bad["rows"][0]["glass"]["result"]["logical_outcome"]="CORRECTED"
    rejected(lambda: sup.supervise((a,obs.Source(b.plan,b.wire,rehash(bad))),native,future))
    return {"direct":direct,"counts":dict(counts),"route_batches":rows,
            "authority_mutations":mutations,"historical_receipt_forgery":"REJECTED",
            "auto_counterexample":{"status":"NEGATIVE","sources":[source_record(a),source_record(b)],
                "future":json.loads(future),"proposal":record,"explicit":orig,"auto":auto,
                "explicit_delivered":2,"auto_delivered":1,
                "common_delivered_receipt_equal":True}}


def finite_obligations():
    # Exhaustive executable obligations, distinct from Lean proof execution.
    for s in range(256):
        digits=[(s//4**i)%4 for i in range(4)]
        require(sum(d*4**i for i,d in enumerate(digits))==s,"digit reconstruction")
        req=g.request(s)
        for route in ("A","B","AUTO"):
            _, rr=sw.decode_plan(plan(0,[(0,2,route,s)]))
            require(rr[0].request==req,"route erasure")
    return {"digit_roundtrips":256,"route_projections":768,
            "scope":"finite executable checks","formal_proof":"NOT_RUN"}


def qualify(native):
    controls=admission_controls()
    witness=aliases()
    actual=native_controls(native)
    finite=finite_obligations()
    owner=json.loads((ROOT/"fixtures/qada607_owner_qualification.json").read_text())
    prior=json.loads((ROOT/"fixtures/qada605_owner_outcomes.json").read_text())
    payload={"schema":"qada608.inquisition.v1","native_sha256":native.sha256,
             "admission":controls,"aliases":witness,"native":actual,"finite":finite,
             "prior_owner_supervisor":owner,"prior_owner_outcomes":prior,
             "open_findings":["AUTO_NOT_MONOTONIC","MALFORMED_RECEIPT_REPLAY_COST",
                 "OBSERVATION_ALIASES","NO_DURABLE_HOLD","FORMAL_REFINEMENT_NOT_ESTABLISHED"],
             "production_promotion":False,"formal_proof":"NOT_RUN"}
    return {**payload,"receipt_sha256":g.digest(g.canonical(payload))}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--native",type=Path,required=True)
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--output",type=Path)
    mode.add_argument("--verify",type=Path)
    args=p.parse_args()
    try:
        native=g.Native(args.native,g.file_digest(args.native))
        raw=g.canonical(qualify(native))
        require(len(raw)<=LIMIT,"qualification size")
        if args.verify is not None:
            with args.verify.open("rb") as stream:
                require(raw==stream.read(LIMIT+1),"inquisition replay mismatch")
        else:
            with args.output.open("xb") as stream:
                stream.write(raw)
    except (ValueError,OSError,RuntimeError,RecursionError) as exc:
        print(f"REFUSED: {exc}",file=sys.stderr)
        return 1
    return 0


if __name__=="__main__":
    raise SystemExit(main())
