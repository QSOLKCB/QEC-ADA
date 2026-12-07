#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""QADA-303: bounded local diagnostic history; never recovery authority."""
from __future__ import annotations

import argparse
from contextlib import contextmanager, closing
import fcntl
from functools import lru_cache, wraps
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import sys
import time

import qada300_persistence as diagnostic
import qada301_compensator as publication

ROOT = Path(__file__).resolve().parents[1]
BASELINE = "5afc39c459bda894c11ed57b85fea9480ddaa92d"
SOURCES = ("scripts/qada303_archive.py", "scripts/qada300_persistence.py",
           "scripts/qada301_compensator.py", "tests/test_qada303.py",
           "research/QADA303_PROTOCOL.md")
canonical, sha = diagnostic.canonical, diagnostic.sha
git, git_id = diagnostic.git, diagnostic.git_id
MAX_ROWS = 2048
MAX_RECORD = 4096
MAX_FILE = 32*1024*1024
PAGE_SIZE = 4096
MAX_PAGES = 8192
MAX_BATCH = 512
MAX_QUERIES = 256
MAX_RECEIPT = 65_536
VERSION = 1
APPLICATION_ID = 0x51413333
FAMILIES = ("period2", "period3", "iid", "burst")
PER_FAMILY = 64
MODEL = "qada303-binary-history-v1"
NOTE_STATES = ("NEGATIVE", "REFUSED", "UNKNOWN")
TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,95}")
HEX = re.compile(r"[0-9a-f]{64}")
SCHEMA = (
    "CREATE TABLE meta (id INTEGER PRIMARY KEY CHECK(id=1), binding BLOB NOT NULL, "
    "count INTEGER NOT NULL, root TEXT NOT NULL)",
    "CREATE TABLE records (id TEXT PRIMARY KEY NOT NULL, bucket TEXT NOT NULL, "
    "observation BLOB NOT NULL, body BLOB NOT NULL, digest TEXT NOT NULL)",
    "CREATE INDEX observations ON records(bucket, id)",
)

_loaded_bytes = Path(__file__).read_bytes()
_loaded_code = sys._getframe().f_code
if compile(_loaded_bytes, _loaded_code.co_filename, "exec",
           dont_inherit=True, optimize=sys.flags.optimize) != _loaded_code:
    raise RuntimeError("QADA-303 executing code differs from source snapshot")
LOADED_SHA = sha(_loaded_bytes)
del _loaded_bytes, _loaded_code


def demand(ok, message):
    if not ok:
        raise ValueError(message)


def source_snapshot():
    commit = git_id("HEAD")
    tree = git_id(commit + "^{tree}")
    hashes = {}
    for path in SOURCES:
        raw = (ROOT/path).read_bytes()
        demand(raw == git("cat-file", "blob", commit + ":" + path),
               "source differs from committed snapshot: " + path)
        hashes[path] = sha(raw)
    demand(hashes[SOURCES[0]] == LOADED_SHA
           and hashes[SOURCES[1]] == diagnostic._LOADED_SHA256
           and hashes[SOURCES[2]] == publication.LOADED_SHA,
           "loaded source mismatch")
    demand(git_id("HEAD") == commit, "Git HEAD changed")
    return {"commit": commit, "tree": tree, "source_sha256": hashes}


def binding(project="QEC-ADA"):
    demand(type(project) is str and TOKEN.fullmatch(project), "invalid project")
    snapshot = source_snapshot()
    return {"schema": "qada303-archive-v1", "project": project,
            "source": snapshot, "model": MODEL,
            "model_sha256": sha(canonical({"algorithm": MODEL,
                                         "source_sha256": snapshot["source_sha256"]})),
            "fault_model": "synthetic-binary-perturbations",
            "workload": "qada303-history-and-query-v1",
            "horizon": 12, "alphabet": "01"}


