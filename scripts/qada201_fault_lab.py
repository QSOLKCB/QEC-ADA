#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Bounded synthetic result-boundary fault experiment and semantic replay."""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import ExitStack
import hashlib
import itertools
import json
import os
from pathlib import Path
import platform
import re
import statistics
import subprocess
import tempfile
import time

from qada201_diagnostics import rank_lanes

ROOT = Path(__file__).resolve().parents[1]
BINARY = ROOT / "build/bin/qec_fault_lab"
PROTOCOL = ROOT / "fixtures/qada201_protocol.json"
PROTOCOL_BLOB = "f430e27ce4a2843b0b03f0808f1b14b5eab64305"
CLASSES = ("clean", "single", "stale", "wrong_index", "drop", "duplicate",
           "periodic", "burst", "cancellation", "persistent", "checkpoint",
           "serialization")
LANES = ("arithmetic", "gate", "syndrome", "routing", "evidence")
BOUNDS = ((0, 2), (2, 6), (6, 14), (14, 18), (18, 22))
SEED = "qada201-heldout-v1"
PER_CLASS = 100
MAX_RECEIPT = 32_000_000
SOURCE_PATHS = (
    "fixtures/qada201_protocol.json", "research/QADA201_PROTOCOL.md",
    "scripts/qada201_fault_lab.py", "scripts/qada201_diagnostics.py",
    "tests/test_qada201.py",
    "src/qec_fault_lab.adb", "invariants/qec_recovery_gate.ads",
    "invariants/qec_recovery_gate.adb", "spark/qec_recovery.gpr",
    "codes/qec_proof_kernel.ads", "codes/qec_proof_kernel.adb",
    "codes/qec_gate_step.ads", "codes/qec_gate_step.adb",
    "codes/qec_toric.ads", "codes/qec_toric.adb", "codes/qec_gf3.ads",
    "codes/qec_gf3.adb", "codes/qec_linear_gf3.ads",
    "codes/qec_linear_gf3.adb", "routing/qec_strowger.ads",
    "routing/qec_strowger.adb", "qec_ada.gpr", ".github/workflows/validate.yml",
    ".github/workflows/proof.yml")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(obj):
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"),
                       ensure_ascii=True, allow_nan=False)+"\n").encode("ascii")


def demand(ok, message):
    if not ok:
        raise ValueError(message)


def protocol():
    raw = PROTOCOL.read_bytes()
    blob = hashlib.sha1(b"blob "+str(len(raw)).encode("ascii")+b"\0"+raw).hexdigest()
    demand(blob == PROTOCOL_BLOB, "preregistered protocol identity mismatch")
    return json.loads(raw)


def draw(*parts):
    return hashlib.sha256(":".join(map(str, (SEED, *parts))).encode("ascii")).digest()


def inputs():
    trials = []
    for cls in CLASSES:
        for i in range(PER_CLASS):
            rows = tuple("".join(str(b % 3) for b in draw(cls, i, frame)[:16])
                         for frame in range(8))
            trials.append((f"heldout:{cls}:{i}", cls, rows, None))
    for a, b in itertools.product(range(3), repeat=2):
        row = str(a)+str(b)+"0"*14
        for index, delta in itertools.product(range(22), (1, 2)):
            trials.append((f"exhaustive:{a}{b}:{index}:{delta}", "exhaustive",
                           (row,), (index, delta)))
    return trials


def oracle(row):
    """Independent row-gather finite-field calculation; no native output input."""
    demand(type(row) is str and len(row) == 16 and set(row) <= set("012"),
           "invalid reference input")
    v = [int(c) for c in row]
    a, b, c, d = v[:4]
    w = 1+v[4] % 2
    x, z = v[:8], v[8:]
    sx, sz = [], []
    # HX=[x-1,y-1], HZ=[1-y^-1,x^-1-1]; gather neighboring
    # source columns for each row. Period is exactly two per axis.
    for i, j in itertools.product(range(2), repeat=2):
        k = 2*(2*i+j)
        horizontal = 2*(2*(1-i)+j)
        vertical = 2*(2*i+1-j)
        sx.append((z[horizontal]-z[k]+z[vertical+1]-z[k+1]) % 3)
        sz.append((x[vertical]-x[k]+x[k+1]-x[horizontal+1]) % 3)
    first = next((i for i, value in enumerate(v[:4]) if value == 0), None)
    out = [(a+b)%3, (a-b*c)%3, a, (b-w*d)%3, (c+w*a)%3, d]
    out += sx+sz+[int(i == first) for i in range(4)]+v[:4]
    return "".join(map(str, out))


