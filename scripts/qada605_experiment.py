# SPDX-License-Identifier: MPL-2.0
"""Frozen synthetic corpus and evaluator-only generator labels."""
import argparse
from collections import Counter
from pathlib import Path
import random
import sys

from dec import coincidence as engine

# Entire generator families are separated; no tuning using any outcome.
FAMILIES = (
    ("development", "uniform4", 4, "uniform", None, 120, False),
    ("development", "biased4", 4, "biased", None, 120, False),
    ("development", "markov4", 4, "markov", None, 120, False),
    ("development", "periodic7", 4, "periodic", 7, 120, False),
    ("holdout", "uniform16", 16, "uniform", None, 168, False),
    ("holdout", "biased16", 16, "biased", None, 168, False),
    ("holdout", "markov16", 16, "markov", None, 168, False),
    ("holdout", "regime16", 16, "regime", None, 168, False),
    ("holdout", "periodic11", 16, "periodic", 11, 168, False),
    ("holdout", "masked12", 16, "periodic", 12, 168, True),
    ("holdout", "sparse256", 256, "periodic", 13, 168, True),
)
REPLICATES = 4
LIMIT = 8388608


def generate(family, index, replicate):
    cohort, name, q, kind, period, n, masked = family
    seed = 605000 + index*100 + replicate
    rng = random.Random(seed)
    values = []
    template = None
    if period is not None:
        # Unique marker at position zero ensures fundamental period exactly period.
        template = [q-1] + [rng.randrange(q-1) for _ in range(period-1)]
    for i in range(n):
        if kind == "uniform":
            v = rng.randrange(q)
        elif kind == "biased":
            v = 0 if rng.randrange(4) != 0 else rng.randrange(q)
        elif kind == "markov":
            v = values[-1] if values and rng.randrange(4) != 0 else rng.randrange(q)
        elif kind == "regime":
            v = (0 if i < n//2 else q-1) if rng.randrange(4) != 0 else rng.randrange(q)
        elif kind == "periodic":
            v = rng.randrange(q) if rng.randrange(8) == 0 else template[i % period]
        else:
            raise ValueError("unknown generator")
        values.append(v)
    if masked:
        values = [None if rng.randrange(5) == 0 else v for v in values]
    return tuple(values), {"seed": seed, "template": template, "fundamental_period": period}


def classify(decision, period):
    status = decision["status"]
    if status == "INSUFFICIENT":
        return "INSUFFICIENT"
    if status == "NO_DETECTION":
        return "TRUE_NEGATIVE" if period is None else "MISSED"
    if period is None:
        return "FALSE_ALARM"
    if status == "AMBIGUOUS":
        return "AMBIGUOUS"
    candidate = decision["candidate"]
    if candidate == period:
        return "CORRECT"
    if candidate % period == 0 or period % candidate == 0:
        return "HARMONIC_ERROR"
    return "WRONG_PERIOD"


def experiment():
    rows = []
    aggregates = {}
    for index, family in enumerate(FAMILIES):
        cohort, name, q, kind, period, _, _ = family
        for replicate in range(REPLICATES):
            values, truth = generate(family, index, replicate)
            cases = [(name, values, period, truth)]
            if period is not None:
                shuffled = engine.permutation(values, random.Random(truth["seed"] ^ 0x605))
                cases.append((name + "-matched-shuffle", shuffled, None,
                              {"seed": truth["seed"] ^ 0x605, "template": None,
                               "fundamental_period": None, "parent_seed": truth["seed"]}))
            for label, stream, target, metadata in cases:
                diagnostic = engine.diagnose(stream, q)
                outcomes = {m: classify(diagnostic["decisions"][m], target) for m in engine.METHODS}
                rows.append({"cohort": cohort, "family": label, "replicate": replicate,
                             "truth": metadata, "diagnostic": diagnostic, "outcomes": outcomes})
                by_family = aggregates.setdefault(cohort, {}).setdefault(label, {})
                for m, outcome in outcomes.items():
                    by_family.setdefault(m, Counter())[outcome] += 1
    payload = {"schema": "qada605.experiment.v1", "replicates": REPLICATES,
               "rows": rows, "counts": aggregates, "scope": "synthetic-generator-discrimination",
               "decoder_promotion": False}
    return {**payload, "receipt_sha256": engine.digest(engine.canonical(payload))}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--output", type=Path)
    mode.add_argument("--verify", type=Path)
    args = p.parse_args()
    raw = engine.canonical(experiment())
    if args.verify is not None:
        with args.verify.open("rb") as stream:
            expected = stream.read(LIMIT + 1)
        if raw != expected:
            print("REFUSED: experiment replay mismatch", file=sys.stderr)
            return 1
    else:
        with args.output.open("xb") as stream:
            stream.write(raw)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
