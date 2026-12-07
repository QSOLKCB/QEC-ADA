#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""QADA-301: exact GF(3) compensator laboratory, not correction authority."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import itertools
import json
import os
from pathlib import Path
import secrets
import sys

import qada300_persistence as evidence

ROOT = Path(__file__).resolve().parents[1]
BASELINE = "4e3e4aafda5e3b8ae0b5ae61e59e0801926c110f"
N = 6
SOURCES = ("scripts/qada301_compensator.py", "scripts/qada300_persistence.py",
           "tests/test_qada301.py", "research/QADA301_PROTOCOL.md",
           "fixtures/qada301_sources.json")
MANIFEST = SOURCES[-1]
canonical, sha = evidence.canonical, evidence.sha
git, git_id = evidence.git, evidence.git_id
execution_provenance = evidence.execution_provenance
validate_provenance = evidence.validate_provenance
MAX_RECEIPT = 1_000_000

_loaded_bytes = Path(__file__).read_bytes()
_loaded_code = sys._getframe().f_code
if compile(_loaded_bytes, _loaded_code.co_filename, "exec",
           dont_inherit=True, optimize=sys.flags.optimize) != _loaded_code:
    raise RuntimeError("QADA-301 executing code differs from source snapshot")
LOADED_SHA = sha(_loaded_bytes)
del _loaded_bytes, _loaded_code


def vector(x):
    if (type(x) not in (tuple, list) or len(x) != N
            or any(type(v) is not int or v not in (0, 1, 2) for v in x)):
        raise ValueError("expected six GF(3) coordinates")
    return tuple(x)


def eye():
    return tuple(tuple(int(i == j) for j in range(N)) for i in range(N))


def diagonal(values):
    return tuple(tuple(values[i] if i == j else 0 for j in range(N))
                 for i in range(N))


def matrix(j):
    if type(j) not in (tuple, list) or len(j) != N:
        raise ValueError("expected six by six matrix over GF(3)")
    return tuple(vector(row) for row in j)


def mv(m, x):
    return tuple(sum(a*b for a, b in zip(row, x)) % 3 for row in m)


def mm(a, b):
    return tuple(tuple(sum(x*y for x, y in zip(row, col)) % 3
                       for col in zip(*b)) for row in a)


def combine(a, b, sign=1, scale=1):
    return tuple(tuple(scale*(x+sign*y) % 3 for x, y in zip(r, s))
                 for r, s in zip(a, b))


def projectors(j):
    j = matrix(j)
    if mm(j, j) != eye():
        raise ValueError("J is not an involution over GF(3)")
    return combine(eye(), j, scale=2), combine(eye(), j, sign=-1, scale=2)


def models():
    ident = eye()
    left = tuple(ident[i ^ 1] for i in range(N))
    kernel = diagonal((1, 1, 2, 2, 2, 2))
    right = mm(left, kernel)
    shear = list(diagonal((1, 2, 1, 1, 1, 1)))
    shear[0] = (1, 1, 0, 0, 0, 0)
    return {"left_swap": left, "kernel_sign": kernel,
            "right_swap": right, "oblique": tuple(shear)}


def rank(m):
    rows = [list(row) for row in m]
    r = 0
    for c in range(N):
        pivot = next((i for i in range(r, len(rows)) if rows[i][c]), None)
        if pivot is None:
            continue
        rows[r], rows[pivot] = rows[pivot], rows[r]
        rows[r] = [v*rows[r][c] % 3 for v in rows[r]]
        for i in range(r+1, len(rows)):
            f = rows[i][c]
            rows[i] = [(x-f*y) % 3 for x, y in zip(rows[i], rows[r])]
        r += 1
    return r


def cost(m):
    terms = [sum(v != 0 for v in row) for row in m]
    return {"output_coordinates": len(m), "nonzero_terms": sum(terms),
            "nonunit_coefficients": sum(v == 2 for row in m for v in row),
            "additions": sum(max(0, k-1) for k in terms)}