def line_bytes(rows):
    return "".join(row+"\n" for row in rows).encode("ascii")


def native(mode, rows):
    # Fixed reviewed executable and fixed command names; input is bounded
    # trit/flag data on stdin, never a command-line or shell expression.
    rows = tuple(rows)
    demand(len(rows) <= 20_000, "native batch exceeds bound")
    executable = str(BINARY.resolve(strict=True))
    demand(mode in ("initial", "retry", "gate"), "unsupported native mode")
    width, alphabet = (3, "01") if mode == "gate" else (16, "012")
    demand(all(type(row) is str and len(row) == width
               and set(row) <= set(alphabet) for row in rows), "invalid native tape")
    options = dict(executable=executable, cwd=ROOT, input=line_bytes(rows),
                   capture_output=True, check=True, shell=False, timeout=60)
    if mode == "initial":
        result = subprocess.run(["qec_fault_lab", "initial"], **options)
    elif mode == "retry":
        result = subprocess.run(["qec_fault_lab", "retry"], **options)
    else:
        result = subprocess.run(["qec_fault_lab", "gate"], **options)
    lines = result.stdout.decode("ascii").splitlines()
    demand(len(lines) == len(rows), "native row count mismatch")
    if mode != "gate":
        demand(all(len(s) == 22 and set(s) <= set("012") for s in lines),
               "native result format mismatch")
    return lines


def change(rows, frame, position, delta):
    old = rows[frame]
    rows[frame] = old[:position]+str((int(old[position])+delta)%3)+old[position+1:]


def inject(trial, original):
    """Evaluator-only fault plans. Policy functions receive observed data only."""
    ident, cls, _, explicit = trial
    rows = list(original)
    h = draw(ident, "fault-plan")
    lane = h[0] % 5
    lo, hi = BOUNDS[lane]
    p = lo+h[1] % (hi-lo)
    q = lo+(p-lo+1+h[2] % (hi-lo-1)) % (hi-lo)
    frame, delta = h[3] % len(rows), 1+h[4] % 2
    if cls == "exhaustive":
        p, delta = explicit
        change(rows, 0, p, delta)
    elif cls == "stale":
        # Stale value can equal the current value; count such no-effects.
        old = rows[frame]
        rows[frame] = old[:p]+original[(frame-1)%len(rows)][p]+old[p+1:]
    elif cls == "wrong_index":
        row = list(rows[frame])
        row[p], row[q] = row[q], row[p]
        rows[frame] = "".join(row)
    elif cls == "cancellation":
        change(rows, frame, p, delta)
        change(rows, frame, q, 3-delta)
    elif cls == "periodic":
        for f in range(0, len(rows), 2):
            change(rows, f, p, delta)
    elif cls == "burst":
        for f in (2, 3, 4):
            change(rows, f, p, delta)
    elif cls == "serialization":
        change(rows, frame, 18+h[1]%4, delta)
    elif cls == "drop":
        change(rows, frame, p, 3-delta)
    elif cls in ("single", "duplicate", "persistent", "checkpoint"):
        change(rows, frame, p, delta)
    elif cls != "clean":
        raise ValueError("unknown fault class")
    return tuple(rows)


def weak_streams(expected, observed):
    return tuple(tuple(sum(int(b)-int(a) for a,b in zip(e[lo:hi],o[lo:hi]))%3
                       for e,o in zip(expected,observed))
                 for lo,hi in BOUNDS)


def exact_scan(expected, observed, order):
    # All lanes must be examined, even after the first difference.
    demand(sorted(order) == list(range(5)), "invalid lane order")
    demand(len(expected) == len(observed), "row count mismatch")
    bad = []
    first = None
    for count,lane in enumerate(order, 1):
        lo,hi = BOUNDS[lane]
        if any(e[lo:hi] != o[lo:hi] for e,o in zip(expected,observed)):
            bad.append(lane)
            if first is None:
                first = count
    return {"bad_lanes": sorted(bad), "checks_to_first": first,
            "full_lane_checks": len(order)}