def require_binding(bind):
    demand(type(bind) is dict and type(bind.get("project")) is str,
           "archive binding mismatch")
    demand(canonical(bind) == canonical(binding(bind["project"])),
           "archive binding mismatch; stale or incompatible model/source/project")


def lock_path():
    # Common Git directory: all cooperating worktrees share one lock inode.
    common = git("rev-parse", "--path-format=absolute",
                 "--git-common-dir").decode("utf-8").rstrip("\n")
    demand(Path(common).is_absolute(), "Git common directory is not absolute")
    return Path(common)/"qada303-source.lock"


@contextmanager
def source_write_lock():
    # Advisory lock: ordinary Git and editors do not automatically honor it.
    fd = os.open(lock_path(), os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    try:
        demand(stat.S_ISREG(os.fstat(fd).st_mode), "source lock is not regular")
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise ValueError("source update or archive write already active") from exc
        try:
            yield
        finally:
            fcntl.flock(fd, fcntl.LOCK_UN)
    finally:
        os.close(fd)


def guarded_write(operation):
    @wraps(operation)
    def guarded(path, bind, *args, **kwargs):
        with source_write_lock():
            require_binding(bind)
            result = operation(path, bind, *args, **kwargs)
            # Detect observed noncooperating drift after commit/publication.
            # Do not imply rollback or delete an already committed artifact.
            try:
                require_binding(bind)
            except (ValueError, OSError) as exc:
                raise ValueError("write completed under recorded source binding; "
                                 "live source changed or cannot be verified; "
                                 "preserve and audit the artifact") from exc
            return result
    return guarded


def validate_tape(tape):
    diagnostic.validate(tape)
    return tape


def observation_bytes(tape):
    return canonical(validate_tape(tape))


def bucket_for(raw):
    return sha(raw)


def generator(family, index, split):
    demand(family in FAMILIES and type(index) is int and 0 <= index < PER_FAMILY
           and split in ("history", "query"), "invalid generator identity")
    raw = bytes.fromhex(sha(f"qada303-v1:{split}:{family}:{index}".encode("ascii")))
    if family in ("period2", "period3"):
        period = int(family[-1])
        phase = raw[0] % period
        return "".join(str(int(i % period == phase)) for i in range(12))
    if family == "burst":
        start = raw[0] % 10
        return "".join(str(int(start <= i < start+3)) for i in range(12))
    return "".join(str(v % 2) for v in raw[:12])


@lru_cache(maxsize=256)
def history_bytes(family, index):
    tape = generator(family, index, "history")
    evidence = {"generator": MODEL, "split": "history", "family": family,
                "index": index, "tape": tape, "diagnostic": diagnostic.diagnose(tape)}
    return canonical({"id": f"history:{family}:{index:03d}", "kind": "SYNTHETIC_REPLAY",
                      "tape": tape, "status": "VERIFIED_HISTORICAL",
                      "label": family, "evidence_sha256": sha(canonical(evidence)),
                      "family": family, "index": index})


def history_records():
    return [json.loads(history_bytes(family, index))
            for family in FAMILIES for index in range(PER_FAMILY)]


def note(ident, tape, status, evidence_sha256):
    demand(type(ident) is str and TOKEN.fullmatch(ident) and len(ident) <= 90,
           "invalid note identity")
    record = {"id": "note:" + ident, "kind": "OPERATOR_NOTE",
              "tape": tape, "status": status, "label": None,
              "evidence_sha256": evidence_sha256}
    validate_record(record)
    return record


def validate_record(record):
    demand(type(record) is dict, "invalid record object")
    ident = record.get("id")
    demand(type(ident) is str and TOKEN.fullmatch(ident), "invalid record identity")
    validate_tape(record.get("tape"))
    digest = record.get("evidence_sha256")
    demand(type(digest) is str and HEX.fullmatch(digest), "invalid evidence digest")
    raw = canonical(record)
    demand(len(raw) <= MAX_RECORD, "record exceeds bound")
    if record.get("kind") == "SYNTHETIC_REPLAY":
        # Regenerate the entire historical record, not just its claimed hash.
        demand(raw == history_bytes(record.get("family"), record.get("index")),
               "historical record replay mismatch")
    elif record.get("kind") == "OPERATOR_NOTE":
        demand(set(record) == {"id", "kind", "tape", "status", "label",
                              "evidence_sha256"} and ident.startswith("note:")
               and len(ident) > 5 and TOKEN.fullmatch(ident[5:])
               and record["status"] in NOTE_STATES and record["label"] is None,
               "invalid unverified operator note")
    else:
        raise ValueError("unknown record kind")
    return raw


def row_for(record):
    raw = validate_record(record)
    observation = observation_bytes(record["tape"])
    return (record["id"], bucket_for(observation), observation, raw, sha(raw))


def root_for(bind, rows):
    return sha(canonical({"binding_sha256": sha(canonical(bind)),
                          "records": [[row[0], row[4]]
                                      for row in sorted(rows, key=lambda row: row[0])]}))


def connect(path, write):
    path = Path(path)
    demand(path.is_file() and not path.is_symlink(), "archive missing or not regular")
    demand(path.stat().st_size <= MAX_FILE, "archive exceeds file bound")
    mode = "rw" if write else "ro"
    db = sqlite3.connect(path.resolve(strict=True).as_uri()+"?mode="+mode,
                         uri=True, timeout=5, isolation_level=None)
    try:
        db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 16_384)
        db.execute("PRAGMA trusted_schema=OFF")
        demand(db.execute("PRAGMA journal_mode").fetchone() == ("delete",),
               "unsupported journal mode")
        if write:
            db.execute("PRAGMA synchronous=FULL")
            demand(db.execute("PRAGMA synchronous").fetchone() == (2,),
                   "cannot establish synchronous mode")
        else:
            db.execute("PRAGMA query_only=ON")
        page_count = db.execute("PRAGMA page_count").fetchone()[0]
        if write and page_count == 0:
            db.execute("PRAGMA page_size=4096")
        page_size = db.execute("PRAGMA page_size").fetchone()[0]
        demand(page_size == PAGE_SIZE, "unsupported archive page size")
        demand(0 <= page_count <= MAX_PAGES
               and page_size*page_count <= MAX_FILE, "archive exceeds page bound")
        if write:
            demand(db.execute("PRAGMA max_page_count=8192").fetchone()
                   == (MAX_PAGES,), "cannot set page bound")
        return db
    except BaseException:
        db.close()
        raise