def partition(m, states):
    fibers = defaultdict(list)
    for x in states:
        fibers[mv(m, x)].append(x)
    classes = tuple(sorted(tuple(group) for group in fibers.values()))
    sizes = Counter(map(len, classes))
    r = rank(m)
    if len(classes) != 3**r or set(sizes) != {3**(N-r)}:
        raise ValueError("rank/fiber mismatch")
    alias = next((group[:2] for group in classes if len(group) > 1), None)
    return classes, {"rank": r, "nullity": N-r, "classes": len(classes),
                     "fiber_sizes": dict(sorted(sizes.items())),
                     "alias": alias, "matvec_cost": cost(m)}


def dot(x, y):
    return sum(a*b for a, b in zip(x, y)) % 3


def observation_maps(c, a):
    ident = eye()
    h = tuple(ident[i] for i in (0, 2, 4))
    recoded = (tuple((x+y) % 3 for x, y in zip(h[0], h[1])), h[1], h[2])
    return {"raw_full": ident, "C": c, "A": a, "both_full": c+a,
            "raw_partial": h, "recoded_partial": recoded,
            "independently_observed_sectors": mm(h, c)+mm(h, a)}


def analyze():
    states = tuple(itertools.product(range(3), repeat=N))
    ident = eye()
    zero = diagonal((0,)*N)
    operators = models()
    left, kernel, right = (operators[k] for k in
                           ("left_swap", "kernel_sign", "right_swap"))
    if mm(left, kernel) != right or mm(kernel, left) != right:
        raise ValueError("commuting family mismatch")
    if len({ident, left, kernel, right}) != 4:
        raise ValueError("family is not order four")
    reports = {}
    cs = {}
    for name, j in operators.items():
        c, a = projectors(j)
        cs[name] = c
        if (mm(c, c) != c or mm(a, a) != a or mm(c, a) != zero
                or mm(a, c) != zero or combine(c, a) != ident):
            raise ValueError("projector identity failed")
        maps = observation_maps(c, a)
        hc = maps["independently_observed_sectors"][:3]
        groups, metrics = {}, {}
        for key, m in maps.items():
            groups[key], metrics[key] = partition(m, states)
        full_preserved = groups["raw_full"] == groups["both_full"]
        recoded_preserved = groups["raw_partial"] == groups["recoded_partial"]
        if not (full_preserved and recoded_preserved):
            raise ValueError("lossless partition mismatch")
        if rank(c)+rank(a) != N:
            raise ValueError("complementary rank mismatch")
        if any(tuple((u+v) % 3 for u, v in zip(mv(c, x), mv(a, x))) != x
               for x in states):
            raise ValueError("reconstruction failed")
        witness = next(((u, v) for x in ident for y in ident
                        for u, v in [(mv(c, x), mv(a, y))]
                        if dot(u, v)), None)
        split = next(((group[0], x) for group in groups["raw_partial"]
                      for x in group[1:]
                      if mv(hc, group[0]) != mv(hc, x)), None)
        reports[name] = {
            "J": j, "C": c, "A": a, "maps": metrics,
            "full_partition_preserved": full_preserved,
            "recoded_partition_preserved": recoded_preserved,
            "nonorthogonal_witness": witness,
            "partial_observation_split_witness": split,
        }
    agreement = {}
    for first, second in itertools.combinations(("left_swap", "kernel_sign",
                                                "right_swap"), 2):
        agreement[first+":"+second] = sum(mv(cs[first], x) == mv(cs[second], x)
                                         for x in states)
    return {"domain": "GF(3)^6", "states": len(states),
            "family_order": 4, "models": reports,
            "pairwise_C_agreement_counts": agreement,
            "claim": "diagnostic only; no recovery authority"}


