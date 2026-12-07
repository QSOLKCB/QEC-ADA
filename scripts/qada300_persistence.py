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
import platform
import re
import subprocess
import sys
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

# Bind the executing module, not merely a later reading of its filename.
# Comparing the compiled module also detects stale bytecode on import.
_LOADED_BYTES = Path(__file__).read_bytes()
_LOADED_CODE = sys._getframe().f_code
if compile(_LOADED_BYTES, _LOADED_CODE.co_filename, "exec",
           dont_inherit=True, optimize=sys.flags.optimize) != _LOADED_CODE:
    raise RuntimeError("QADA-300 executing code differs from source snapshot")
_LOADED_SHA256 = hashlib.sha256(_LOADED_BYTES).hexdigest()
del _LOADED_BYTES, _LOADED_CODE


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


def git(*args):
    # Only fixed Git operations and internally validated object IDs/paths.
    try:
        return subprocess.run(
            ["git", "--no-replace-objects", "-C", str(ROOT), *args],
            check=True, capture_output=True, timeout=10, shell=False,
        ).stdout
    except (OSError, subprocess.SubprocessError) as exc:
        raise ValueError("cannot establish Git source provenance") from exc


def git_id(revision):
    value = git("rev-parse", "--verify", revision).decode("ascii").strip()
    if not re.fullmatch(r"[0-9a-f]{40}", value):
        raise ValueError("expected SHA-1 Git object identity")
    return value


def source_snapshot():
    commit = git_id("HEAD")
    tree = git_id(commit + "^{tree}")
    hashes = {}
    for path in SOURCES:
        raw = (ROOT/path).read_bytes()
        if raw != git("cat-file", "blob", commit + ":" + path):
            raise ValueError("source differs from committed snapshot: " + path)
        hashes[path] = sha(raw)
    if hashes[SOURCES[0]] != _LOADED_SHA256:
        raise ValueError("loaded module differs from committed source")
    if git_id("HEAD") != commit:
        raise ValueError("Git HEAD changed during source snapshot")
    return {"commit": commit, "tree": tree, "source_sha256": hashes}


def require_snapshot(snapshot):
    if source_snapshot() != snapshot:
        raise ValueError("source snapshot changed during experiment")


def execution_provenance(snapshot):
    return {
        "commit": snapshot["commit"], "tree": snapshot["tree"],
        "environment": {"python_implementation": platform.python_implementation(),
                        "python_version": platform.python_version(),
                        "platform": platform.platform()},
        "test_status": "NOT_RUN_BY_RECEIPT",
        "proof_status": "NOT_APPLICABLE_STDLIB_EXPERIMENT",
    }


def validate_provenance(value, snapshot):
    if (type(value) is not dict
            or set(value) != {"commit", "tree", "environment", "test_status",
                              "proof_status"}
            or value["commit"] != snapshot["commit"]
            or value["tree"] != snapshot["tree"]
            or value["test_status"] != "NOT_RUN_BY_RECEIPT"
            or value["proof_status"] != "NOT_APPLICABLE_STDLIB_EXPERIMENT"):
        raise ValueError("invalid or mismatched execution provenance")
    env = value["environment"]
    if (type(env) is not dict
            or set(env) != {"python_implementation", "python_version", "platform"}
            or any(type(v) is not str or not 0 < len(v) <= 512 for v in env.values())):
        raise ValueError("invalid recorded environment")


def experiment(snapshot=None):
    if snapshot is None:
        snapshot = source_snapshot()
    else:
        require_snapshot(snapshot)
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
    require_snapshot(snapshot)
    inputs = [[r["lane"], r["index"], r["tape"], r["evaluator_period"]]
              for r in rows]
    return {"schema": "qada300-v2", "baseline": BASELINE,
            "algorithm": "qada300-v1",
            "workload": {"frames": N, "periods": list(PERIODS),
                         "methods": list(METHODS), "lanes": list(LANES),
                         "per_lane": PER_LANE, "null_tapes": 2**N},
            "source_sha256": snapshot["source_sha256"],
            "inputs_sha256": sha(canonical(inputs)),
            "summary": summary, "rows": rows,
            "rows_sha256": sha(canonical(rows))}


def receipt(snapshot=None):
    if snapshot is None:
        snapshot = source_snapshot()
    result = experiment(snapshot)
    result["provenance"] = execution_provenance(snapshot)
    require_snapshot(snapshot)
    return canonical(result)


def cleanup_temp(name):
    try:
        os.unlink(name)
    except OSError as exc:
        # Best-effort cleanup must not obscure the publication outcome.
        print(f"QADA-300: warning: temporary cleanup failed: {name}: {exc}",
              file=sys.stderr)


def create(path):
    snapshot = source_snapshot()
    data = receipt(snapshot)
    if len(data) > MAX_RECEIPT:
        raise ValueError("receipt exceeds bound")
    # Directory synchronization is required for successful durable publication.
    # Unsupported directory opens fail before creating the destination.
    directory = os.open(path.parent, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
    try:
        fd, name = tempfile.mkstemp(prefix=".qada300-", dir=path.parent)
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            require_snapshot(snapshot)
            os.link(name, path)
            try:
                os.fsync(directory)
            except OSError as exc:
                # Link already exists: do not roll back or imply no publication.
                raise OSError("receipt published; directory durability unconfirmed: "
                              + str(path)) from exc
        finally:
            cleanup_temp(name)
    finally:
        os.close(directory)
    return sha(data)


def verify(path):
    with path.open("rb") as stream:
        data = stream.read(MAX_RECEIPT+1)
    if len(data) > MAX_RECEIPT:
        raise ValueError("receipt exceeds bound")
    try:
        recorded = json.loads(data)
    except (ValueError, RecursionError) as exc:
        raise ValueError("invalid receipt JSON") from exc
    if type(recorded) is not dict:
        raise ValueError("invalid receipt object")
    snapshot = source_snapshot()
    provenance = recorded.get("provenance")
    validate_provenance(provenance, snapshot)
    expected = experiment(snapshot)
    # Historical environment is descriptive metadata, not replay-authenticated.
    # The exact checked-out commit/tree and source bytes are still mandatory.
    expected["provenance"] = provenance
    require_snapshot(snapshot)
    if canonical(expected) != data:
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
