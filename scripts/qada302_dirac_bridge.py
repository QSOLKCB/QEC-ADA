#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""QADA-302: exact finite-field compression, not a physical Dirac operator."""
from __future__ import annotations

import argparse
from collections import Counter
from functools import lru_cache
import itertools
import json
import os
from pathlib import Path
import sys

import qada301_compensator as comp

ROOT = Path(__file__).resolve().parents[1]
BASELINE = "b8f7838634fe4ead9c32fdee92d3539ec738ef73"
SOURCES = ("scripts/qada302_dirac_bridge.py", "scripts/qada301_compensator.py",
           "scripts/qada300_persistence.py", "tests/test_qada302.py",
           "research/QADA302_PROTOCOL.md", "fixtures/qada302_sources.json")
MANIFEST = SOURCES[-1]
# Independently inspected donor pins, not derived from the local manifest.
# CITATION.cff declares a research licence, not a software reuse grant.
def expected_donor_inventory():
    return {
        "schema": "qada302-source-v1",
        "repository": "Moriarty1982/QuantumSphere-Unfold",
        "commit": "0730d227c49cc3bef6fc6c6c3331a7a708c1f36d",
        "tree": "b377c3d59f740da98916e30c7a3caa553eb45398",
        "attribution": "Marc Brendecke, ORCID 0009-0009-4034-598X",
        "disposition": (
            "Read-only H270 result note; donor results reported, not "
            "independently reproduced; no donor execution or software reuse."
        ),
        "sources": [{
            "path": (
                "notes/research/hilbert_shift_felder_2026_11_24/"
                "op2_dirac_nativ_h270/Ergebnis_H270_OP2_Dirac_nativ.md"
            ),
            "git_blob": "2fd23f79470bbed7a61e38cd44b19003984f6e14",
            "sha256": "aba1b375482247f8d6921f0b9ce37dababf9f7af8d38cf0f659167744ee58781",
            "bytes": 6219,
        }],
        "licence_status": {
            "declared_research_licence": "CC-BY-4.0",
            "declaration_path": "CITATION.cff",
            "declaration_git_blob": "cd5c0c09eda627a70f85f3f372339ed03fd14b21",
            "software_reuse": "NOT_AUTHORIZED",
            "admission": "READ_ONLY_REFERENCE_METADATA",
        },
    }


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate donor inventory key")
        result[key] = value
    return result


def validate_donor_inventory(raw):
    if len(raw) > 16384:
        raise ValueError("donor inventory exceeds bound")
    try:
        inventory = json.loads(raw, object_pairs_hook=unique_object)
        matches = canonical(inventory) == canonical(expected_donor_inventory())
    except (ValueError, RecursionError) as exc:
        raise ValueError("invalid donor inventory") from exc
    if not matches:
        raise ValueError("donor inventory differs from independently pinned H270 identity")
    return inventory


canonical, sha = comp.canonical, comp.sha
git, git_id = comp.git, comp.git_id
execution_provenance = comp.execution_provenance
validate_provenance = comp.validate_provenance
open_temp = comp.open_temp
MAX_RECEIPT = 2_000_000

_loaded_bytes = Path(__file__).read_bytes()
_loaded_code = sys._getframe().f_code
if compile(_loaded_bytes, _loaded_code.co_filename, "exec",
           dont_inherit=True, optimize=sys.flags.optimize) != _loaded_code:
    raise RuntimeError("QADA-302 executing code differs from source snapshot")
LOADED_SHA = sha(_loaded_bytes)
del _loaded_bytes, _loaded_code


def operators():
    i = comp.eye()
    zero = (0,)*6
    return {
        "identity": i,
        "bridge_swap": tuple(i[j] for j in (2, 3, 0, 1, 5, 4)),
        "one_way": (i[2], i[3], zero, zero, zero, zero),
        "non_scalar_square": comp.diagonal((1, 0, 1, 0, 2, 0)),
        "mixed": comp.combine(i, tuple(i[j] for j in (2, 3, 0, 1, 5, 4))),
    }


def product(*matrices):
    result = matrices[0]
    for m in matrices[1:]:
        result = comp.mm(result, m)
    return result


def compression(c, a, l):
    d = product(a, l, a)
    k = product(a, l, c, l, a)
    square = product(d, d)
    baseline = product(a, l, l, a)
    if square != comp.combine(baseline, k, sign=-1):
        raise ValueError("compressed square identity failed")
    return d, k, square, baseline