@contextmanager
def transaction(db, write=False):
    db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
    try:
        yield
        db.execute("COMMIT")
    except BaseException:
        if db.in_transaction:
            db.execute("ROLLBACK")
        raise


def check_schema(db):
    demand(db.execute("PRAGMA application_id").fetchone() == (APPLICATION_ID,)
           and db.execute("PRAGMA user_version").fetchone() == (VERSION,),
           "unsupported archive schema; explicit migration required")
    actual = db.execute(
        "SELECT sql FROM sqlite_schema WHERE name NOT GLOB 'sqlite_*' ORDER BY sql"
    ).fetchall()
    demand(actual == [(s,) for s in sorted(SCHEMA)], "unexpected archive schema")


@guarded_write
def provision(path, bind):
    path = Path(path)
    require_binding(bind)
    # Never recreate or overwrite a missing/corrupt historical archive implicitly.
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(fd)
    with closing(connect(path, True)) as db:
        with transaction(db, True):
            # PRAGMA assignments do not support SQL value placeholders.
            # Fixed schema constants, not interpolated or caller-controlled SQL.
            db.execute("PRAGMA application_id=1363227443")
            db.execute("PRAGMA user_version=1")
            for statement in SCHEMA:
                db.execute(statement)
            db.execute("INSERT INTO meta VALUES (1,?,?,?)",
                       (canonical(bind), 0, root_for(bind, [])))
            require_binding(bind)
    directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)


