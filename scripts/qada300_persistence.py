#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""QADA-300: bounded exact recurrence diagnostics; no recovery authority."""
from __future__ import annotations

import argparse
from collections import defaultdict
from fractions import Fraction
from functools import lru_cache
import hashlib
from itertools import combinations, product
import json
import os
from pathlib import Path
import tempfile

ROOT = Path(__file__).resolve().parents[1]
BASELINE = "2186e43ba9f320b73ea00bfb7bbf96da5800a952"
N = 12
PERIODS = tuple(range(2, 7))
METHODS = ("kasiski", "friedman", "folded_energy")
LANES = ("iid", "markov", "periodic", "burst", "constant", "out_of_menu")
PER_LANE = 200
MAX_RECEIPT = 8_000_000
SOURCES = ("scripts/qada300_persistence.py", "tests/test_qada300.py",
           "research/QADA300_PROTOCOL.md")


def validate(tape):
    if type(tape) is not str or len(tape) != N or set(tape) - {"0", "1"}:
        raise ValueError("expected exactly 12 binary symbols")


def statistics(tape):
    validate(tape)
    bits = tuple(map(int, tape))
    distances = [j-i for i, j in combinations(range(N-2), 2)
                 if j-i >= 3 and tape[i:i+3] == tape[j:j+3]]
    output = [[], [], []]
    for p in PERIODS:
        groups = [bits[r::p] for r in range(p)]
        counts = [(len(g), sum(g)) for g in groups]
        pairs = sum(n*(n-1)//2 for n, _ in counts)
        same = sum(k*(k-1)//2 + (n-k)*(n-k-1)//2 for n, k in counts)
        output[0].append(Fraction(sum(d % p == 0 for d in distances),
                                  len(distances) or 1))
        output[1].append(Fraction(same, pairs))
        output[2].append(sum((Fraction(k*k, n) for n, k in counts),
                             Fraction(0)) - Fraction(sum(bits)**2, N))
    return tuple(tuple(row) for row in output)


def markov_key(tape):
    validate(tape)
    counts = [0, 0, 0, 0]
    for a, b in zip(tape, tape[1:]):
        counts[2*int(a)+int(b)] += 1
    return (tape[0], *counts)


@lru_cache(maxsize=1)
def null_tables():
    composition, markov, observations = defaultdict(list), defaultdict(list), {}
    for symbols in product("01", repeat=N):
        tape = "".join(symbols)
        scores = statistics(tape)
        maxima = tuple(max(row) for row in scores)
        observations[tape] = (scores, maxima)
        composition[tape.count("1")].append(maxima)
        markov[markov_key(tape)].append(maxima)
    return composition, markov, observations


def diagnose(tape):
    validate(tape)
    composition, markov, observations = null_tables()
    scores, maxima = observations[tape]
    result = {}
    for name, group in (("composition", composition[tape.count("1")]),
                        ("markov", markov[markov_key(tape)])):
        methods = {}
        for i, method in enumerate(METHODS):
            count = sum(row[i] >= maxima[i] for row in group)
            methods[method] = {
                "scores": [[s.numerator, s.denominator] for s in scores[i]],
                "periods": [p for p, s in zip(PERIODS, scores[i])
                            if s == maxima[i]],
                "tail": count, "size": len(group),
                "flag": count*60 <= len(group),
            }
        result[name] = methods
    return result


def tape_for(lane, index):
    if lane not in LANES or type(index) is not int or not 0 <= index < PER_LANE:
        raise ValueError("invalid cohort identity")
    raw = hashlib.sha256(f"qada300-v1:{lane}:{index}".encode("ascii")).digest()
    truth = None
    if lane == "iid":
        bits = [b % 2 for b in raw[:N]]
    elif lane == "markov":
        bits = [raw[0] % 2]
        for b in raw[1:N]:
            bits.append(bits[-1] ^ int(b < 32))
    elif lane in ("periodic", "out_of_menu"):
        truth = 2 + index % 5 if lane == "periodic" else 7
        phase = raw[0] % truth
        bits = [int(i % truth == phase) for i in range(N)]
    elif lane == "burst":
        start = raw[0] % (N-2)
        bits = [int(start <= i < start+3) for i in range(N)]
    else:
        bits = [index % 2] * N
    return "".join(map(str, bits)), truth


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"),
                       ensure_ascii=True, allow_nan=False) + "\n").encode("ascii")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def experiment():
    rows, summary = [], {}
    for lane in LANES:
        totals = {null: {"tapes": 0, "flags": 0, "flagged_truth_covered": 0,
                         "flagged_singleton_correct": 0, "flagged_ambiguous": 0}
                  for null in ("composition", "markov")}
        for index in range(PER_LANE):
            tape, truth = tape_for(lane, index)
            diagnostic = diagnose(tape)
            rows.append({"lane": lane, "index": index, "tape": tape,
                         "evaluator_period": truth, "diagnostic": diagnostic})
            for null, methods in diagnostic.items():
                total = totals[null]
                total["tapes"] += 1
                candidates = {p for item in methods.values() if item["flag"]
                              for p in item["periods"]}
                total["flags"] += bool(candidates)
                total["flagged_truth_covered"] += (truth in PERIODS
                                                  and truth in candidates)
                total["flagged_singleton_correct"] += (truth in PERIODS
                                                      and candidates == {truth})
                total["flagged_ambiguous"] += len(candidates) > 1
        summary[lane] = totals
    return {"schema": "qada300-v1", "baseline": BASELINE,
            "source_sha256": {p: sha((ROOT/p).read_bytes()) for p in SOURCES},
            "summary": summary, "rows": rows,
            "rows_sha256": sha(canonical(rows))}


def receipt():
    return canonical(experiment())


def create(path):
    data = receipt()
    if len(data) > MAX_RECEIPT:
        raise ValueError("receipt exceeds bound")
    # Atomic, no-clobber publication on the same filesystem.
    fd, name = tempfile.mkstemp(prefix=".qada300-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.link(name, path)
    finally:
        os.unlink(name)
    return sha(data)


def verify(path):
    with path.open("rb") as stream:
        data = stream.read(MAX_RECEIPT+1)
    if len(data) > MAX_RECEIPT or data != receipt():
        raise ValueError("receipt differs from complete semantic replay")
    return sha(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("create", "verify"):
        commands.add_parser(name).add_argument("path", type=Path)
    commands.add_parser("inspect").add_argument("tape")
    args = parser.parse_args()
    try:
        if args.command == "inspect":
            print(canonical(diagnose(args.tape)).decode("ascii"), end="")
        elif args.command == "create":
            print(create(args.path))
        else:
            print(verify(args.path))
    except (ValueError, OSError) as exc:
        parser.exit(1, f"QADA-300: {exc}\n")


if __name__ == "__main__":
    main()
