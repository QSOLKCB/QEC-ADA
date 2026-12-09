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

class MissingObject(Exception):
    """An exact object is absent from the offline store."""


def git(root, *args, input_data=None, check_stderr=False):
    result = subprocess.run(
        ["git", "--no-replace-objects", "-C", str(root), *args],
        input=input_data, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True,
        env={**__import__("os").environ, "GIT_NO_LAZY_FETCH": "1"},
        timeout=30,
    )
    if check_stderr and result.stderr:
        raise ValueError("Git object inspection reported an error")
    return result.stdout


def object_bytes(root, kind, oid):
    if not HEX.fullmatch(oid):
        raise ValueError("invalid object ID")
    info = git(root, "cat-file", "--batch-check=%(objectname) %(objecttype)",
               input_data=(oid + "\n").encode("ascii"), check_stderr=True)
    if info == (oid + " missing\n").encode("ascii"):
        raise MissingObject(kind + " unavailable: " + oid)
    if info != (oid + " " + kind + "\n").encode("ascii"):
        raise ValueError("object type/identity mismatch: " + oid)
    data = git(root, "cat-file", kind, oid, check_stderr=True)
    digest = hashlib.sha1(kind.encode() + b" " + str(len(data)).encode() + b"\0" + data).hexdigest()
    if digest != oid:
        raise ValueError("object digest mismatch")
    return data


def check_path(root, tree, path, oid):
    """Follow only the selected path, verifying each required tree object."""
    parts = path.split("/")
    if any(part in ("", ".", "..") for part in parts) or not HEX.fullmatch(oid):
        raise ValueError("invalid path/blob anchor: " + path)
    for i, part in enumerate(parts):
        object_bytes(root, "tree", tree)
        entries = git(root, "ls-tree", "-z", tree, check_stderr=True).split(b"\0")
        matches = [entry.split(b"\t", 1)[0].split()
                   for entry in entries if b"\t" in entry
                   and entry.split(b"\t", 1)[1] == part.encode("utf-8")]
        if len(matches) != 1:
            raise ValueError("path/blob mismatch: " + path)
        mode, kind, actual = matches[0]
        if i == len(parts) - 1:
            if mode not in (b"100644", b"100755") or kind != b"blob" or actual != oid.encode("ascii"):
                raise ValueError("path/blob mismatch: " + path)
        else:
            if mode != b"040000" or kind != b"tree":
                raise ValueError("path/tree mismatch: " + path)
            tree = actual.decode("ascii")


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
        body = object_bytes(root, "commit", commit)
        if body.splitlines()[0] != b"tree " + tree.encode("ascii"):
            raise ValueError("commit/tree mismatch")
        object_bytes(root, "tree", tree)
        result = {}
        for path, oid in sorted(source["files"].items()):
            check_path(root, tree, path, oid)
            data = object_bytes(root, "blob", oid)
            result[path] = oid
            if source["id"] == "companion" and path == "tools/krypto/beispiel_k419_strom.txt":
                stats = example(data)
        out = {"status": "PASS", "files": result}
        if source["id"] == "companion" and "tools/krypto/beispiel_k419_strom.txt" in result:
            out["example"] = stats
        return out
    except MissingObject as exc:
        return {"status": "NOT_RUN", "reason": str(exc)}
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