def source_snapshot():
    commit = git_id("HEAD")
    tree = git_id(commit + "^{tree}")
    hashes = {}
    for path in SOURCES:
        raw = (ROOT/path).read_bytes()
        if raw != git("cat-file", "blob", commit + ":" + path):
            raise ValueError("source differs from committed snapshot: " + path)
        hashes[path] = sha(raw)
    if (hashes[SOURCES[0]] != LOADED_SHA
            or hashes[SOURCES[1]] != evidence._LOADED_SHA256):
        raise ValueError("loaded module differs from committed source")
    if git_id("HEAD") != commit:
        raise ValueError("Git HEAD changed during source snapshot")
    return {"commit": commit, "tree": tree, "source_sha256": hashes}


def require_snapshot(snapshot):
    if source_snapshot() != snapshot:
        raise ValueError("source snapshot changed during experiment")


def experiment(snapshot=None):
    if snapshot is None:
        snapshot = source_snapshot()
    else:
        require_snapshot(snapshot)
    result = analyze()
    manifest_bytes = git("cat-file", "blob", snapshot["commit"] + ":" + MANIFEST)
    if sha(manifest_bytes) != snapshot["source_sha256"][MANIFEST]:
        raise ValueError("manifest differs from pinned source snapshot")
    donor = json.loads(manifest_bytes)
    require_snapshot(snapshot)
    return {"schema": "qada301-v1", "algorithm": "gf3-compensator-v1",
            "baseline": BASELINE, "source_sha256": snapshot["source_sha256"],
            "donor_reference": donor,
            "inputs_sha256": sha(canonical({"models": models(), "dimension": N,
                                            "field": 3})),
            "result": result, "result_sha256": sha(canonical(result))}


def receipt(snapshot=None):
    if snapshot is None:
        snapshot = source_snapshot()
    result = experiment(snapshot)
    result["provenance"] = execution_provenance(snapshot)
    require_snapshot(snapshot)
    return canonical(result)


def open_temp(directory):
    # O_EXCL makes the random basename a no-clobber reservation.
    for _ in range(32):
        name = ".qada301-" + secrets.token_hex(16)
        try:
            fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL,
                         0o600, dir_fd=directory)
        except FileExistsError:
            continue
        return fd, name
    raise FileExistsError("cannot reserve a temporary receipt name")


def create(path):
    snapshot = source_snapshot()
    data = receipt(snapshot)
    if len(data) > MAX_RECEIPT:
        raise ValueError("receipt exceeds bound")
    if path.name in ("", ".", ".."):
        raise ValueError("expected a receipt filename")
    # All operations refer to the originally opened directory inode, even
    # if its pathname is subsequently renamed or replaced.
    directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fd, name = open_temp(directory)
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            require_snapshot(snapshot)
            os.link(name, path.name, src_dir_fd=directory,
                    dst_dir_fd=directory, follow_symlinks=False)
            try:
                os.fsync(directory)
            except OSError as exc:
                raise OSError("receipt published in opened directory; "
                              "directory durability unconfirmed: "
                              + path.name) from exc
        finally:
            try:
                os.unlink(name, dir_fd=directory)
            except OSError as exc:
                print(f"QADA-301: warning: temporary cleanup failed: {name}: {exc}",
                      file=sys.stderr)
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
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("create", "verify"):
        sub.add_parser(name).add_argument("path", type=Path)
    sub.add_parser("inspect").add_argument("coordinates")
    args = parser.parse_args()
    try:
        if args.command == "inspect":
            if len(args.coordinates) != N or set(args.coordinates) - set("012"):
                raise ValueError("expected six GF(3) digits")
            x = vector(tuple(map(int, args.coordinates)))
            result = {}
            for name, j in models().items():
                c, a = projectors(j)
                result[name] = {"C": mv(c, x), "A": mv(a, x)}
            print(canonical(result).decode("ascii"), end="")
        elif args.command == "create":
            print(create(args.path))
        else:
            print(verify(args.path))
    except (ValueError, OSError) as exc:
        parser.exit(1, f"QADA-301: {exc}\n")


if __name__ == "__main__":
    main()