def analyze_gf3():
    states = tuple(itertools.product(range(3), repeat=6))
    ident = comp.eye()
    zero = comp.diagonal((0,)*6)
    h = tuple(ident[i] for i in (0, 2, 4))
    results = {}
    for model, j in comp.models().items():
        c, a = comp.projectors(j)
        for name, l in operators().items():
            d, k, square, baseline = compression(c, a, l)
            if product(a, d, a) != d or product(a, k, a) != k:
                raise ValueError("sector preservation failed")
            l2 = product(l, l)
            scalar = next((v for v in range(3)
                           if l2 == comp.diagonal((v,)*6)), None)
            if scalar is not None:
                scaled_a = comp.combine(zero, a, scale=scalar)
                if square != comp.combine(scaled_a, k, sign=-1):
                    raise ValueError("scalar-square reduction failed")
            maps = {"raw_full": ident, "raw_partial": h,
                    "A": a, "D": d, "K": k, "D_and_K": d+k,
                    "A_and_D_and_K": a+d+k,
                    "partial_plus_separate_D_K": h+d+k}
            groups, metrics = {}, {}
            for key, m in maps.items():
                groups[key], metrics[key] = comp.partition(m, states)
            if groups["A"] != groups["A_and_D_and_K"]:
                raise ValueError("derived features split A observation")
            missing_k = next((x for x in states
                              if comp.mv(square, x) != comp.mv(baseline, x)), None)
            cross = product(c, l, a)
            reverse = product(a, l, c)
            cross_witness = next((x for x in states
                                  if comp.mv(cross, x) != (0,)*6), None)
            results[model+":"+name] = {
                "J": j, "L": l, "C": c, "A": a, "D": d, "K": k,
                "D_squared": square, "AL_squared_A": baseline,
                "commutes_with_J": product(j, l) == product(l, j),
                "scalar_L_squared": scalar,
                "rank_CLA": comp.rank(cross), "rank_ALC": comp.rank(reverse),
                "omit_K_witness": missing_k, "CLA_witness": cross_witness,
                "maps": metrics,
            }
    return {"field": 3, "dimension": 6, "states_per_case": len(states),
            "cases": results}


