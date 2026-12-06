#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Verify inert reference identities; never import or execute donor sources."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import stat
import subprocess

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_SHA256 = "91f471d88ae81f9823f060248bee1e5a859a32097aaf7fb3d7b8a2bedcf91926"
MODULES = frozenset("Boost ClockBound Dixon Doublet Entropy Frames Ladungen Lesarten Models QAM Route Sektoren StateDisk Store StoreProgress Zaehlung".split())


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def regular(root, relative, limit=2_000_000):
    if not isinstance(relative, str) or not relative or "\\" in relative:
        raise ValueError("unsafe source path")
    parts = relative.split("/")
    if any(p in ("", ".", "..") for p in parts) or PurePosixPath(relative).is_absolute():
        raise ValueError("unsafe source path")
    root = Path(root).resolve(strict=True)
    path = root.joinpath(*parts)
    if path.resolve(strict=True) != path:
        raise ValueError("symlinked source path")
    # Trusted, quiescent checkout; no claim of resistance to concurrent
    # replacement of parent directories by a privileged writer.
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError("nonregular source")
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise ValueError("source size limit")
    return raw


def inventory(root=ROOT):
    raw = regular(root, "fixtures/qada200_sources.json")
    if digest(raw) != MANIFEST_SHA256:
        raise ValueError("manifest differs from reviewed admission identity")
    data = json.loads(raw)
    registry = regular(root, "formal/registry.json")
    if digest(registry) != data["registry_sha256"]:
        raise ValueError("theorem registry identity mismatch")
    reg = json.loads(registry)
    modules = reg["modules"]
    if len(modules) != 16 or {m["module"] for m in modules} != MODULES:
        raise ValueError("incomplete module inventory")
    if reg["source_commit"] != data["sources"][0]["commit"]:
        raise ValueError("registry source mismatch")
    records = {e["path"]: e for e in data["sources"][0]["files"]}
    for m in modules:
        e = records[m["path"]]
        if (m["source_blob"], m["sha256"], m["size"]) != (
                e["git_blob_sha1"], e["sha256"], e["size"]):
            raise ValueError("registry source identity mismatch")
        names = [t["name"] for t in m["theorems"]]
        if len(names) != len(set(names)) or not names:
            raise ValueError("duplicate or absent theorem declarations")
    return data


def git(root, *args):
    executable = shutil.which("git")
    if executable is None:
        raise ValueError("git unavailable")
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_TERMINAL_PROMPT="0", GIT_NO_REPLACE_OBJECTS="1",
               GIT_NO_LAZY_FETCH="1")
    return subprocess.run(
        [executable, "--no-replace-objects", "-C", str(root), *args],
        env=env, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        timeout=15).stdout


def verify_source(source, donor):
    root = Path(donor).resolve(strict=True)
    if git(root, "rev-parse", "--show-toplevel").decode().strip() != str(root):
        raise ValueError("donor is not checkout root")
    if git(root, "rev-parse", "HEAD").decode().strip() != source["commit"]:
        raise ValueError("donor HEAD mismatch")
    if git(root, "rev-parse", "HEAD^{tree}").decode().strip() != source["tree"]:
        raise ValueError("donor tree mismatch")
    for entry in source["files"]:
        path = entry["path"]
        raw = regular(root, path)
        blob = hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()
        if (len(raw), blob, digest(raw)) != (
                entry["size"], entry["git_blob_sha1"], entry["sha256"]):
            raise ValueError("donor checkout bytes mismatch: " + path)
        spec = source["commit"] + ":" + path
        if git(root, "rev-parse", spec).decode().strip() != blob:
            raise ValueError("donor committed blob mismatch: " + path)
        if git(root, "cat-file", "blob", spec) != raw:
            raise ValueError("donor committed bytes mismatch: " + path)
    return len(source["files"])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--companion", type=Path)
    p.add_argument("--interface", type=Path)
    a = p.parse_args()
    if (a.companion is None) != (a.interface is None):
        p.error("supply both donor checkouts or neither")
    try:
        data = inventory()
        if a.companion is None:
            print("PASS QADA-200 local metadata; independent donor bytes NOT CHECKED")
        else:
            counts = [verify_source(s, d) for s, d in zip(
                data["sources"], (a.companion, a.interface))]
            print(f"PASS QADA-200 independent donor bytes: {sum(counts)} files; donor execution NOT RUN")
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        p.exit(1, f"FAIL QADA-200 provenance: {exc}\n")


if __name__ == "__main__":
    main()
