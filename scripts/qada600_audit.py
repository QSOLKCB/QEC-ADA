"""QADA-600 selected-object audit; no donor imports or network."""
# SPDX-License-Identifier: MPL-2.0
import argparse
from collections import Counter
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re
import subprocess

CATALOG = Path(__file__).resolve().parents[1] / "fixtures/qada600_sources.json"
HEX = re.compile(r"[0-9a-f]{40}")

def git(root, *args):
    return subprocess.run(
        ["git", "--no-replace-objects", "-C", str(root), *args],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True,
        env={**__import__("os").environ, "GIT_NO_LAZY_FETCH": "1"},
        timeout=30,
    ).stdout

def object_bytes(root, kind, oid):
    if not HEX.fullmatch(oid):
        raise ValueError("invalid object ID")
    data = git(root, "cat-file", kind, oid)
    digest = hashlib.sha1(kind.encode() + b" " + str(len(data)).encode() + b"\0" + data).hexdigest()
    if digest != oid:
        raise ValueError("object digest mismatch")
    return data

def packing(n, bits):
    if type(n) is not int or n not in (3, 5, 8) or type(bits) is not int or bits not in (2, 4):
        raise ValueError("unsupported geometry or symbol width")
    cells = n ** 3
    words = (cells * bits + 63) // 64
    return {"cells": cells, "words": words, "bytes": words * 8, "padding": words * 64 - cells * bits}

def coincidence(values):
    n = len(values)
    if n < 2:
        raise ValueError("undefined coincidence")
    return Fraction(sum(v * (v - 1) for v in Counter(values).values()), n * (n - 1))

def example(data):
    values = [int(x) for x in data.decode("ascii").split()]
    if len(values) != 420 or set(values) != set(range(4)):
        raise ValueError("unexpected example domain")
    return {"length": len(values), "global": str(coincidence(values)),
            "columns": {str(p): str(sum(coincidence(values[i::p]) for i in range(p)) / p)
                        for p in (7, 14, 21)}}

def audit_source(source, root):
    if root is None or not root.is_dir():
        return {"status": "NOT_RUN", "reason": "checkout missing"}
    try:
        commit = source["commit"]
        tree = source["tree"]
        # Resolve the exact commit without relying on the working tree.
        try:
            git(root, "cat-file", "-e", commit + "^{commit}")
        except subprocess.CalledProcessError:
            return {"status": "NOT_RUN", "reason": "commit unavailable"}
        body = object_bytes(root, "commit", commit)
        if body.splitlines()[0] != b"tree " + tree.encode("ascii"):
            raise ValueError("commit/tree mismatch")
        object_bytes(root, "tree", tree)
        result = {}
        for path, oid in sorted(source["files"].items()):
            entry = git(root, "ls-tree", "-z", commit, "--", path)
            if entry not in [f"{mode} blob {oid}\t{path}\0".encode()
                             for mode in ("100644", "100755")]:
                raise ValueError("path/blob mismatch: " + path)
            try:
                data = object_bytes(root, "blob", oid)
            except subprocess.CalledProcessError:
                return {"status": "NOT_RUN", "reason": "blob unavailable: " + path}
            result[path] = oid
            if source["id"] == "companion" and path == "tools/krypto/beispiel_k419_strom.txt":
                stats = example(data)
        out = {"status": "PASS", "files": result}
        if source["id"] == "companion" and "tools/krypto/beispiel_k419_strom.txt" in result:
            out["example"] = stats
        return out
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        return {"status": "FAIL", "reason": str(exc)}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkout", action="append", default=[], metavar="ID=PATH")
    args = parser.parse_args()
    catalog = json.loads(CATALOG.read_text())
    ids = {s["id"] for s in catalog["sources"]}
    roots = {}
    for item in args.checkout:
        key, sep, value = item.partition("=")
        if not sep or key not in ids or key in roots or not value:
            parser.error("expected unique known ID=PATH")
        roots[key] = Path(value)
    results = {s["id"]: audit_source(s, roots.get(s["id"])) for s in catalog["sources"]}
    statuses = {v["status"] for v in results.values()}
    print(json.dumps({"schema": "qada600.selected-audit.v1", "results": results,
                      "donor_execution": "NOT_RUN", "dependency_closure": "NOT_RUN",
                      "proof": "NOT_RUN"}, sort_keys=True, indent=2))
    return 1 if "FAIL" in statuses else 2 if "NOT_RUN" in statuses else 0

if __name__ == "__main__":
    raise SystemExit(main())
