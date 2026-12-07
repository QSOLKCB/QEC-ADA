#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Offline, read-only QEC research discovery and pinned-source audit."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
CATALOGUE = ROOT / "research/mine/catalogue.json"
INVENTORY = ROOT / "research/mine/inventory.json"
REPOSITORY = "QSOLKCB/QEC"
COMMIT = "27bbc798c4e38138ca5b0fff70b15c3271a1917d"
TREE = "256aa5a6bc60105ff5bd634ba3ecc6c0947262d9"
MILESTONES = tuple(f"QADA-{n}" for n in range(400,407))
KINDS = frozenset(("THEORY","IMPLEMENTATION","OBSERVATIONAL","ADVISORY",
                   "DECLARED_TRANSCRIPT","GAP","NEGATIVE_CONTROL","LICENSE"))
MAX_BYTES = 2_000_000
MAX_SOURCE = 1_048_576
HEX = re.compile(r"[0-9a-f]{40}\Z")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(",",":"),
                       ensure_ascii=True, allow_nan=False)+"\n").encode("ascii")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def blob(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode("ascii")+b"\0"+raw).hexdigest()


def bounded_read(path, limit=MAX_BYTES):
    with path.open("rb") as stream:
        raw=stream.read(limit+1)
    require(len(raw)<=limit,"file exceeds bound: "+str(path))
    return raw


def unique_pairs(pairs):
    result={}
    for k,v in pairs:
        require(k not in result,"duplicate JSON key: "+k)
        result[k]=v
    return result


def parse(raw):
    return json.loads(raw,object_pairs_hook=unique_pairs,
                      parse_constant=lambda _: require(False,"invalid JSON constant"))


def valid_path(path):
    return (type(path) is str and 0<len(path)<=512 and "\\" not in path
            and not any(ord(c)<32 or ord(c)==127 for c in path)
            and not path.startswith("/") and
            all(part not in ("",".","..") for part in path.split("/"))
            and str(PurePosixPath(path))==path)


def valid_text(value,limit=1024):
    return (type(value) is str and 0<len(value)<=limit and
            not any(ord(c)<32 or ord(c)==127 for c in value))


def check(catalogue, inventory, expected=(REPOSITORY,COMMIT,TREE,2597)):
    repo,commit,tree,count=expected
    require(type(catalogue) is dict and type(inventory) is dict and
            set(catalogue)=={"schema","repository","commit","tree","authority","claims"}
            and set(inventory)=={"schema","repository","commit","tree","entries"},
            "invalid manifest keys")
    require(catalogue["schema"]=="qada-mine-001-v1" and
            inventory["schema"]=="qada-mine-inventory-v1" and
            catalogue["authority"]=="NONE","invalid schema or authority")
    for obj in (catalogue,inventory):
        require((obj["repository"],obj["commit"],obj["tree"])==(repo,commit,tree),
                "donor identity mismatch")
    rows=inventory["entries"]
    require(type(rows) is list and len(rows)==count and count<=10000,"inventory count")
    entries={}
    for row in rows:
        require(type(row) is list and len(row)==4,"invalid inventory row")
        path,mode,kind,oid=row
        require(valid_path(path) and path not in entries and
                mode in ("100644","100755") and kind=="blob" and
                type(oid) is str and HEX.fullmatch(oid),"invalid inventory entry")
        entries[path]=(mode,kind,oid)
    require(list(entries)==sorted(entries),"noncanonical inventory order")
    claims=catalogue["claims"]
    require(type(claims) is list and 0<len(claims)<=256,"claim count")
    ids=set()
    for claim in claims:
        require(type(claim) is dict and set(claim)==
                {"id","kind","title","milestones","claim","limit","next_gate","sources"},
                "invalid claim keys")
        ident=claim["id"]
        require(type(ident) is str and re.fullmatch(r"MINE-[0-9]{3}",ident)
                and ident not in ids and claim["kind"] in KINDS,"invalid claim id/kind")
        ids.add(ident)
        require(all(valid_text(claim[k]) for k in ("title","claim","limit","next_gate")),
                "missing claim scope")
        ms=claim["milestones"]
        require(type(ms) is list and 0<len(ms)<=7 and all(m in MILESTONES for m in ms)
                and ms==sorted(set(ms)),"invalid milestone mapping")
        sources=claim["sources"]
        require(type(sources) is list and 0<len(sources)<=16,"missing source anchors")
        seen=set()
        for ref in sources:
            require(type(ref) is dict and set(ref)=={"path","blob","line","anchor"},
                    "invalid source keys")
            path,line=ref["path"],ref["line"]
            require(valid_path(path) and path in entries and entries[path][2]==ref["blob"]
                    and type(line) is int and 1<=line<=1000000
                    and valid_text(ref["anchor"]) and (path,line) not in seen,
                    "invalid source anchor")
            seen.add((path,line))
    require([c["id"] for c in claims]==sorted(ids),"noncanonical claim order")
    require({m for c in claims for m in c["milestones"]}==set(MILESTONES),
            "missing milestone dossier")
    return entries


