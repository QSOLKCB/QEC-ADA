#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Verify the separate QADA-101 source inventory without executing donor code."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "fixtures/qada101_sources.json"
# Immutable admission policy; changes require review, not merely rehashing
# the inventory and the fixture together.
EXPECTED = json.loads(r'''{
  "schema": "qec-ada.qada101.source-manifest.v1",
  "source": {
    "repo": "QSOLKCB/QEC",
    "commit": "27bbc798c4e38138ca5b0fff70b15c3271a1917d",
    "release": "v177.2",
    "license": "MPL-2.0",
    "attribution": "QSOLKCB/QEC contributors; QEC v177.2 fixture generator"
  },
  "upstream": {
    "repo": "hmx21/css-decoupling",
    "commit": "a48048c1097f4d1b37a55eca9a1796a823f0c124",
    "license": "MIT",
    "attribution": "Copyright 2026 Mingxin He; He, Wang, Song and Gu, Toric codes all the way down, arXiv:2610.40592v1"
  },
  "files": [
    {
      "path": "fixtures/qutrit-css-decoupling-v1.json",
      "source_path": "tests/fixtures/research/qutrit-css-decoupling-v1.json",
      "git_blob_sha1": "9a2ed76f9810d000495da496ac2fa64374e5399e",
      "license_status": "QEC-generated conformance data; MPL-2.0 project attribution and upstream MIT notice retained",
      "attribution": "QSOLKCB/QEC contributors; mathematical reference: He, Wang, Song and Gu"
    },
    {
      "path": "THIRD_PARTY_LICENSES/css-decoupling-MIT.txt",
      "source_path": "THIRD_PARTY_LICENSES/css-decoupling-MIT.txt",
      "git_blob_sha1": "ea4ad4f9c4dcda299b8606b9ea122b0dd12827cd",
      "license_status": "MIT notice",
      "attribution": "Copyright 2026 Mingxin He"
    }
  ]
}''')


def git_blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def read_regular(root, relative):
    root = root.resolve(strict=True)
    path = root / relative
    if path.resolve(strict=True) != path or not path.is_file():
        raise ValueError("unsafe source path: " + relative)
    return path.read_bytes()


def validate_inventory(data):
    if data != EXPECTED:
        raise ValueError("QADA-101 source inventory differs from pinned admission policy")
    return data


def git(donor, *args):
    return subprocess.run(["git", "-C", str(donor), *args], check=True,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout


def audit(root=ROOT, donor=None):
    data = validate_inventory(json.loads(read_regular(root, "fixtures/qada101_sources.json")))
    commit = data["source"]["commit"]
    if donor is not None:
        if git(donor, "rev-parse", "HEAD").decode().strip() != commit:
            raise ValueError("QADA-101 donor HEAD mismatch")
    for entry in data["files"]:
        raw = read_regular(root, entry["path"])
        if git_blob(raw) != entry["git_blob_sha1"]:
            raise ValueError("QADA-101 local blob mismatch: " + entry["path"])
        if donor is not None:
            spec = commit + ":" + entry["source_path"]
            if git(donor, "rev-parse", spec).decode().strip() != entry["git_blob_sha1"]:
                raise ValueError("QADA-101 donor blob mismatch: " + spec)
            if git(donor, "cat-file", "blob", spec) != raw:
                raise ValueError("QADA-101 donor byte mismatch: " + spec)
            if read_regular(donor, entry["source_path"]) != raw:
                raise ValueError("QADA-101 donor checkout byte mismatch: " + spec)
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--donor", type=Path, required=True)
    args = parser.parse_args()
    try:
        data = audit(donor=args.donor)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"FAIL QADA-101 provenance: {exc}\n")
    print(f"PASS QADA-101 pinned source manifest: {len(data['files'])} files, independent donor bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
