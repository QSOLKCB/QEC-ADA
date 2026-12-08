"""QADA-500 read-only Git object and evidence verification; no donor execution."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
CAT = ROOT / "research/fourth-state/qada500-donors.json"
ARCHIVE = ROOT / "research/fourth-state/evidence/2026-12-08"
HEX = re.compile(r"[0-9a-f]{40}")
def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def catalogue():
    data = json.loads(CAT.read_text(encoding="utf-8"))
    require(data["schema"] == "qada500.discovery.v1", "schema")
    rows = data["entries"]
    keys = [(r["repository"], r["ref"]) for r in rows]
    require(len(rows) == len(set(keys)) == 21, "inventory count")
    expected = re.findall(r"\| (\S+) \| ([^|]+?) \| `?\[?`([0-9a-f]{40})`", (ROOT/"research/fourth-state/DONORS.md").read_text())
    # Match the explicitly frozen discovery table, including refs with spaces.
    require(set(expected) == {(r["repository"],r["ref"],r["commit"]) for r in rows}, "discovery pins differ")
    for r in rows:
        require(bool(re.fullmatch(r"[A-Za-z0-9.-]+",r["repository"])), "repository name")
        require(all(HEX.fullmatch(r[k]) for k in ("commit","tree")), "commit/tree")
        require(r["execution"] == "NOT_AUTHORIZED", "execution boundary")
        require("LICENSE" in r["files"] and len(r["files"]) >= 2, "license/source anchor")
        for path,sha in r["files"].items():
            p = PurePosixPath(path)
            require(not p.is_absolute() and ".." not in p.parts and p.as_posix() == path and re.fullmatch(r'[A-Za-z0-9_./-]+', path) and HEX.fullmatch(sha), "unsafe path or blob")
    return rows

def git(repo,*args):
    env = dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0", GIT_NO_REPLACE_OBJECTS="1")
    # Do not run hooks or donor programs. Only read local objects.
    return subprocess.run(["git","--no-replace-objects","-C",str(repo),*args],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30,env=env).stdout

def verify_row(row, repo):
    commit = row["commit"]
    require(git(repo,"rev-parse",commit+"^{commit}").decode().strip()==commit, "commit mismatch")
    require(git(repo,"rev-parse",commit+"^{tree}").decode().strip()==row["tree"], "tree mismatch")
    files={}
    for path,sha in sorted(row["files"].items()):
        entry=git(repo,"ls-tree",commit,"--",path).decode().rstrip("\n")
        require(entry in (f"100644 blob {sha}\t{path}",f"100755 blob {sha}\t{path}"), "tree entry mismatch: "+path)
        blob=git(repo,"cat-file","blob",sha)
        require(hashlib.sha1(f"blob {len(blob)}\0".encode()+blob).hexdigest()==sha, "blob bytes mismatch: "+path)
        files[path]={"git_blob":sha,"sha256":hashlib.sha256(blob).hexdigest()}
    return files

def archive():
    # Freeze the predecessor archive, not merely a self-consistent rehash.
    for name, expected in {
        "SHA256SUMS.available": "69edf1bfb3ffb8dcd436c0ca3e9d6f6604894aa6",
        "jobs.json": "e790df14a7e024f55a47184e3cbebca70773b343",
        "qir-result.transcribed.json": "e89180bdef224357104249b14df9357da20a7fbc",
    }.items():
        data = (ARCHIVE/name).read_bytes()
        require(hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest()==expected, "predecessor mismatch: "+name)
    lines=(ARCHIVE/"SHA256SUMS.available").read_text().splitlines()
    paths=[]
    for line in lines:
        digest,path=line.split("  ",1)
        p=ARCHIVE/path
        require(p.parent==ARCHIVE/"raw" and not p.is_symlink() and p.is_file(), "unsafe evidence path")
        require(hashlib.sha256(p.read_bytes()).hexdigest()==digest,"archive mismatch: "+path)
        paths.append(path)
    require(len(paths)==len(set(paths))==6,"archive inventory")
    require(set(paths)=={"raw/QTIP-001.log","raw/QTIP-002.log","raw/environment.txt","raw/qutip-citation.txt","raw/executed.json","raw/SHA256SUMS.original"},"archive paths")
    jobs=json.loads((ARCHIVE/"jobs.json").read_text())["jobs"]
    observed=[j for j in jobs if j["measurement_counts"] is not None]
    require(len(jobs)==17 and len({j["job_id"] for j in jobs})==17,"job inventory")
    require(sum(j["status"]=="COMPLETED" for j in jobs)==13 and sum(j["status"]=="FAILED" for j in jobs)==4,"job statuses")
    require(len(observed)==1 and observed[0]["measurement_counts"]=={"100":1000} and observed[0]["job_id"].endswith("6b1785ae844ff531c8b8ae55"),"measurement admission")
    return {"available_artifacts":6,"completed_jobs":13,"failed_jobs":4,"counts_records":1,"missing_originals":["requirements.lock","ququart_lab.py","gf4_lab.py"],"missing_counts":12}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--donor-root",type=Path,help="local parent directory with named donor Git repositories")
    p.add_argument("--require-all",action="store_true",help="fail if any pinned object audit is not PASS")
    args=p.parse_args()
    rows=catalogue()
    result=[]
    for row in rows:
        rec={k:row[k] for k in ("repository","ref","commit","tree")}
        rec["status"]="NOT_RUN"
        if args.donor_root is not None:
            repo=args.donor_root/row["repository"]
            if repo.is_dir():
                try:
                    rec["files"]=verify_row(row,repo)
                    rec["status"]="PASS"
                except (ValueError,subprocess.SubprocessError,OSError) as exc:
                    rec["status"]="FAILED"
                    rec["error"]=str(exc)
        result.append(rec)
    print(json.dumps({"schema":"qada500.audit.v1","archive":archive(),"donors":result,"execution":"NOT_AUTHORIZED"},sort_keys=True,indent=2))
    if any(r["status"]=="FAILED" for r in result) or (args.require_all and any(r["status"]!="PASS" for r in result)):
        raise SystemExit(1)

if __name__=="__main__":
    main()