def audit_rows(db, bind, expected_root=None):
    check_schema(db)
    # Full check, not quick_check: verify table/index consistency before
    # trusting an indexed lookup to return every matching record.
    demand(db.execute("PRAGMA integrity_check(1)").fetchall() == [("ok",)],
           "archive SQLite integrity check failed")
    meta = db.execute("SELECT id,binding,count,root FROM meta LIMIT 2").fetchall()
    demand(len(meta) == 1 and meta[0][0] == 1
           and meta[0][1] == canonical(bind),
           "archive binding mismatch; stale or incompatible model/source/project")
    count, root = meta[0][2:]
    demand(type(count) is int and 0 <= count <= MAX_ROWS
           and type(root) is str and HEX.fullmatch(root), "invalid archive metadata")
    # Bound each SQLite value before materializing rows into Python.
    bad = db.execute("SELECT 1 FROM records WHERE length(id)>96 OR "
                     "length(bucket)!=64 OR length(observation)!=15 OR "
                     "length(body)>4096 OR length(digest)!=64 LIMIT 1").fetchone()
    demand(bad is None, "archive record size mismatch")
    rows = db.execute(
        "SELECT id,bucket,observation,body,digest FROM records ORDER BY id LIMIT ?",
        (MAX_ROWS+1,)).fetchall()
    demand(len(rows) == count, "archive row count mismatch")
    for row in rows:
        raw = row[3]
        demand(type(raw) is bytes and len(raw) <= MAX_RECORD,
               "invalid stored record bytes")
        try:
            record = json.loads(raw)
        except (ValueError, RecursionError) as exc:
            raise ValueError("invalid stored record JSON") from exc
        demand(row == row_for(record), "archive record identity mismatch")
    demand(root == root_for(bind, rows), "archive root mismatch")
    if expected_root is not None:
        demand(type(expected_root) is str and HEX.fullmatch(expected_root)
               and root == expected_root, "external archive root mismatch")
    return rows, root


@guarded_write
def append(path, bind, records):
    demand(type(records) in (list, tuple) and 0 < len(records) <= MAX_BATCH,
           "batch exceeds bound")
    require_binding(bind)
    incoming = [row_for(record) for record in records]
    with closing(connect(path, True)) as db:
        with transaction(db, True):
            rows, _ = audit_rows(db, bind)
            known = {row[0]: row for row in rows}
            added = 0
            for row in incoming:
                if row[0] in known:
                    demand(known[row[0]] == row, "immutable record conflict")
                    continue
                demand(len(known) < MAX_ROWS, "archive capacity reached")
                db.execute("INSERT INTO records VALUES (?,?,?,?,?)", row)
                known[row[0]] = row
                added += 1
            root = root_for(bind, known.values())
            db.execute("UPDATE meta SET count=?,root=? WHERE id=1", (len(known),root))
            require_binding(bind)
            return {"added": added, "count": len(known), "root": root}


@contextmanager
def read_snapshot(path, bind, expected_root=None):
    require_binding(bind)
    with closing(connect(path, False)) as db:
        with transaction(db):
            rows, root = audit_rows(db, bind, expected_root)
            yield db, rows, root
            require_binding(bind)


def describe(bucket_rows, raw):
    matches = [json.loads(row[3]) for row in bucket_rows if row[2] == raw]
    labels = sorted({r["label"] for r in matches if r["label"] is not None})
    statuses = sorted({r["status"] for r in matches})
    if not matches:
        status = "UNKNOWN"
    elif len(labels) > 1 or len(statuses) > 1:
        status = "AMBIGUOUS"
    elif statuses == ["VERIFIED_HISTORICAL"]:
        status = "HISTORICAL_MATCH"
    else:
        status = statuses[0]
    return {"status": status, "labels": labels, "records": matches,
            "hash_aliases": len(bucket_rows)-len(matches),
            "authority": "NONE"}