# GF(81) = GF(3)[t]/(t^4+t+2), packed little-endian base-three digits.
def digits(x):
    return tuple(x//3**i % 3 for i in range(4))


def pack(xs):
    return sum(v*3**i for i, v in enumerate(xs))


def field_add(a, b):
    return pack(tuple((x+y)%3 for x,y in zip(digits(a), digits(b))))


def field_neg(a):
    return pack(tuple((-x)%3 for x in digits(a)))


@lru_cache(maxsize=6561)
def field_mul(a, b):
    # Coefficient convolution and monic polynomial reduction.
    p = [0]*7
    for i, x in enumerate(digits(a)):
        for j, y in enumerate(digits(b)):
            p[i+j] = (p[i+j]+x*y)%3
    for i in range(6, 3, -1):
        q = p[i]
        p[i] = 0
        p[i-4] = (p[i-4]+q)%3
        p[i-3] = (p[i-3]+2*q)%3
    return pack(p[:4])


def field_mm(a, b):
    return tuple(tuple(field_add(field_mul(row[0], col[0]),
                                 field_mul(row[1], col[1]))
                       for col in zip(*b)) for row in a)


def field_mv(m, x):
    return tuple(field_add(field_mul(row[0], x[0]), field_mul(row[1], x[1]))
                 for row in m)


def extension_operators(u, v):
    if any(type(x) is not int or not 0 <= x < 81 for x in (u, v)):
        raise ValueError("expected packed GF(81) elements")
    a, c = ((0, 0), (0, 1)), ((1, 0), (0, 0))
    l = ((u, v), (v, u))
    d = field_mm(field_mm(a, l), a)
    k = field_mm(field_mm(field_mm(field_mm(a, l), c), l), a)
    square = field_mm(d, d)
    baseline = field_mm(field_mm(field_mm(a, l), l), a)
    difference = tuple(tuple(field_add(x, field_neg(y)) for x,y in zip(r,s))
                       for r,s in zip(baseline, k))
    if square != difference:
        raise ValueError("GF(81) compression identity failed")
    return l, d, k, square, baseline


def analyze_gf81():
    # Every nonzero element must have a multiplicative inverse.
    if any(not any(field_mul(a,b) == 1 for b in range(1,81))
           for a in range(1,81)):
        raise ValueError("GF(81) inverse control failed")
    counts = Counter()
    rows = []
    for u,v in itertools.product(range(81), repeat=2):
        _, d,k,square,baseline = extension_operators(u,v)
        counts["cases"] += 1
        counts["nonzero_K"] += k[1][1] != 0
        counts["nonzero_D"] += d[1][1] != 0
        counts["omit_K_fails"] += square != baseline
        rows.append((u,v,d[1][1],k[1][1],square[1][1],baseline[1][1]))
    l,d,k,_,_ = extension_operators(3,1)
    states = tuple(itertools.product(range(81), repeat=2))
    maps = {"raw_full": ((1,0),(0,1)), "A": ((0,0),(0,1)),
            "D": d, "K": k, "D_and_K": d+k,
            "A_and_D_and_K": ((0,0),(0,1))+d+k,
            "A_plus_separate_AL": ((0,0),(0,1),l[1])}
    partitions = {}
    reports = {}
    for key,m in maps.items():
        fibers = {}
        for x in states:
            fibers.setdefault(field_mv(m,x), []).append(x)
        groups = tuple(sorted(tuple(g) for g in fibers.values()))
        partitions[key] = groups
        sizes = Counter(map(len, groups))
        rank = next((r for r in range(3) if len(groups) == 81**r), None)
        if rank is None or set(sizes) != {81**(2-rank)}:
            raise ValueError("GF(81) fiber size mismatch")
        reports[key] = {"rank": rank, "nullity": 2-rank, "classes": len(groups),
                        "fiber_sizes": dict(sorted(sizes.items())),
                        "alias": next((g[:2] for g in groups if len(g)>1), None),
                        "nonzero_terms": sum(x!=0 for row in m for x in row),
                        "nonunit_coefficients": sum(x not in (0,1) for row in m for x in row),
                        "additions": sum(max(0,sum(x!=0 for x in row)-1) for row in m)}
    if partitions["A"] != partitions["A_and_D_and_K"]:
        raise ValueError("GF(81) derived features split A observation")
    return {"field": 81, "modulus": [2,1,0,0,1], "dimension": 2,
            "coefficient_sweep": dict(counts), "coefficient_rows_sha256": sha(canonical(rows)),
            "observation_parameters": [3,1], "states": len(states),
            "maps": reports}


def analyze():
    return {"gf3": analyze_gf3(), "gf81": analyze_gf81(),
            "claim": "structural diagnostics only; no correction authority"}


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
            or hashes[SOURCES[1]] != comp.LOADED_SHA
            or hashes[SOURCES[2]] != comp.evidence._LOADED_SHA256):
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
    raw = git("cat-file", "blob", snapshot["commit"] + ":" + MANIFEST)
    if sha(raw) != snapshot["source_sha256"][MANIFEST]:
        raise ValueError("manifest differs from pinned source snapshot")
    donor = validate_donor_inventory(raw)
    result = analyze()
    require_snapshot(snapshot)
    return {"schema": "qada302-v1", "algorithm": "finite-field-compression-v1",
            "baseline": BASELINE, "source_sha256": snapshot["source_sha256"],
            "donor_reference": donor,
            "inputs_sha256": sha(canonical({"models": comp.models(),
                                            "operators": operators(),
                                            "gf81": result["gf81"]["modulus"],
                                            "coefficient_range": [0,80],
                                            "observation_parameters": [3,1]})),
            "result": result, "result_sha256": sha(canonical(result))}


def receipt(snapshot=None):
    if snapshot is None:
        snapshot = source_snapshot()
    result = experiment(snapshot)
    result["provenance"] = execution_provenance(snapshot)
    require_snapshot(snapshot)
    return canonical(result)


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
                print(f"QADA-302: warning: temporary cleanup failed: {name}: {exc}",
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
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("create", "verify"):
        commands.add_parser(name).add_argument("path", type=Path)
    commands.add_parser("inspect")
    args = parser.parse_args()
    try:
        if args.command == "inspect":
            print(canonical(analyze()).decode("ascii"), end="")
        elif args.command == "create":
            print(create(args.path))
        else:
            print(verify(args.path))
    except (ValueError, OSError) as exc:
        parser.exit(1, f"QADA-302: {exc}\n")


if __name__ == "__main__":
    main()
