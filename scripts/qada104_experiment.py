#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Source-bound matched ideal and separately labelled phenomenological trials."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import phase1i_css_pauli as css
import phase1i_experiment as old
import phase1e_reference as ref
import qada104_decoder as joint

ROOT = Path(__file__).resolve().parents[1]
BINARY = ROOT / "build/bin" / ("qec_binary_cli.exe" if os.name == "nt" else "qec_binary_cli")
SCHEMA = "qec-ada.qada104.correlated.v2"
OUTCOMES = ("STABILIZER_EQUIVALENT_SUCCESS", "NONTRIVIAL_LOGICAL", "DETECTED_UNRESOLVED")
PROTOCOL = {
    "matched_seed": old.SEED, "rates": list(old.RATES), "trials": old.TRIALS,
    "primary": "heldout publisher at 800 bps; net paired recovery gain >= 4 of 56 and no increase in confirmed logical count",
    "criterion": {"net_recovery_gain": 4, "max_logical_increase": 0},
    "candidate": "canonical affine and repaired BP cross-product; four deterministic stabilizer sweeps; joint support then integer tie-break",
    "exact_limit": joint.EXACT_LIMIT, "sweeps": joint.SWEEPS,
    "noisy_lane": "static data error, 3 independent readout rounds, 500 bps per check, majority; not circuit-level",
    "correlated_lane": "disjoint adjacent index pairs, 800 bps per pair, same uniform Pauli on both; not physical geometry",
    "unsolved_candidate_outcome": "DETECTED_UNRESOLVED_without_placeholder_classification",
    "historical_cohort_previously_observed": True,
    "raw_matrices_redistributed": False,
}


def bits(mask, n):
    return "".join(str((mask >> j) & 1) for j in range(n))


def native(model, x, z):
    # The built native classifier is the only executable. All variable
    # arguments are bounded decimal dimensions or binary vector data,
    # never paths, options, executable names, or shell fragments.
    n = model.n
    if (type(n) is not int or not 1 <= n <= 128
            or not 1 <= len(model.xrows) <= 128
            or not 1 <= len(model.zrows) <= 128):
        raise ValueError("native CSS dimensions outside bounds")
    masks_to_encode = (x, z, *model.xrows, *model.zrows)
    if any(type(v) is not int or not 0 <= v < (1 << n)
           for v in masks_to_encode):
        raise ValueError("native CSS mask outside bounds")
    p = subprocess.run(
        ["qec_binary_cli", str(n), str(len(model.xrows)), str(len(model.zrows)),
         *(bits(v, n) for v in masks_to_encode)],
        executable=str(BINARY), cwd=ROOT, shell=False,
        capture_output=True, text=True, timeout=30, check=False)
    if p.returncode or p.stderr or p.stdout.strip() not in OUTCOMES:
        raise ValueError("native GF(2) classification failed: " + p.stderr)
    outcome = p.stdout.strip()
    if any(css.syndrome(model.zrows, x)) or any(css.syndrome(model.xrows, z)):
        expected = OUTCOMES[2]
    elif css.in_span(x, model.xbasis) and css.in_span(z, model.zbasis):
        expected = OUTCOMES[0]
    else:
        expected = OUTCOMES[1]
    if outcome != expected:
        raise ValueError("native/Python residual classification disagreement")
    return outcome


def masks(tape):
    return (sum(1 << (j-1) for j,k in tape if k in "XY"),
            sum(1 << (j-1) for j,k in tape if k in "YZ"))


def evaluate(model, tape, sz, sx):
    candidate = joint.decode(model, sz, sx)
    # An inconsistent readout has no feasible correction. The returned
    # zero masks are placeholders, not evidence of successful decoding.
    if not candidate["solved"]:
        outcome = OUTCOMES[2]
    else:
        x, z = masks(tape)
        outcome = native(model, x ^ candidate["x"], z ^ candidate["z"])
    return {"measured_z": list(sz), "measured_x": list(sx), "candidate": candidate,
            "outcome": outcome}


def noisy(target, code, rate, trial, side):
    rounds = [[v ^ int(ref.digest_int("qada104-readout-v1", code, rate, trial,
                                     side, r, j) % 10000 < 500)
               for j,v in enumerate(target)] for r in range(3)]
    return rounds, tuple(int(sum(col) >= 2) for col in zip(*rounds))


def correlated(code, trial, n):
    tape = []
    for j in range(1, n, 2):
        if ref.digest_int("qada104-index-pairs-v1", code, trial, j, "flip") % 10000 < 800:
            k = "XYZ"[ref.digest_int("qada104-index-pairs-v1", code, trial, j, "kind") % 3]
            tape.extend([(j,k),(j+1,k)])
    # Odd last site is independently sampled with the same marginal.
    if n % 2 and ref.digest_int("qada104-index-pairs-v1", code, trial, n, "flip") % 10000 < 800:
        tape.append((n,"XYZ"[ref.digest_int("qada104-index-pairs-v1", code, trial, n, "kind") % 3]))
    return tape