def indexed_lookup(db, tape):
    raw = observation_bytes(tape)
    rows = db.execute(
        "SELECT id,bucket,observation,body,digest FROM records WHERE bucket=? "
        "ORDER BY id LIMIT ?", (bucket_for(raw),MAX_ROWS+1)).fetchall()
    demand(len(rows) <= MAX_ROWS, "query exceeds bound")
    return describe(rows, raw)


def scan_lookup(rows, tape):
    # Independent reference: scan every validated record's logical tape,
    # not the index, observation byte column, or production describe().
    # The bucket function is shared only to model deliberate hash collisions.
    diagnostic.validate(tape)
    query_bucket = bucket_for(canonical(tape))
    records = []
    aliases = 0
    for row in rows:
        record = json.loads(row[3])
        if record["tape"] == tape:
            records.append(record)
        elif row[1] == query_bucket:
            aliases += 1
    records.sort(key=lambda record: record["id"])
    labels = sorted(set(record["label"] for record in records
                        if record["label"] is not None))
    if not records:
        result_status = "UNKNOWN"
    else:
        first_status = records[0]["status"]
        if any(record["status"] != first_status for record in records[1:]) or len(labels) > 1:
            result_status = "AMBIGUOUS"
        elif first_status == "VERIFIED_HISTORICAL":
            result_status = "HISTORICAL_MATCH"
        else:
            result_status = first_status
    return {"status": result_status, "labels": labels, "records": records,
            "hash_aliases": aliases, "authority": "NONE"}


def lookup(path, bind, tape, expected_root=None):
    with read_snapshot(path, bind, expected_root) as (db, _, root):
        return {"root": root, "result": indexed_lookup(db, tape)}


def benchmark(path, bind):
    # Disjoint generator namespace; no query truth is fed into matching.
    tapes = [generator(family, index, "query")
             for family in FAMILIES for index in range(32)]
    demand(len(tapes) <= MAX_QUERIES, "query cohort exceeds bound")
    started = time.perf_counter_ns()
    with read_snapshot(path, bind) as (db, rows, root):
        opened = time.perf_counter_ns()
        first = indexed_lookup(db, tapes[0])
        first_done = time.perf_counter_ns()
        indexed = [indexed_lookup(db,tape) for tape in tapes]
        indexed_done = time.perf_counter_ns()
        scanned = [scan_lookup(rows,tape) for tape in tapes]
        scanned_done = time.perf_counter_ns()
        demand(indexed == scanned and first == indexed[0], "lookup parity mismatch")
        counts = {}
        for result in indexed:
            status = result["status"]
            counts[status] = counts.get(status,0)+1
        semantic = {"root": root, "records": len(rows), "queries": len(tapes),
                    "query_sha256": sha(canonical(tapes)),
                    "result_sha256": sha(canonical(indexed)),
                    "status_counts": counts, "exact_scan_parity": True}
    return {"schema": "qada303-benchmark-v1", "baseline": BASELINE,
            "binding": bind, "semantic": semantic,
            "semantic_sha256": sha(canonical(semantic)),
            "provenance": diagnostic.execution_provenance(bind["source"]),
            "sqlite_version": sqlite3.sqlite_version,
            "observations_ns": {"open_and_audit": opened-started,
                                "first_indexed_query": first_done-opened,
                                "warm_indexed_batch": indexed_done-first_done,
                                "memory_scan_batch": scanned_done-indexed_done},
            "claim": "single local measurement; no speed or recovery authority"}