def gate_oracle(initial, checkpoint, retry):
    if initial:
        return "VERIFIED 0 TRUE"
    if not checkpoint:
        return "SUSPECT REFUSED 0 FALSE"
    return ("SUSPECT RECOVERING VERIFIED 1 TRUE" if retry else
            "SUSPECT RECOVERING REFUSED 1 FALSE")


def experiment():
    protocol()
    trials = inputs()
    flat = tuple(row for _,_,rows,_ in trials for row in rows)
    clock = time.perf_counter_ns
    start = clock()
    raw_initial = native("initial", flat)
    initial_ns = clock()-start
    start = clock()
    expected_all = [oracle(row) for row in flat]
    oracle_ns = clock()-start
    demand(raw_initial == expected_all, "clean native/oracle mismatch")
    staged, pending, timing = [], [], []
    offset = 0
    for trial in trials:
        ident, cls, rows, _ = trial
        expected = tuple(expected_all[offset:offset+len(rows)])
        clean = tuple(raw_initial[offset:offset+len(rows)])
        offset += len(rows)
        observed = inject(trial, clean)
        start = clock()
        fixed = exact_scan(expected, observed, list(range(5)))
        fixed_ns = clock()-start
        start = clock()
        weak = weak_streams(expected, observed)
        # One-frame exhaustive lane is padded only for the diagnostic
        # window; it is excluded from primary held-out statistics.
        padded = tuple(s+(0,)*(8-len(s)) for s in weak)
        order, diagnostic = rank_lanes(padded)
        ranked = exact_scan(expected, observed, order)
        ranked_ns = clock()-start
        timing.append({"id":ident,"fixed_scan_ns":fixed_ns,
                       "diagnostic_and_scan_ns":ranked_ns})
        demand(fixed["bad_lanes"] == ranked["bad_lanes"], "policy disagreement")
        checkpoint = line_bytes(rows)
        saved = checkpoint if cls != "checkpoint" else b"2"+checkpoint[1:]
        if cls == "checkpoint" and saved == checkpoint:
            saved = b"1"+checkpoint[1:]
        checkpoint_ok = sha(saved) == sha(checkpoint)
        initial_match = not fixed["bad_lanes"]
        if not initial_match and checkpoint_ok:
            pending.extend(saved.decode("ascii").splitlines())
        staged.append((trial,expected,observed,weak,order,diagnostic,fixed,
                       ranked,checkpoint_ok))
    start = clock()
    raw_retry = native("retry", pending)
    retry_ns = clock()-start
    offset = 0
    records, flags, expected_gates = [], [], []
    for item in staged:
        trial,expected,observed,weak,order,diagnostic,fixed,ranked,ok = item
        ident,cls,rows,_ = trial
        initial_match = not fixed["bad_lanes"]
        retry = None
        if not initial_match and ok:
            retry = tuple(raw_retry[offset:offset+len(rows)])
            offset += len(rows)
            demand(retry == expected, "clean native retry/oracle mismatch")
            if cls == "persistent":
                retry = inject(trial, retry)
        retry_match = retry == expected
        candidate = observed if initial_match else retry
        for _ in ("fixed", "ranked"):
            flags.append("".join(str(int(x)) for x in (initial_match,ok,retry_match)))
            expected_gates.append(gate_oracle(initial_match,ok,retry_match))
        predicted = [i for i,s in enumerate(weak) if any(s)]
        records.append({"id":ident,"class":cls,"inputs":list(rows),
                        "observed":list(observed),"retry":retry,
                        "expected_sha256":sha(line_bytes(expected)),
                        "checkpoint_ok":ok,"weak_residuals":weak,
                        "diagnostic_only":{"suspect_lanes":predicted,
                                           "authorization":False},
                        "diagnostics":diagnostic,"ranked_order":order,
                        "fixed":fixed,"ranked":ranked,
                        "actual_wrong_initial":observed != expected,
                        "candidate_matches":candidate == expected})
    demand(offset == len(raw_retry), "unused native retry output")
    start = clock()
    gates = native("gate", flags)
    gate_ns = clock()-start
    demand(gates == expected_gates, "native transition/oracle mismatch")
    for record,g0,g1 in zip(records,gates[::2],gates[1::2]):
        for key,gate in (("fixed",g0),("ranked",g1)):
            accepted = gate.endswith(" TRUE")
            record[key].update({"transition":gate,
                                "accepted":accepted,
                                "incorrect_acceptance":accepted and not record["candidate_matches"]})
    summary = summarize(records)
    for group in ("heldout", "exhaustive"):
        demand(all(summary[group][key] == 0 for key in
                   ("incorrect_acceptance", "ranked_incorrect_acceptance",
                    "missed_exact", "false_refusal", "policy_disagreement")),
               "exact recovery admission/control failed")
    for cls in ("persistent", "checkpoint"):
        demand(summary["by_class"][cls]["refused"] == PER_CLASS,
               "unrecoverable negative control failed")
    demand(summary["exhaustive"]["detected"] == 396 and
           summary["exhaustive"]["recovered"] == 396, "exhaustive gate failed")
    observations = {"initial_native_ns":initial_ns,"oracle_ns":oracle_ns,
                    "retry_native_ns":retry_ns,"gate_native_ns":gate_ns,
                    "initial_frames":len(flat),"retry_frames":len(pending),
                    "timing_by_trial":timing,
                    "median_fixed_scan_ns":statistics.median(x["fixed_scan_ns"] for x in timing),
                    "median_diagnostic_and_scan_ns":statistics.median(
                        x["diagnostic_and_scan_ns"] for x in timing),
                    "environment":platform.platform()}
    return {"records":records,"summary":summary}, observations