def summarize(rows):
    summary = {}
    for lane in ("ideal_matched", "static_readout", "index_pair_noise"):
        for rate in old.RATES if lane != "index_pair_noise" else (800,):
            for split in ("source_baseline", "heldout"):
                group = [r for r in rows if (r["lane"],r["noise_bps"],r["split"]) == (lane,rate,split)]
                counts = {k: sum(r["new"]["outcome"] == k for r in group) for k in OUTCOMES}
                entry = {"trials": len(group), "new": counts}
                if lane == "ideal_matched":
                    entry["baseline"] = {k: sum(r["baseline"] == k for r in group) for k in OUTCOMES}
                    entry["gained"] = sum(r["baseline"] != OUTCOMES[0] and r["new"]["outcome"] == OUTCOMES[0] for r in group)
                    entry["lost"] = sum(r["baseline"] == OUTCOMES[0] and r["new"]["outcome"] != OUTCOMES[0] for r in group)
                summary[f"{lane}:{rate}:{split}"] = entry
    p = summary["ideal_matched:800:heldout"]
    if p["trials"] != 56:
        raise ValueError("incomplete primary cohort")
    summary["criterion_met"] = (p["gained"]-p["lost"] >= 4 and
        p["new"][OUTCOMES[1]] <= p["baseline"][OUTCOMES[1]])
    return summary


def make(donors, baseline):
    records, models = old.sources(donors)
    trials, rows = [], []
    for i,(record,model) in enumerate(zip(records,models)):
        code, split = record["code_id"], record["split"]
        for rate in old.RATES:
            for trial in range(old.TRIALS):
                tape = css.pauli_tape(old.SEED, code, rate, trial, model.n)
                original = css.run_case(model, tape, old.ROUNDS)
                trials.append({"source_index": i, "code_id": code, "noise_bps": rate,
                               "trial": trial, "result": original})
                sz,sx = original["measured_syndrome_z"],original["measured_syndrome_x"]
                x,z = masks(tape)
                bx = sum(1 << (v-1) for v in original["x_decoder"]["correction_sites"])
                bz = sum(1 << (v-1) for v in original["z_decoder"]["correction_sites"])
                if native(model, x^bx, z^bz) != original["outcome"]:
                    raise ValueError("baseline native classification mismatch")
                common = {"code_id": code, "split": split, "noise_bps": rate, "trial": trial}
                rows.append({**common, "lane": "ideal_matched", "tape": tape,
                             "baseline": original["outcome"], "new": evaluate(model,tape,sz,sx)})
                rz,mz = noisy(sz,code,rate,trial,"z")
                rx,mx = noisy(sx,code,rate,trial,"x")
                rows.append({**common, "lane": "static_readout", "tape": tape,
                             "readout_z": rz, "readout_x": rx,
                             "new": evaluate(model,tape,mz,mx)})
                if rate == 800:
                    paired = correlated(code,trial,model.n)
                    px,pz = masks(paired)
                    rows.append({**common, "lane": "index_pair_noise", "tape": paired,
                                 "new": evaluate(model,paired,css.syndrome(model.zrows,px),
                                                 css.syndrome(model.xrows,pz))})
    unsigned = {"schema": old.SCHEMA, "protocol": old.protocol(), "sources": records,
                "pauli_trials": trials, "evaluation": old.evaluate(records,trials),
                "original_phase1h_receipt_sha256": "d81f1bff2e29fa846e972320d6aca6a2d62ac65655ac8fbaf013e87d9023315a",
                "claim_boundary": old.BOUNDARY}
    original = {**unsigned,"sha256": old.digest(old.canonical(unsigned))}
    if old.canonical(original)+b"\n" != baseline:
        raise ValueError("frozen Phase 1I baseline replay differs")
    if len(rows) != 504:
        raise ValueError("incomplete lane inventory")
    data = {"schema": SCHEMA, "protocol": PROTOCOL, "baseline_sha256": original["sha256"],
            "source_manifest_sha256": old.protocol()["source_manifest_sha256"],
            "rows": rows, "summary": summarize(rows)}
    return old.canonical({**data,"sha256": old.digest(old.canonical(data))})+b"\n"


def publish_receipt(path: Path, raw: bytes) -> None:
    """Publish complete bytes atomically without replacing existing evidence.

    A same-directory temporary file is flushed and fsynced before linking.
    The final hard link is atomic and fails if the destination already
    exists (including symlinks). No check-then-replace race or partial
    final file. Filesystems without hard-link support fail closed.
    """
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
                mode="wb", prefix=".qada104-", suffix=".tmp",
                dir=path.parent, delete=False) as handle:
            temporary = Path(handle.name)
            if handle.write(raw) != len(raw):
                raise OSError("incomplete QADA-104 receipt write")
            handle.flush()
            os.fsync(handle.fileno())
        os.link(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("create","verify"))
    p.add_argument("path",type=Path)
    p.add_argument("--baseline",type=Path,required=True)
    p.add_argument("--simula",type=Path,required=True)
    p.add_argument("--explicit",type=Path,required=True)
    a = p.parse_args()
    try:
        if not BINARY.is_file():
            raise ValueError("native classifier not built")
        if a.baseline.stat().st_size > old.LIMIT_BYTES:
            raise ValueError("baseline too large")
        raw = make({"simula":a.simula,"explicit":a.explicit},a.baseline.read_bytes())
        if a.action == "create":
            publish_receipt(a.path, raw)
        else:
            if a.path.stat().st_size != len(raw) or a.path.read_bytes() != raw:
                raise ValueError("QADA-104 full semantic replay mismatch")
        print(json.dumps(json.loads(raw)["summary"],sort_keys=True))
        print("PASS QADA-104 semantic replay" if a.action == "verify" else "PASS QADA-104 candidate execution")
        return 0
    except (OSError,ValueError,ArithmeticError,subprocess.SubprocessError) as e:
        print("FAIL QADA-104:",e,file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
