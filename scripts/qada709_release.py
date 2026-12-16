# SPDX-License-Identifier: MPL-2.0
"""Build a source-bound Generation VII research dossier. No release operations."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import NamedTemporaryFile, TemporaryDirectory
from zipfile import ZipFile, ZipInfo, ZIP_STORED

ROOT = Path(__file__).resolve().parents[1]
BASE = "935b261fdb5f15c169596faa99bfe62e126bb04b"
TREE = "4acb958d6bd79da32dcabafec51c15535beb91b8"
PROTOCOL = "research/QADA709_PROTOCOL.md"
PIN = "fixtures/qada709.json"
SOURCE = "QEC-ADA-v7.0.0-candidate-source.zip"
PROJECTS = {"outer": (502, "qec_ququart_oracle_cli"), "e8": (701, "qec_e8_cli"),
            "controller": (706, "qec_shield_cli"), "nested": (707, "qec_nested_cli")}
FLAGS = ("-O2", "-gnata", "-gnato")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(obj):
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)+"\n").encode()


def git(*args):
    return subprocess.check_output(["git", "--no-replace-objects", *args], cwd=ROOT,
                                   timeout=60, env={**os.environ, "GIT_NO_LAZY_FETCH": "1"})


def revision(name):
    return git("rev-parse", "--verify", name).decode().strip()


def inventory(commit):
    files = {}
    for entry in git("ls-tree", "-rz", commit).split(b"\0"):
        if not entry:
            continue
        info, raw = entry.split(b"\t", 1)
        mode, kind, oid = info.decode().split()
        name = raw.decode()
        require(mode in ("100644", "100755") and kind == "blob" and name not in files
                and not name.startswith("/") and "\\" not in name
                and not set(name.split("/")) & {"", ".", "..", ".git"}, "invalid source entry")
        files[name] = mode, oid
    return files


def snapshot():
    require(revision(BASE+"^{tree}") == TREE, "unexpected predecessor")
    head = revision("HEAD")
    base, current = inventory(BASE), inventory(head)
    files = {}
    for path, identity in base.items():
        if path != "README.md":
            require(current.get(path) == identity, "protected path drift "+path)
    require("README.md" in current, "missing project overview")
    for path, (mode, oid) in current.items():
        p = ROOT/path
        require(p.resolve() == p and p.is_file(), "missing or redirected source "+path)
        raw = p.read_bytes()
        obj = hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
        require(oid == obj and bool(p.stat().st_mode & 0o111) == (mode == "100755"),
                "changed tracked source "+path)
        files[path] = raw
    require(digest(files[PROTOCOL]) ==
            "ffbfb5e74bdfe16c00f12c1ce02af930c88eb965cfddc119eb6f1a93c5797be7", "protocol pin")
    require(digest(files[PIN]) ==
            "b9fc69504aae9738e1256f42d1e4fd68413d9ac9bf2c292db25c9b6094d85465", "fixture pin")
    return dict(commit=head, tree=revision(head+"^{tree}"), baseline=BASE, baseline_tree=TREE,
                protected_paths=len(base)-1, files=len(files)), files, current


def archive(files, modes=None):
    """Fixed timestamps, sorted entries, no platform compression differences."""
    target = io.BytesIO()
    with ZipFile(target, "w", compression=ZIP_STORED) as z:
        for name in sorted(files):
            info = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (int(modes[name][0], 8) if modes else 0o100644) << 16
            z.writestr(info, files[name])
    with ZipFile(target) as z:
        require(z.namelist() == sorted(files), "archive inventory")
        for name, data in files.items():
            require(z.read(name) == data, "archive bytes")
    return target.getvalue()


def isolated_run(files):
    """Only Git-verified bytes enter the temporary build and Python import root."""
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for name, data in files.items():
            p = folder/name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
        for num, _ in PROJECTS.values():
            subprocess.run(["gprbuild", "-q", "-p", "-P", f"qada{num}.gpr",
                            "-cargs:Ada", *FLAGS], cwd=folder, check=True, timeout=180)
        bins = {key: str(folder/"build/bin"/exe) for key, (_, exe) in PROJECTS.items()}
        hashes = {k: digest(Path(p).read_bytes()) for k, p in bins.items()}
        # The isolated interpreter reimports the candidate only from this copy.
        worker = """import sys,json
