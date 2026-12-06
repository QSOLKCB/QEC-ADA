# SPDX-License-Identifier: MPL-2.0
"""Local research checkpoint journal; not the signed QADA-105 trust ledger."""
from contextlib import closing
import hashlib
import os
from pathlib import Path
import sqlite3

LIMIT=1200


def require(ok,msg):
    if not ok:
        raise ValueError(msg)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def open_existing(path):
    path=Path(path).resolve(strict=True)
    require(path.is_file(),"journal is not a regular file")
    c=sqlite3.connect(path.as_uri()+"?mode=rw",uri=True,timeout=10,
                      isolation_level=None)
    try:
        require(c.execute("PRAGMA journal_mode").fetchone()==("delete",),
                "unexpected journal mode")
        c.execute("PRAGMA synchronous=FULL")
        require(c.execute("PRAGMA synchronous").fetchone()==(2,),"synchronous mode")
        return c
    except BaseException:
        c.close()
        raise


def provision(path,binding):
    path=Path(path)
    fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    os.close(fd)
    with closing(open_existing(path)) as c:
        c.execute("BEGIN IMMEDIATE")
        try:
            c.execute("CREATE TABLE metadata (binding TEXT NOT NULL)")
            c.execute("INSERT INTO metadata VALUES (?)",(binding,))
            c.execute("""CREATE TABLE jobs (
                id INTEGER PRIMARY KEY CHECK(id BETWEEN 1 AND 1200),
                snapshot BLOB NOT NULL, snapshot_sha TEXT NOT NULL,
                result BLOB, result_sha TEXT,
                CHECK ((result IS NULL) = (result_sha IS NULL)))""")
            c.execute("COMMIT")
        except BaseException:
            c.execute("ROLLBACK")
            raise


def check_binding(c,binding):
    require(c.execute("SELECT binding FROM metadata").fetchall()==[(binding,)],
            "journal binding mismatch")


def stage(c,binding,ident,snapshot):
    require(type(ident) is int and 1<=ident<=LIMIT and
            type(snapshot) is bytes and 0<len(snapshot)<=4096,"snapshot bounds")
    c.execute("BEGIN IMMEDIATE")
    try:
        check_binding(c,binding)
        row=c.execute("SELECT snapshot,snapshot_sha FROM jobs WHERE id=?",(ident,)).fetchone()
        if row is None:
            previous=c.execute("SELECT COALESCE(MAX(id),0),COUNT(*) FROM jobs").fetchone()
            require(previous==(ident-1,ident-1),"nonmonotone checkpoint")
            require(c.execute("SELECT COUNT(*) FROM jobs WHERE result IS NULL").fetchone()==(0,),
                    "previous checkpoint pending")
            c.execute("INSERT INTO jobs(id,snapshot,snapshot_sha) VALUES (?,?,?)",
                      (ident,snapshot,digest(snapshot)))
            status="STAGED"
        else:
            require(row==(snapshot,digest(snapshot)),"immutable checkpoint mismatch")
            status="EXISTING"
        c.execute("COMMIT")
        return status
    except BaseException:
        c.execute("ROLLBACK")
        raise


def finish(c,binding,ident,snapshot,result,interrupt=False):
    require(type(ident) is int and 1<=ident<=LIMIT and
            type(snapshot) is bytes and 0<len(snapshot)<=4096 and
            type(result) is bytes and 0<len(result)<=4096,"result bounds")
    c.execute("BEGIN IMMEDIATE")
    try:
        check_binding(c,binding)
        row=c.execute("SELECT snapshot,snapshot_sha,result,result_sha FROM jobs WHERE id=?",
                      (ident,)).fetchone()
        require(row is not None and row[:2]==(snapshot,digest(snapshot)),
                "unverified checkpoint")
        if row[2] is None:
            c.execute("UPDATE jobs SET result=?,result_sha=? WHERE id=?",
                      (result,digest(result),ident))
            status="COMMITTED"
        else:
            require(row[2:]==(result,digest(result)),"immutable result mismatch")
            status="EXISTING"
        if interrupt:
            raise InterruptedError("injected precommit interruption")
        c.execute("COMMIT")
        return status
    except BaseException:
        c.execute("ROLLBACK")
        raise


def audit(c,binding,records,allow_prefix=False):
    check_binding(c,binding)
    rows=c.execute("SELECT id,snapshot,snapshot_sha,result,result_sha FROM jobs ORDER BY id").fetchall()
    require(len(rows)<=len(records) and (allow_prefix or len(rows)==len(records)),
            "journal length mismatch")
    for n,row in enumerate(rows):
        snapshot,result=records[n]
        require(row[:3]==(n+1,snapshot,digest(snapshot)),"checkpoint replay mismatch")
        if row[3] is None:
            require(allow_prefix and n==len(rows)-1,"unexpected pending checkpoint")
        else:
            require(row[3:]==(result,digest(result)),"result replay mismatch")
    return len(rows)
