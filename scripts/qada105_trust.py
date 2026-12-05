# SPDX-License-Identifier: MPL-2.0
"""Local read-only evidence admission; operator owns authority and storage.

No remote transport, key generation, signing service or arbitrary execution.
Only the fixed observation acknowledgement may follow durable admission.
"""
from __future__ import annotations

from contextlib import closing
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess

ROOT = Path(__file__).resolve().parents[1]
BINARY = ROOT / "build/bin" / ("qec_trust_cli.exe" if os.name == "nt" else "qec_trust_cli")
CAPACITY = 256
MAX_BUNDLE = 32768
MAX_ARTIFACT = 8_000_000
ACTION = "trusted-observe"
NOTICE = "TRUSTED_OBSERVATION_ACCEPTED"
KINDS = ("operation", "signer", "capability", "policy")


def canonical(value):
    # Protocol uses only ASCII field names, hex identities and booleans.
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("ascii")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def hex_id(value, length=64):
    return (type(value) is str and len(value) == length
            and all(c in "0123456789abcdef" for c in value))


@dataclass(frozen=True)
class Authority:
    operation: str
    client: str
    source: str
    input: str
    result: str
    policy: str
    signer_key: bytes
    issuer_key: bytes
    capability: str

    def __post_init__(self):
        if not all(hex_id(v) for v in (
                self.operation, self.client, self.source, self.input,
                self.result, self.policy, self.capability)):
            raise ValueError("invalid trusted context identity")
        if (type(self.signer_key) is not bytes or len(self.signer_key) != 32
                or type(self.issuer_key) is not bytes or len(self.issuer_key) != 32
                or self.signer_key == self.issuer_key):
            raise ValueError("distinct trusted Ed25519 signer and issuer required")

    def context(self):
        return {"operation": self.operation, "client": self.client,
                "source": self.source, "input": self.input, "result": self.result,
                "policy": self.policy, "action": ACTION,
                "signer": digest(self.signer_key), "issuer": digest(self.issuer_key)}

    def identities(self):
        return {"operation": self.operation, "signer": digest(self.signer_key),
                "capability": self.capability, "policy": self.policy}


def evidence_body(context):
    return {"schema": "qec-ada.qada105.evidence.v1", "context": context}


def grant_body(context, evidence_hash):
    return {"schema": "qec-ada.qada105.grant.v1", "context": context,
            "evidence_sha256": evidence_hash}


def verified(authority, raw, source, inputs, result):
    """Real Ed25519 verification against independently pinned keys/grant."""
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

    if (type(raw) is not bytes or len(raw) > MAX_BUNDLE
            or any(type(v) is not bytes or len(v) > MAX_ARTIFACT
                   for v in (source, inputs, result))):
        return False
    if (digest(source), digest(inputs), digest(result)) != (
            authority.source, authority.input, authority.result):
        return False
    try:
        bundle = json.loads(raw.decode("ascii"))
        if canonical(bundle) != raw or type(bundle) is not dict or set(bundle) != {
                "evidence", "evidence_signature", "grant", "grant_signature"}:
            return False
        context = authority.context()
        evidence = canonical(evidence_body(context))
        grant = canonical(grant_body(context, digest(evidence)))
        if (canonical(bundle["evidence"]) != evidence
                or canonical(bundle["grant"]) != grant
                or digest(grant) != authority.capability):
            return False
        if not all(hex_id(bundle[k], 128) for k in (
                "evidence_signature", "grant_signature")):
            return False
        Ed25519PublicKey.from_public_bytes(authority.signer_key).verify(
            bytes.fromhex(bundle["evidence_signature"]), evidence)
        Ed25519PublicKey.from_public_bytes(authority.issuer_key).verify(
            bytes.fromhex(bundle["grant_signature"]), grant)
        return True
    except (ValueError, TypeError, UnicodeError, RecursionError, InvalidSignature):
        return False


def decision_oracle(used, flags):
    verified_flag, client, spent, op, signer, cap, policy = flags
    if used == CAPACITY:
        return "LEDGER_FULL"
    for condition, reason in (
            (not client, "WRONG_CLIENT"),
            (not verified_flag, "COMPOSITION_DENIED"),
            (spent, "REPLAYED_OPERATION"),
            (op, "REVOKED_OPERATION"), (signer, "REVOKED_SIGNER"),
            (cap, "REVOKED_CAPABILITY"), (policy, "REVOKED_POLICY")):
        if condition:
            return reason
    return "ALLOW"


def native_decision(used, flags):
    if (type(used) is not int or not 0 <= used <= CAPACITY
            or len(flags) != 7 or any(type(v) is not bool for v in flags)):
        raise ValueError("invalid admission state")
    encoded = "".join("1" if v else "0" for v in flags)
    p = subprocess.run(
        ["qec_trust_cli", str(used), encoded], executable=str(BINARY),
        cwd=ROOT, shell=False, capture_output=True, text=True,
        timeout=10, check=False)
    expected = decision_oracle(used, flags)
    append = used < CAPACITY
    next_count = used + int(append)
    if (p.returncode or p.stderr or p.stdout.split() != [
            expected, "TRUE" if append else "FALSE", str(next_count)]):
        raise ValueError("native trust decision disagreement")
    # Use the native returned decision after independent agreement.
    reason, write, count = p.stdout.split()
    return reason, write == "TRUE", int(count)


def connect(path):
    # No implicit creation on admission or recovery. Trusted local directory.
    path = Path(path)
    if path.is_symlink() or not path.is_file():
        raise ValueError("ledger must already exist as a regular file")
    db = sqlite3.connect(path.resolve().as_uri() + "?mode=rw",
                         uri=True, isolation_level=None, timeout=15)
    try:
        db.execute("PRAGMA synchronous=FULL")
        if db.execute("PRAGMA journal_mode").fetchone() != ("delete",):
            raise ValueError("unexpected ledger journal mode")
        return db
    except BaseException:
        db.close()
        raise