sys.path.insert(0,sys.argv[1])
from scripts import qada708_inquisition as audit, qada709_study as study
bins=json.loads(sys.argv[2])
print(json.dumps([audit.qualify(bins),study.experiment(bins)],allow_nan=False))
"""
        cmd = [sys.executable, "-I", "-B"] + ["-O"]*sys.flags.optimize
        raw = subprocess.check_output([*cmd, "-c", worker, tmp, json.dumps(bins)],
                                      cwd=folder, timeout=600)
        require(hashes == {k: digest(Path(p).read_bytes()) for k, p in bins.items()},
                "native binary drift")
        return hashes, json.loads(raw)


def report(source, audit, study):
    lines = ["# QEC-ADA v7.0.0 · The Harmonic Lattice", "",
             "Research candidate. Owner review and release approval remain open.", "",
             "Commit `"+source["commit"]+"`  ", "Tree `"+source["tree"]+"`", "",
             "## Finite qualification", "",
             f"All {audit['census']['patterns']:,} single-word patterns and all "
             "65,536 joint syndrome pairs matched. The latter include "
             f"{audit['bridge']['refused']:,} atomic refusals.", "",
             "## Paired block outcomes", "",
             "Each cell lists corrected / logical failure / unresolved counts. "
             "Each row uses 256 frames, five four-mode sites and four logical qubits. "
             "Replicated rows reuse site zero. Frames and rows overlap.", ""]
    for layout in ("separate", "replicated"):
        lines += ["### "+layout.capitalize()+" site streams", "",
                  "| Family | Grid | Off | Counterwave | Shield |",
                  "|---|---|---:|---:|---:|"]
        for family, row in sorted(study["families"].items()):
            for grid in ("e8", "square"):
                cells = [family, grid]
                for arm in ("off", "counter", "shield"):
                    counts = row[layout][grid]["arms"][arm]["counts"]
                    cells.append(" / ".join(str(counts[k]) for k in study["outcomes"]))
                lines.append("| "+" | ".join(cells)+" |")
        lines.append("")
    lines += ["## Limitations", "",
              "An identical nonidentity class on all sites is a zero-syndrome logical. "
              "Delayed and unrelated sensors can inject errors. Steering has no universal advantage. "
              "This is a quantized ideal-syndrome study without physical, proof or release authority.", ""]
    return "\n".join(lines).encode()


def build():
    source, files, modes = snapshot()
    pins = json.loads(files[PIN])
    hashes, (audit, study) = isolated_run(files)
    outputs = {"inquisition.json": canonical(audit), "study.json": canonical(study)}
    for key in ("inquisition", "study"):
        require(digest(outputs[key+".json"]) == pins[key+"_sha256"], key+" regression")
    require(audit["bursts"]["witnesses"] == pins["witnesses"], "witness drift")
    outputs[SOURCE] = archive(files, modes)
    outputs["REPORT.md"] = report(source, audit, study)
    outputs["PROTOCOL.md"] = files[PROTOCOL]
    outputs["RELEASE_NOTES.md"] = files["docs/RELEASE_NOTES_V7.md"]
    tools = {name: subprocess.check_output([name, "--version"], timeout=20)
             .decode().splitlines()[0] for name in ("gprbuild", "gnatls")}
    tools["python"] = sys.version.split()[0]
    record = dict(schema="qada709.dossier.v1", source=source, tools=tools,
                  flags=FLAGS, native_sha256=hashes, target="v7.0.0",
                  status="RESEARCH_CANDIDATE", formal_proof="NOT_RUN",
                  owner_qualified=False, release_authorized=False, hardware=False,
                  contents={k: digest(v) for k, v in outputs.items()})
    outputs["dossier.json"] = canonical(record)
    outputs["SHA256SUMS"] = "".join(f"{digest(outputs[k])}  {k}\n" for k in sorted(outputs)).encode()
    package = archive(outputs)
    require(snapshot() == (source, files, modes), "source changed during qualification")
    return package


def deliver(path, data, verify):
    if verify:
        require(path.is_file() and not path.is_symlink() and path.stat().st_size == len(data)
                and path.read_bytes() == data, "dossier differs from full replay")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent) as temp:
        temp.write(data)
        temp.flush()
        os.fsync(temp.fileno())
        os.link(temp.name, path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    if not args.verify and os.path.lexists(args.output):
        parser.error("output already exists")
    data = build()
    deliver(args.output, data, args.verify)
    print("Verified" if args.verify else "Created", digest(data), args.output)


if __name__ == "__main__":
    main()
