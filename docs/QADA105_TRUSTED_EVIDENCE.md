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
JSON bodies; the grant also binds the evidence hash. The ledger pins an independent operator Ed25519 public key at explicit
provisioning. Every admission requires an operator signature over the
ledger identity, exact expected context and capability hash; every
revocation requires a separate domain-separated operator signature over
ledger, subject and identity. A caller-supplied Authority alone is not
authorization. Only the pinned operator may approve context or revocation. Exact envelope
membership, canonical bytes, bounded data and actual Ed25519 verification via
the established cryptography library are mandatory. A hash is byte identity,
not proof of scientific validity; the operator must independently select
trusted source/input/result and policy. The policy hash is an identity pin
for the single fixed operation, not a general policy language/firewall.

The optional cryptography backend is only required by this opt-in lane.
SQLite uses Python's standard library. No runtime dependency for existing
native executables. Local build/toolchain and Python environment are trusted.
The native decision command has fixed executable, decimal count and bounded
boolean digits (eight for admission, two for revocation); its independent
Python decision oracle must agree.

## Persistence

Explicit initialization creates a new ledger with an operator-chosen 64-hex
identity and independent operator public key. Missing, invalid or mismatched
ledgers never initialize implicitly. Schema qada105-v2 rejects v1 ledgers;
no implicit migration or reset is provided.
The local database uses rollback journal DELETE and synchronous FULL.
Admission and revocation take BEGIN IMMEDIATE, reconstruct the bounded
canonical SHA-256 chain and derive consumed IDs and monotonic revocations,
verify the pinned operator approval, invoke the relevant native admission
or revocation decision, append only authorized state transitions, and
commit before returning ALLOW. Stored operator approvals are reverified
during history reconstruction. A crash before commit must roll back; a crash after commit but before
the acknowledgement can lose that effect, never intentionally retry it.
No distributed exactly-once delivery claim. Revocation applies to subsequent
admissions; it does not retract an earlier committed ALLOW.

Successful admissions and new authorized revocations share a fixed
256-record cap. Denials, replay attempts and idempotent revocations never
append or consume quota. Denials return a reason but no durable receipt;
this ledger is not a complete rejection audit. Request flooding can still
consume CPU/lock time; transport rate limits are outside this local API.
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

The executing SPARK package qec_trust_gate specifies local admission and
revocation priority, operator-authorization prerequisites, append permission
and bounded next count. Only ALLOW or REVOCATION_ACCEPTED consumes capacity. It does not
prove cryptographic signatures, caller facts, history completeness, SQLite,
or end-to-end concurrency. Strict GNATprove and native tests are separate.

Tests use actual ephemeral Ed25519 keys, fixed signed inputs and real local
transactions: positive and replay, alternate valid bundle with same ID,
foreign grant/experiment, wrong client, forged flags/signatures, altered
artifact bytes/policy, four revocation subjects, saturation, chain tampering,
four concurrent processes, abrupt process exit before and after commit,
self-signed authority, cross-ledger approval, unauthorized revocation,
and 257 rejected submissions followed by a successful admission.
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
