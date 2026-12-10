# SPDX-License-Identifier: MPL-2.0
"""Validate publication-only scope and build a new source-bound dossier."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import xml.etree.ElementTree as ET

from dec import glass_box as g
from scripts import qada609_release as prior

ROOT = Path(__file__).resolve().parents[1]
BASE = "0273f5ee7888bb2606ea4a93611ab99214401191"
TREE = "e5e7d60cc74327985936f3c379884fb1062c1e51"
FROZEN = ("508", "509", "609")
DOCS = {"README.md", "GETTING_STARTED.md"}
WORKFLOWS = {f".github/workflows/qada{n}.yml" for n in FROZEN}
ADDED = {
    "assets/qec-ada-v6-banner.svg", "lean-toolchain",
    "fixtures/qada609_owner_qualification.json",
    "fixtures/qada610/QADA608-proof-initial-failure.json",
    "fixtures/qada610/QADA608-proof-qualified.json",
    "docs/QADA610_REVOLUTION_DOSSIER.md", "docs/QADA610_LIMITATIONS.md",
    "docs/RELEASE_NOTES_V6.md", "research/QADA610_PROTOCOL.md",
    "scripts/qada610_dossier.py", "tests/test_qada610.py",
    ".github/workflows/qada610.yml",
}
OWNER = ROOT / "fixtures/qada609_owner_qualification.json"
PROOF_PATH = ROOT / "fixtures/qada610"
ARCHIVE = "QEC-ADA-v6-publication-candidate.zip"
PROOF_HASHES = {
    "QADA608-proof-initial-failure.json": "34a3ad29c771c7456953ca832ce943c4f49a3a9be7d9bbed75a78c7b3f1d0ec5",
    "QADA608-proof-qualified.json": "8a0dfdb0e0f6f779b2be6df8db0bd702b6faadcb1961dfb4cc91a7665b7618a6",
}
SOURCE_HASH = "9695469787fd48a8ae8e9aac4ab7c07cb4caa7e04f520b5feae06c8ca1729bae"
TOOLCHAIN = "leanprover/lean4:v4.36.0"
COMPILER = "611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def inventory(ref):
    out = {}
    for row in prior.git("ls-tree", "-r", "-z", ref).split(b"\0"):
        if not row:
            continue
        meta, name = row.split(b"\t", 1)
        mode, kind, oid = meta.decode().split()
        path = name.decode()
        require(kind == "blob" and mode in ("100644", "100755") and path not in out,
                "unsupported source entry")
        out[path] = (mode, oid)
    return out


def frozen_workflow(raw, number):
    anchor = b"          persist-credentials: false\n          fetch-depth: 0\n"
    old = ("name: qada" + number + "-${{ github.sha }}").encode()
    new = ("name: qada" + number + "-frozen-0273f5e-trigger-${{ github.sha }}").encode()
    require(raw.count(anchor) == 1 and raw.count(old) == 1, "frozen workflow anchor")
    return raw.replace(anchor, b"          ref: " + BASE.encode() + b"\n" + anchor, 1).replace(old, new, 1)


def check_scope(baseline, current):
    require(set(current) - set(baseline) == ADDED, "unexpected added paths")
    require(set(baseline) <= set(current), "removed protected paths")
    for path, old in baseline.items():
        if path in DOCS | WORKFLOWS:
            require(current[path][0] == old[0], "changed document/workflow mode")
        else:
            require(current[path] == old, "protected source drift: " + path)


def source_identity():
    require(prior.git("rev-parse", BASE+"^{tree}").decode().strip() == TREE, "baseline tree")
    head = prior.git("rev-parse", "HEAD").decode().strip()
    base, current = inventory(BASE), inventory(head)
    check_scope(base, current)
    for path in sorted(WORKFLOWS):
        number = Path(path).stem[4:]
        old = prior.git("cat-file", "blob", base[path][1])
        require(frozen_workflow(old, number) == (ROOT/path).read_bytes(),
                "unexpected historical workflow edit")
    for path, (mode, oid) in current.items():
        local = ROOT/path
        require(local.is_file() and not local.is_symlink()
                and prior.blob(local.read_bytes()) == oid, "worktree drift: " + path)
        require(bool(local.stat().st_mode & stat.S_IXUSR) == (mode == "100755"),
                "worktree mode drift: " + path)
    return {"commit": head, "tree": prior.git("rev-parse", "HEAD^{tree}").decode().strip(),
            "implementation_anchor": BASE, "implementation_tree": TREE,
            "protected_blobs": len(base)-len(DOCS | WORKFLOWS),
            "changed_front_matter": sorted(DOCS), "historical_workflows": sorted(WORKFLOWS),
            "added_paths": sorted(ADDED)}


def proof_evidence():
    owner = json.loads(OWNER.read_text())
    require(owner["qualified_commit"] == BASE and owner["qualified_tree"] == TREE, "owner source")
    require((ROOT/"lean-toolchain").read_text() == TOOLCHAIN+"\n", "toolchain pin")
    require(g.digest((ROOT/"formal/QADA608.lean").read_bytes()) == SOURCE_HASH, "proof source")
    records = {}
    for name, digest in PROOF_HASHES.items():
        raw = (PROOF_PATH/name).read_bytes()
        require(g.digest(raw) == digest == owner["artifacts"][name], "proof receipt identity")
        record = json.loads(raw)
        require(record["source_sha256"] == SOURCE_HASH and
                record["refinement"] == "NOT_ESTABLISHED", "proof scope")
        records[name] = record
    failure = records["QADA608-proof-initial-failure.json"]
    passed = records["QADA608-proof-qualified.json"]
    require(failure["status"] == "FAIL" and "'--version'" in failure["error"], "failure chronology")
    require(passed["status"] == "PASS" and COMPILER in passed["version"]
            and "4.36.0" in passed["version"] and passed["output"] == "", "qualified proof")
    return {"status": "OWNER_PROOF_RECEIPTS_BYTE_MATCH", "fresh_lean_execution": "NOT_RUN",
            "source_sha256": SOURCE_HASH, "toolchain": TOOLCHAIN, "refinement": "NOT_ESTABLISHED"}


def docs_check():
    paths = DOCS | {"docs/QADA610_REVOLUTION_DOSSIER.md", "docs/QADA610_LIMITATIONS.md",
                    "docs/RELEASE_NOTES_V6.md", "research/QADA610_PROTOCOL.md"}
    count = 0
    for path in sorted(paths):
        f = ROOT/path
        text = f.read_text()
        # Bounded check of ordinary relative Markdown links in the new docs.
        for target in re.findall(r"\]\(([^\s)]+)\)", text):
            if "://" in target or target.startswith("#"):
                continue
            local = (f.parent/target.split("#",1)[0]).resolve()
            require(local.is_relative_to(ROOT) and local.exists(), "broken documentation link: "+target)
            count += 1
    svg = ET.parse(ROOT/"assets/qec-ada-v6-banner.svg").getroot()
    require(svg.tag == "{http://www.w3.org/2000/svg}svg" and svg.get("viewBox") == "0 0 1200 320",
            "banner identity")
    require(all(el.tag.rsplit("}",1)[-1] not in ("script","foreignObject","image")
                and all(not k.lower().startswith("on") and not k.endswith("href") for k in el.attrib)
                for el in svg.iter()), "banner external or active content")
    return {"relative_links_checked": count, "banner": "PASS"}


def owner_archive(path):
    if path is None:
        return "NOT_SUPPLIED"
    owner = json.loads(OWNER.read_text())
    for name, digest in owner["artifacts"].items():
        require(g.digest(prior.read(path/name, 128*1024*1024)) == digest,
                "owner artifact mismatch: "+name)
    require(prior.read(path/"commit.txt",128) == (BASE+"\n").encode()
            and prior.read(path/"tree.txt",128) == (TREE+"\n").encode(), "owner commit/tree")
    return "EIGHT_FILES_MATCH"


def candidate(source, native, sem, package, owner_status):
    owner = json.loads(OWNER.read_text())
    same = native.sha256 == owner["native_sha256"]
    digest = g.digest(sem)
    if same:
        require(digest == owner["artifacts"]["semantic.json"], "owner semantic regression")
    return {"schema":"qada610.dossier.v1","source":source,
            "native_sha256":native.sha256,"semantic_sha256":digest,
            "owner_semantic_comparison":"MATCH" if same else "DIFFERENT_BINARY",
            "owner_archive":owner_status,"proof":proof_evidence(),"documentation":docs_check(),
            "source_zip":{"file":ARCHIVE,"sha256":g.digest(package),"bytes":len(package)},
            "performance":"OWNER_REPORTED_QADA609; NOT_RERUN",
            "historical_candidate_commit":BASE,
            "release_authorized":False,"production_promotion":False,
            "gates":{"exact_head_ci":"EXTERNAL_REVIEW_REQUIRED","owner":"REQUIRED",
                     "implementation_refinement":"NOT_ESTABLISHED"}}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--native", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--owner-dir", type=Path)
    p.add_argument("--verify", action="store_true")
    args = p.parse_args()
    try:
        source = source_identity()
        proof_evidence()
        docs_check()
        status = owner_archive(args.owner_dir)
        native = g.Native(args.native,g.file_digest(args.native))
        out = args.output.resolve()
        if not args.verify:
            out.mkdir(parents=True,exist_ok=True)
            require(not any(out.iterdir()),"output must be empty")
        sem = g.canonical(prior.semantic(native))
        package = prior.archive(source)
        record = g.canonical(candidate(source,native,sem,package,status))
        for name,data in (("semantic.json",sem),(ARCHIVE,package),("dossier.json",record)):
            if args.verify:
                require(prior.read(out/name,128*1024*1024)==data,"dossier replay mismatch: "+name)
            else:
                with (out/name).open("xb") as stream:
                    stream.write(data)
        require(source_identity()==source,"source changed during dossier")
        print("PASS: publication source, exact semantic replay and archive; release not authorized")
    except (ValueError,OSError,RuntimeError,subprocess.SubprocessError,RecursionError) as exc:
        print(f"REFUSED: {exc}",file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