def load():
    c,i=bounded_read(CATALOGUE),bounded_read(INVENTORY)
    catalogue,inventory=parse(c),parse(i)
    entries=check(catalogue,inventory)
    return catalogue,inventory,entries,{"catalogue_sha256":sha(c),"inventory_sha256":sha(i)}


def git(root,*args):
    # No shell, donor execution, replace objects or optional locks.
    env={k:v for k,v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_NO_LAZY_FETCH="1",GIT_OPTIONAL_LOCKS="0",GIT_TERMINAL_PROMPT="0",
               GIT_CONFIG_NOSYSTEM="1",GIT_CONFIG_GLOBAL=os.devnull)
    proc=subprocess.run(["git","--no-replace-objects","-C",str(root),*args],
                        env=env,capture_output=True,check=True,timeout=20,shell=False)
    require(len(proc.stdout)<=MAX_BYTES,"Git metadata exceeds bound")
    return proc.stdout


def donor_root(root,commit,tree):
    root=root.resolve(strict=True)
    require(Path(os.fsdecode(git(root,"rev-parse","--show-toplevel").rstrip(b"\n"))).resolve()==root,
            "expected donor checkout root")
    require(git(root,"rev-parse","--verify","HEAD").strip()==commit.encode("ascii")
            and git(root,"rev-parse","--verify","HEAD^{tree}").strip()==tree.encode("ascii"),
            "donor commit/tree mismatch")
    return root


def tree_entries(root,tree):
    out={}
    for record in git(root,"ls-tree","-rz",tree).split(b"\0"):
        if not record:
            continue
        meta,path=record.split(b"\t",1)
        mode,kind,oid=meta.decode("ascii").split()
        name=path.decode("utf-8")
        require(valid_path(name) and name not in out,"invalid donor tree path")
        out[name]=(mode,kind,oid)
    return out


def source_bytes(root,path,entries):
    require(valid_path(path) and path in entries,"path outside pinned inventory")
    file=root
    for part in path.split("/"):
        file=file/part
        require(not file.is_symlink(),"symlink in source path: "+path)
    require(file.is_file(),"source missing; expand sparse checkout: "+path)
    raw=bounded_read(file,MAX_SOURCE)
    require(blob(raw)==entries[path][2],"donor source bytes differ: "+path)
    return raw


def audit_checkout(root,catalogue,inventory,entries):
    commit,tree=catalogue["commit"],catalogue["tree"]
    root=donor_root(root,commit,tree)
    require(tree_entries(root,tree)==entries,"donor tree inventory differs")
    checked={}
    for claim in catalogue["claims"]:
        for ref in claim["sources"]:
            path=ref["path"]
            if path not in checked:
                raw=source_bytes(root,path,entries)
                checked[path]=(raw.decode("utf-8").splitlines(),sha(raw))
            lines,_=checked[path]
            require(ref["line"]<=len(lines) and lines[ref["line"]-1].strip()==ref["anchor"],
                    "source line anchor differs: "+path+":"+str(ref["line"]))
    donor_root(root,commit,tree)
    return {"repository":catalogue["repository"],"commit":commit,"tree":tree,
            "tracked_paths":len(inventory["entries"]),"claims":len(catalogue["claims"]),
            "anchors":sum(len(c["sources"]) for c in catalogue["claims"]),
            "sources":{p:{"blob":entries[p][2],"sha256":checked[p][1]} for p in sorted(checked)},
            "status":"SOURCE_ANCHORS_VERIFIED","authority":"NONE",
            "execution":"DONOR_NOT_EXECUTED","proof":"NOT_EVALUATED"}