def initialize(path, ledger_id):
    """Explicit one-time operator provisioning. Never resets an existing file."""
    if not hex_id(ledger_id):
        raise ValueError("invalid ledger identity")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    os.close(fd)
    # An interrupted initialization leaves a fail-closed incomplete ledger.
    with closing(connect(path)) as db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE meta (id TEXT NOT NULL, schema TEXT NOT NULL)")
        db.execute("INSERT INTO meta VALUES (?, ?)", (ledger_id, "qada105-v1"))
        db.execute("CREATE TABLE events (seq INTEGER PRIMARY KEY, payload BLOB NOT NULL, hash TEXT NOT NULL)")
        db.commit()


def flags_for(ids, checked, client, spent, revoked):
    return (checked, client, ids["operation"] in spent,
            *(ids[k] in revoked[k] for k in KINDS))


def history(db, ledger_id):
    """Validate the bounded event chain and derive state; never trust a cache."""
    if not hex_id(ledger_id) or db.execute("SELECT id, schema FROM meta LIMIT 2").fetchall() != [
            (ledger_id, "qada105-v1")]:
        raise ValueError("ledger identity/schema mismatch")
    rows = db.execute("SELECT seq,payload,hash FROM events ORDER BY seq LIMIT ?",
                      (CAPACITY + 1,)).fetchall()
    if len(rows) > CAPACITY:
        raise ValueError("ledger exceeds capacity")
    previous = ledger_id
    spent, revoked = set(), {k: set() for k in KINDS}
    for seq, (stored_seq, raw, sha) in enumerate(rows, 1):
        if (stored_seq != seq or type(raw) is not bytes or len(raw) > 2048
                or digest(raw) != sha):
            raise ValueError("ledger record integrity mismatch")
        event = json.loads(raw.decode("ascii"))
        if (type(event) is not dict or canonical(event) != raw
                or event.get("seq") != seq or event.get("previous") != previous):
            raise ValueError("ledger sequence/chain mismatch")
        if event.get("kind") == "revoke":
            if (set(event) != {"seq", "previous", "kind", "subject", "identity"}
                    or event["subject"] not in KINDS or not hex_id(event["identity"])
                    or event["identity"] in revoked[event["subject"]]):
                raise ValueError("invalid revocation record")
            revoked[event["subject"]].add(event["identity"])
        elif event.get("kind") == "admit":
            if set(event) != {"seq", "previous", "kind", "ids", "verified",
                             "client_matches", "reason"}:
                raise ValueError("invalid admission record")
            ids = event["ids"]
            if (type(ids) is not dict or set(ids) != set(KINDS)
                    or not all(hex_id(v) for v in ids.values())
                    or type(event["verified"]) is not bool
                    or type(event["client_matches"]) is not bool):
                raise ValueError("invalid recorded admission identities")
            flags = flags_for(ids, event["verified"], event["client_matches"], spent, revoked)
            if event["reason"] != decision_oracle(seq - 1, flags):
                raise ValueError("invalid recorded admission decision")
            if event["reason"] == "ALLOW":
                spent.add(ids["operation"])
        else:
            raise ValueError("unknown ledger event")
        previous = sha
    return len(rows), previous, spent, revoked


def append_event(db, used, previous, event):
    if not 0 <= used < CAPACITY:
        raise ValueError("ledger full")
    data = {"seq": used + 1, "previous": previous, **event}
    raw = canonical(data)
    sha = digest(raw)
    db.execute("INSERT INTO events VALUES (?, ?, ?)", (used + 1, raw, sha))
    return {**data, "sha256": sha}


def admit(path, ledger_id, authority, client, raw, source, inputs, result):
    """One local acknowledgement only after the ALLOW event commits."""
    if type(authority) is not Authority:
        raise ValueError("operator authority required")
    checked = verified(authority, raw, source, inputs, result)
    matches = hex_id(client) and client == authority.client
    ids = authority.identities()
    with closing(connect(path)) as db:
        db.execute("BEGIN IMMEDIATE")
        used, previous, spent, revoked = history(db, ledger_id)
        flags = flags_for(ids, checked, matches, spent, revoked)
        reason, write, count = native_decision(used, flags)
        receipt = None
        if write:
            receipt = append_event(db, used, previous, {
                "kind": "admit", "ids": ids, "verified": checked,
                "client_matches": matches, "reason": reason})
            if receipt["seq"] != count:
                raise ValueError("native ledger count disagreement")
        db.commit()
    # No ALLOW is observable before successful transaction commit.
    return {"reason": reason, "receipt": receipt,
            "notice": NOTICE if reason == "ALLOW" else None}


def revoke(path, ledger_id, subject, identity):
    """Trusted operator only; monotonic, idempotent, no eviction/reset API."""
    if subject not in KINDS or not hex_id(identity):
        raise ValueError("invalid revocation")
    with closing(connect(path)) as db:
        db.execute("BEGIN IMMEDIATE")
        used, previous, _, revoked = history(db, ledger_id)
        if identity in revoked[subject]:
            db.commit()
            return None
        receipt = append_event(db, used, previous, {
            "kind": "revoke", "subject": subject, "identity": identity})
        db.commit()
        return receipt


def audit(path, ledger_id):
    with closing(connect(path)) as db:
        db.execute("BEGIN")
        used, previous, spent, revoked = history(db, ledger_id)
        db.commit()
    return {"events": used, "head_sha256": previous,
            "spent": sorted(spent), "revoked": {k: sorted(v) for k, v in revoked.items()},
            "saturated": used == CAPACITY}