@guarded_write
def create_benchmark_receipt(path, bind, destination):
    report = benchmark(path, bind)
    raw = canonical(report)
    demand(len(raw) <= MAX_RECEIPT, "benchmark receipt exceeds bound")
    demand(destination.name not in ("", ".", ".."), "expected receipt filename")
    directory = os.open(destination.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fd, name = publication.open_temp(directory)
        try:
            with os.fdopen(fd,"wb") as stream:
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
            require_binding(bind)
            os.link(name, destination.name, src_dir_fd=directory,
                    dst_dir_fd=directory, follow_symlinks=False)
            try:
                os.fsync(directory)
            except OSError as exc:
                raise OSError("benchmark receipt published; directory durability unconfirmed") from exc
        finally:
            try:
                os.unlink(name, dir_fd=directory)
            except OSError as exc:
                print(f"QADA-303: warning: temporary cleanup failed: {exc}",
                      file=sys.stderr)
    finally:
        os.close(directory)
    return {"receipt_sha256": sha(raw), "semantic_sha256": report["semantic_sha256"]}


def verify_benchmark_receipt(path, bind, receipt_path):
    with receipt_path.open("rb") as stream:
        raw = stream.read(MAX_RECEIPT+1)
    demand(len(raw) <= MAX_RECEIPT, "benchmark receipt exceeds bound")
    record = json.loads(raw)
    demand(type(record) is dict and canonical(record) == raw,
           "noncanonical benchmark receipt")
    current = benchmark(path, bind)
    demand(set(record) == set(current), "benchmark receipt schema mismatch")
    diagnostic.validate_provenance(record["provenance"],bind["source"])
    timings = record["observations_ns"]
    demand(type(timings) is dict and set(timings) == set(current["observations_ns"])
           and all(type(v) is int and 0 <= v < 2**63 for v in timings.values()),
           "invalid timing observations")
    demand(type(record["sqlite_version"]) is str
           and 0 < len(record["sqlite_version"]) <= 64, "invalid SQLite version")
    # Descriptive historical observations are not independently authenticated.
    for key in ("observations_ns","provenance","sqlite_version"):
        current[key] = record[key]
    demand(canonical(current) == raw, "benchmark semantic replay mismatch")
    return {"receipt_sha256": sha(raw), "semantic_sha256": record["semantic_sha256"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", default="QEC-ADA")
    sub = parser.add_subparsers(dest="command", required=True)
    for command in ("init", "load-history", "benchmark"):
        sub.add_parser(command).add_argument("database", type=Path)
    audit = sub.add_parser("audit")
    audit.add_argument("database", type=Path)
    audit.add_argument("--expected-root")
    for command in ("create-receipt","verify-receipt"):
        receipt = sub.add_parser(command)
        receipt.add_argument("database", type=Path)
        receipt.add_argument("receipt", type=Path)
    query = sub.add_parser("lookup")
    query.add_argument("database", type=Path)
    query.add_argument("tape")
    query.add_argument("--expected-root")
    add = sub.add_parser("note")
    add.add_argument("database", type=Path)
    add.add_argument("id")
    add.add_argument("tape")
    add.add_argument("status", choices=NOTE_STATES)
    add.add_argument("evidence_sha256")
    args = parser.parse_args()
    try:
        bind = binding(args.project)
        path = args.database
        if args.command == "init":
            provision(path, bind)
            result = {"root": root_for(bind, []), "binding": bind}
        elif args.command == "load-history":
            result = append(path,bind,history_records())
        elif args.command == "audit":
            with read_snapshot(path, bind, args.expected_root) as (_, rows, root):
                result = {"root": root, "records": len(rows), "binding": bind}
        elif args.command == "lookup":
            result = lookup(path,bind,args.tape,args.expected_root)
        elif args.command == "note":
            result = append(path,bind,[note(args.id,args.tape,args.status,
                                            args.evidence_sha256)])
        elif args.command == "create-receipt":
            result = create_benchmark_receipt(path,bind,args.receipt)
        elif args.command == "verify-receipt":
            result = verify_benchmark_receipt(path,bind,args.receipt)
        else:
            result = benchmark(path,bind)
        print(canonical(result).decode("ascii"),end="")
    except (ValueError, OSError, sqlite3.Error, TypeError, RecursionError) as exc:
        parser.exit(1, f"QADA-303: REFUSED: {exc}\n")


if __name__ == "__main__":
    main()