def audit(root):
    c,i,entries,hashes=load()
    return {"schema":"qada-mine-audit-v1",**hashes,
            "tool_sha256":sha(bounded_read(Path(__file__))),
            "result":audit_checkout(root,c,i,entries)}


def verify_receipt(root,path):
    replay=canonical(audit(root))
    require(bounded_read(path)==replay,"audit receipt replay differs")
    return {"status":"PASS","receipt_sha256":sha(replay)}


def discover(entries,query,limit):
    terms=query.casefold().split()
    require(0<len(terms)<=12 and len(query)<=256 and 1<=limit<=200,"invalid discovery query")
    matches=[p for p in entries if all(t in p.casefold() for t in terms)]
    return {"total":len(matches),"paths":matches[:limit],"scope":"PATH_METADATA_ONLY"}


def dossier(catalogue,milestone):
    require(milestone in MILESTONES,"unknown milestone")
    return {"milestone":milestone,"commit":catalogue["commit"],
            "claims":[c for c in catalogue["claims"] if milestone in c["milestones"]],
            "authority":"NONE","qualification":"INDEPENDENT_EXECUTION_REQUIRED"}


def symbols(root,path,catalogue,entries):
    root=donor_root(root,catalogue["commit"],catalogue["tree"])
    raw=source_bytes(root,path,entries)
    text=raw.decode("utf-8")
    if path.endswith(".py"):
        # Parsing syntax is not importing, compiling to executable code or running it.
        result=[{"kind":type(n).__name__,"name":n.name,"line":n.lineno}
                for n in ast.walk(ast.parse(text,filename=path))
                if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef))]
        result.sort(key=lambda n:(n["line"],n["name"]))
    elif path.endswith(".md"):
        result=[{"kind":"heading","name":line.lstrip("# ").strip(),"line":i}
                for i,line in enumerate(text.splitlines(),1)
                if re.match(r"^#{1,6} ",line)]
    else:
        raise ValueError("symbols supports pinned Python or Markdown text only")
    require(len(result)<=4096,"symbol count exceeds bound")
    return {"path":path,"blob":entries[path][2],"sha256":sha(raw),
            "symbols":result,"authority":"NONE","scope":"STATIC_DISCOVERY_ONLY"}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="command",required=True)
    sub.add_parser("status")
    q=sub.add_parser("dossier")
    q.add_argument("milestone",choices=MILESTONES)
    q=sub.add_parser("discover")
    q.add_argument("query")
    q.add_argument("--limit",type=int,default=30)
    for name in ("audit","verify","symbols"):
        q=sub.add_parser(name)
        q.add_argument("--donor",type=Path,required=True)
        if name=="verify":
            q.add_argument("receipt",type=Path)
        elif name=="symbols":
            q.add_argument("path")
    args=parser.parse_args()
    try:
        c,i,entries,hashes=load()
        if args.command=="status":
            result={"repository":REPOSITORY,"commit":COMMIT,"tree":TREE,
                    "tracked_paths":len(entries),"claims":len(c["claims"]),
                    "source_files":len({r["path"] for x in c["claims"] for r in x["sources"]}),
                    "anchors":sum(len(x["sources"]) for x in c["claims"]),
                    "milestones":list(MILESTONES),"authority":"NONE",**hashes}
        elif args.command=="dossier":
            result=dossier(c,args.milestone)
        elif args.command=="discover":
            result=discover(entries,args.query,args.limit)
        elif args.command=="symbols":
            result=symbols(args.donor,args.path,c,entries)
        elif args.command=="verify":
            result=verify_receipt(args.donor,args.receipt)
        else:
            result=audit(args.donor)
        sys.stdout.buffer.write(canonical(result))
    except (ValueError,OSError,TypeError,KeyError,RecursionError,SyntaxError,
            subprocess.SubprocessError) as exc:
        parser.exit(1,f"QADA-MINE-001: {exc}\n")


if __name__=="__main__":
    main()
