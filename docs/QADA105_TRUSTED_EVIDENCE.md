# QADA-105 — The Trusted Evidence Kernel

Candidate on merged QADA-104 `82c9d35079e27340f85e1d3e023ab75dc35a445b`. Independent adaptation of
QEC v177.2 (27bbc798c4e38138ca5b0fff70b15c3271a1917d) Phase 621–623
contracts preserved in the [historical mirror](reference/qec/security/PHASE623_END_TO_END_ADVERSARIAL_TRIAL.md).
No donor code copied or executed. No existing decoder, experiment receipt,
or proof target changed.

## Scope

The only admitted effect is the fixed local TRUSTED_OBSERVATION_ACCEPTED
return value. No IRC listener, privileged execution, hardware access, or
sensitive disclosure. The caller must not treat a client hash as human
authentication. An operator constructs the immutable Authority independently:
operation, client, source/input/result byte hashes, policy hash, distinct
signer and issuer public keys, independently issued grant-body hash.
The fixed action and all identities are signed in domain-separated canonical
JSON bodies; the grant also binds the evidence hash. The claimant cannot
supply expected context, trusted keys or issuance authority. Exact envelope
membership, canonical bytes, bounded data and actual Ed25519 verification via
the established cryptography library are mandatory. A hash is byte identity,
not proof of scientific validity; the operator must independently select
trusted source/input/result and policy. The policy hash is an identity pin
for the single fixed operation, not a general policy language/firewall.

The optional cryptography backend is only required by this opt-in lane.
SQLite uses Python's standard library. No runtime dependency for existing
native executables. Local build/toolchain and Python environment are trusted.
The native decision command has fixed executable, decimal count and seven
boolean digits; its independent Python decision oracle must agree.

## Persistence

Explicit initialization creates a new ledger with an operator-chosen 64-hex
identity. Missing, invalid or mismatched ledgers never initialize implicitly.
The local database uses rollback journal DELETE and synchronous FULL.
Admission and revocation take BEGIN IMMEDIATE, reconstruct the bounded
canonical SHA-256 chain and derive consumed IDs and monotonic revocations,
invoke the native decision, append an event, and commit before returning
ALLOW. A crash before commit must roll back; a crash after commit but before
the acknowledgement can lose that effect, never intentionally retry it.
No distributed exactly-once delivery claim. Revocation applies to subsequent
admissions; it does not retract an earlier committed ALLOW.

All events share a fixed 256-record cap (including denials and revocations).
At saturation no admission is allowed, no history is evicted, and new
revocations cannot be recorded (the ledger already denies everything).
Receipt sequence and hashes detect corrupted or reordered interior records.
The chain is not signed, and a privileged writer or restoration of an older
valid database can defeat it. Require operator-controlled private directory,
trusted SQLite/filesystem honoring durability/locking, one ledger identity,
no external rollback, deletion, copying, or replacement. No remote storage,
untrusted filesystem, authenticated clock or rollback-resistant anchor.
Malformed history or storage failures raise errors without returning ALLOW.
Interrupted initialization requires operator recovery, not silent reset.

## Formal and adversarial gates

The executing SPARK package qec_trust_gate specifies local priority,
ALLOW prerequisites, append permission and bounded next count. It does not
prove cryptographic signatures, caller facts, history completeness, SQLite,
or end-to-end concurrency. Strict GNATprove and native tests are separate.

Tests use actual ephemeral Ed25519 keys, fixed signed inputs and real local
transactions: positive and replay, alternate valid bundle with same ID,
foreign grant/experiment, wrong client, forged flags/signatures, altered
artifact bytes/policy, four revocation subjects, saturation, chain tampering,
four concurrent processes, and abrupt process exit before and after commit.
These are applicable Phase 623 cases and new persistence trials, not a
reproduction of its IRC socket or channel-leak tests.

```sh
gprbuild -p -P qec_ada.gpr qec_trust_cli.adb
uv run --no-project --with cryptography python -m unittest discover -s tests -p test_qada105.py -v
gnatprove -P spark/qec_trust.gpr -u qec_trust_gate.adb --mode=all --level=2 --report=all --checks-as-errors=on --warnings=error --output=oneline -f
```

CI installs the optional distribution Ed25519 backend, records its version,
runs real sign/verify and rejects skipped trials. No private keys or
external source matrices retained in artifacts. Proof and trial reports
are per-run evidence; no success is claimed until exact-head CI executes.
