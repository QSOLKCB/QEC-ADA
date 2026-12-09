# SPDX-License-Identifier: MPL-2.0
"""Replay frozen QADA-605 outcomes and qualify shared spectral representation."""
import argparse
import cmath
import json
import math
from pathlib import Path
import sys

from dec import coincidence as c
from dec import spectral_invariant as s
from scripts import qada605_experiment as prior

OWNER = Path(__file__).resolve().parents[1] / "fixtures/qada605_owner_outcomes.json"
LIMIT = 16777216
TOLERANCE = 1e-7
POOLED_FIELDS = ("period", "column_pairs", "column_equal", "pooled_ic", "friedman",
                 "repeat_divisible", "kasiski")


def direct_power(values):
    """Independent indicator DFT, sparse positions, complex exponential."""
    n = len(values)
    categories = sorted({v for v in values if v is not None})
    groups = [tuple(i for i, v in enumerate(values) if v == a) for a in categories]
    mask = tuple(i for i, v in enumerate(values) if v is not None)
    power, mask_power = [], []
    for k in range(n):
        roots = [cmath.exp(-2j*math.pi*k*i/n) for i in range(n)]
        power.append(sum(abs(sum(roots[i] for i in positions))**2 for positions in groups))
        mask_power.append(abs(sum(roots[i] for i in mask))**2)
    return power, mask_power


def compare_power(values, state):
    actual = (s.power(state["cyclic_equal"]), s.power(state["cyclic_support"]))
    expected = direct_power(values)
    n = len(values)
    for a, b in zip(actual, expected):
        c.require(len(a) == len(b) and all(abs(x-y) <= TOLERANCE for x,y in zip(a,b)),
                  "independent Fourier mismatch")
        c.require(all(x >= -TOLERANCE for x in a), "negative spectral power")
        if n:
            c.require(abs(math.fsum(a)-n*state["observed"]) <= TOLERANCE,
                      "Parseval mismatch")
            c.require(all(abs(a[k]-a[-k % n]) <= TOLERANCE for k in range(n)),
                      "spectral symmetry mismatch")
    return {"bins_per_view": n, "views": 2, "absolute_tolerance": "1e-7",
            "direct_dft": "PASS", "parseval": "PASS", "symmetry": "PASS"}


def compare_pooled(state, scan):
    for key in ("global_pairs", "global_equal", "global_ic", "repeat_pairs", "observed"):
        c.require(state[key] == scan[key], "global count mismatch: " + key)
    c.require(len(state["periods"]) == len(scan["rows"]), "period coverage")
    for a,b in zip(state["periods"], scan["rows"]):
        c.require(all(a[k] == b[k] for k in POOLED_FIELDS), "pooled diagnostic mismatch")


def experiment():
    owner = json.loads(OWNER.read_text())
    regenerated = prior.experiment()
    c.require(regenerated["counts"] == owner["counts"], "QADA-605 outcome regression")
    rows = []
    total_bins = 0
    for row in regenerated["rows"]:
        diagnostic = row["diagnostic"]
        inp = diagnostic["input"]
        values, q = tuple(inp["slots"]), inp["alphabet"]
        record = s.diagnose(values, q)
        state = record["representation"]
        compare_pooled(state, diagnostic["scan"])
        numeric = compare_power(values, state)
        total_bins += numeric["bins_per_view"] * numeric["views"]
        rows.append({"cohort": row["cohort"], "family": row["family"], "replicate": row["replicate"],
                     "prior_diagnostic_sha256": diagnostic["receipt_sha256"],
                     "prior_outcomes": row["outcomes"], "spectral": record, "numeric": numeric})
    c.require(len(rows) == 60, "prior corpus coverage")
    prior_sha = c.digest(c.canonical(regenerated))
    payload = {"schema": "qada606.qualification.v1", "owner_transcript": owner,
               "regenerated_qada605": regenerated, "regenerated_qada605_file_sha256": prior_sha,
               "owner_file_digest_matches": prior_sha == owner["experiment_file_sha256"],
               "owner_counts_match": True, "rows": rows, "numeric_bins_compared": total_bins,
               "scope": "shared-observation-invariant", "decoder_promotion": False,
               "formal_proof": "NOT_RUN"}
    return {**payload, "receipt_sha256": c.digest(c.canonical(payload))}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--output", type=Path)
    mode.add_argument("--verify", type=Path)
    args = p.parse_args()
    try:
        raw = c.canonical(experiment())
        if len(raw) > LIMIT:
            raise ValueError("qualification receipt bound")
        if args.verify is not None:
            with args.verify.open("rb") as stream:
                if raw != stream.read(LIMIT+1):
                    raise ValueError("qualification replay mismatch")
        else:
            with args.output.open("xb") as stream:
                stream.write(raw)
    except (OSError, ValueError) as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