def summarize(records):
    def count(group):
        out = Counter()
        for r in group:
            bad = r["actual_wrong_initial"]
            fixed,ranked = r["fixed"],r["ranked"]
            accepted = fixed["accepted"]
            suspect = bool(r["diagnostic_only"]["suspect_lanes"])
            out["trials"] += 1
            out["wrong_initial"] += bad
            out["detected"] += bool(fixed["bad_lanes"])
            out["missed_exact"] += bad and not fixed["bad_lanes"]
            out["weak_detected"] += suspect and bad
            out["weak_missed"] += bad and not suspect
            out["false_alarms"] += suspect and not bad
            out["recovered"] += bad and accepted
            out["refused"] += not accepted
            out["false_refusal"] += not bad and not accepted
            out["ineffective_fault"] += r["class"] != "clean" and not bad
            out["incorrect_acceptance"] += fixed["incorrect_acceptance"]
            out["ranked_incorrect_acceptance"] += ranked["incorrect_acceptance"]
            out["policy_disagreement"] += (accepted != ranked["accepted"])
            out["fixed_full_checks"] += fixed["full_lane_checks"]
            out["ranked_full_checks"] += ranked["full_lane_checks"]
            if bad:
                out["fixed_first_checks"] += fixed["checks_to_first"]
                out["ranked_first_checks"] += ranked["checks_to_first"]
                out["ranked_improved"] += ranked["checks_to_first"] < fixed["checks_to_first"]
                out["ranked_tied"] += ranked["checks_to_first"] == fixed["checks_to_first"]
                out["ranked_worse"] += ranked["checks_to_first"] > fixed["checks_to_first"]
                out["ranked_top_lane_hit"] += r["ranked_order"][0] in fixed["bad_lanes"]
                out["fixed_top_lane_hit"] += 0 in fixed["bad_lanes"]
            out["significant_trials"] += any(x["significant"] for x in r["diagnostics"])
        for metric in ("fixed_first_checks", "ranked_first_checks",
                       "ranked_top_lane_hit", "fixed_top_lane_hit",
                       "ranked_improved", "ranked_tied", "ranked_worse"):
            out.setdefault(metric, 0)
        return dict(out)
    held = [r for r in records if r["class"] != "exhaustive"]
    result = {"heldout":count(held),"exhaustive":count(
        [r for r in records if r["class"] == "exhaustive"]),
              "by_class":{c:count([r for r in held if r["class"] == c]) for c in CLASSES}}
    h = result["heldout"]
    result["primary_criterion_met"] = (
        h["ranked_first_checks"] < h["fixed_first_checks"]
        and h["policy_disagreement"] == h["incorrect_acceptance"]
        == h["ranked_incorrect_acceptance"] == 0)
    return result


