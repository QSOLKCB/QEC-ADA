#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Verify inert reference identities; never import or execute donor sources."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import subprocess

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_SHA256 = "91f471d88ae81f9823f060248bee1e5a859a32097aaf7fb3d7b8a2bedcf91926"
MODULES = frozenset("Boost ClockBound Dixon Doublet Entropy Frames Ladungen Lesarten Models QAM Route Sektoren StateDisk Store StoreProgress Zaehlung".split())


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def source_parts(relative):
    # The admitted reference inventory uses only these ASCII path components.
    # Reject revision syntax, option-like components and noncanonical paths.
    if type(relative) is not str or not relative or len(relative) > 512:
        raise ValueError("unsafe source path")
    parts = relative.split("/")
    if (PurePosixPath(relative).is_absolute() or any(
            p in ("", ".", "..") or not re.fullmatch(r"[A-Za-z0-9_.][A-Za-z0-9_.-]*", p)
            for p in parts)):
        raise ValueError("unsafe source path")
    return parts


def regular(root, relative, limit=2_000_000):
    parts = source_parts(relative)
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


def sha1_id(value):
    if type(value) is not str or not re.fullmatch(r"[0-9a-f]{40}", value):
        raise ValueError("invalid Git SHA-1 identity")
    return value


def git_options(root):
    # The local Git installation and PATH are trusted host configuration,
    # never derived from donor content. Resolve once to an absolute binary.
    executable = shutil.which("git")
    if executable is None:
        raise ValueError("git unavailable")
    executable = str(Path(executable).resolve(strict=True))
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_TERMINAL_PROMPT="0", GIT_NO_REPLACE_OBJECTS="1",
               GIT_NO_LAZY_FETCH="1")
    return dict(executable=executable, cwd=root, env=env, check=True,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                timeout=15, shell=False)


def checkout_identity(root):
    options = git_options(root)
    top = subprocess.run(
        ["git", "--no-replace-objects", "-c", "protocol.allow=never",
         "rev-parse", "--show-toplevel"], **options).stdout.decode().strip()
    head = subprocess.run(
        ["git", "--no-replace-objects", "-c", "protocol.allow=never",
         "rev-parse", "--verify", "--end-of-options", "HEAD"],
        **options).stdout.decode().strip()
    tree = subprocess.run(
        ["git", "--no-replace-objects", "-c", "protocol.allow=never",
         "rev-parse", "--verify", "--end-of-options", "HEAD^{tree}"],
        **options).stdout.decode().strip()
    return top, head, tree


def committed_blob_id(root, commit, path):
    # Only an exact commit and canonical manifest path can enter a
    # revision operand. No caller-controlled command names or options.
    sha1_id(commit)
    source_parts(path)
    spec = commit + ":" + path
    return subprocess.run(
        ["git", "--no-replace-objects", "-c", "protocol.allow=never",
         "rev-parse", "--verify", "--end-of-options", spec],
        **git_options(root)).stdout.decode().strip()


def committed_blob_bytes(root, blob):
    sha1_id(blob)
    return subprocess.run(
        ["git", "--no-replace-objects", "-c", "protocol.allow=never",
         "cat-file", "blob", blob], **git_options(root)).stdout


def verify_source(source, donor):
    root = Path(donor).resolve(strict=True)
    sha1_id(source["commit"])
    sha1_id(source["tree"])
    top, head, tree = checkout_identity(root)
    if top != str(root):
        raise ValueError("donor is not checkout root")
    if head != source["commit"]:
        raise ValueError("donor HEAD mismatch")
    if tree != source["tree"]:
        raise ValueError("donor tree mismatch")
    for entry in source["files"]:
        path = entry["path"]
        raw = regular(root, path)
        blob = hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()
        if (len(raw), blob, digest(raw)) != (
                entry["size"], entry["git_blob_sha1"], entry["sha256"]):
            raise ValueError("donor checkout bytes mismatch: " + path)
        if committed_blob_id(root, source["commit"], path) != blob:
            raise ValueError("donor committed blob mismatch: " + path)
        if committed_blob_bytes(root, blob) != raw:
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