def source_identity():
    subprocess.run(["git","diff","--quiet","HEAD","--"],cwd=ROOT,
                   shell=False,check=True,timeout=15)
    commit = subprocess.run(["git","rev-parse","HEAD"],cwd=ROOT,
                            capture_output=True,check=True,shell=False,
                            timeout=15).stdout.decode().strip()
    tree = subprocess.run(["git","rev-parse","HEAD^{tree}"],cwd=ROOT,
                          capture_output=True,check=True,shell=False,
                          timeout=15).stdout.decode().strip()
    demand(all(re.fullmatch(r"[0-9a-f]{40}", x) for x in (commit,tree)),
           "invalid Git source identity")
    return {"commit":commit,"tree":tree,"binary_sha256":sha(BINARY.read_bytes()),
            "files":{p:sha((ROOT/p).read_bytes()) for p in SOURCE_PATHS}}


def publish_many(outputs):
    """Stage all outputs, link without overwrite, roll back on link failure.

    Destinations are caller-controlled directories. The receipt is linked last
    when observations are requested. This is not a crash-atomic transaction
    across arbitrary file paths.
    """
    prepared = []
    seen = set()
    for path, raw in outputs:
        demand(len(raw) <= MAX_RECEIPT, "receipt exceeds size bound")
        path = Path(path)
        path = path.parent.resolve(strict=True) / path.name
        demand(path not in seen, "duplicate evidence destination")
        seen.add(path)
        if os.path.lexists(path):
            raise FileExistsError(str(path))
        prepared.append((path, raw))

    with ExitStack() as stack:
        staged = []
        for path, raw in prepared:
            stream = stack.enter_context(tempfile.NamedTemporaryFile(dir=path.parent))
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
            staged.append((Path(stream.name), path))
        linked = []
        try:
            for name, path in staged:
                os.link(name, path)
                linked.append((name, path))
        except BaseException:
            for name, path in reversed(linked):
                # Do not remove a destination replaced by another writer.
                if os.path.lexists(path) and os.path.samestat(name.stat(), path.lstat()):
                    path.unlink()
            raise


def publish(path, raw):
    publish_many([(path, raw)])


def receipt():
    source = source_identity()
    deterministic, observations = experiment()
    demand(source == source_identity(), "source or binary changed during experiment")
    body = {"schema":"qec-ada.qada201.receipt.v1",
            "source":source,"protocol_sha256":sha(PROTOCOL.read_bytes()),
            "deterministic":deterministic}
    return {**body,"receipt_sha256":sha(canonical(body))}, observations


def verify(path):
    # No trust in the recorded result or a self-consistent rehash.
    with Path(path).open("rb") as stream:
        raw = stream.read(MAX_RECEIPT+1)
    demand(len(raw) <= MAX_RECEIPT, "receipt exceeds size bound")
    current,_ = receipt()
    demand(raw == canonical(current), "semantic receipt replay mismatch")
    return current


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("create","verify"))
    p.add_argument("path",type=Path)
    p.add_argument("--observations",type=Path)
    a = p.parse_args()
    if a.action == "verify" and a.observations is not None:
        p.error("timing observations are not certified by semantic replay")
    try:
        if a.action == "create":
            result,observations = receipt()
            outputs = []
            if a.observations is not None:
                outputs.append((a.observations, canonical({
                    "schema":"qec-ada.qada201.observations.v1",
                    "receipt_sha256":result["receipt_sha256"],
                    "observations":observations})))
            outputs.append((a.path, canonical(result)))
            publish_many(outputs)
        else:
            result = verify(a.path)
        print(json.dumps(result["deterministic"]["summary"],sort_keys=True))
        print("PASS QADA-201 bounded semantic evidence",result["receipt_sha256"])
    except (OSError,ValueError,subprocess.SubprocessError) as exc:
        p.exit(1,f"FAIL QADA-201: {exc}\n")


if __name__ == "__main__":
    main()
