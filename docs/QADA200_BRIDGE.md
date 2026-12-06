# QADA-200 — The Bridge (implementation candidate)

Independently authored, bounded, read-only structural research adapter,
inspired by Marc Brendecke's QAM/MML/MMA handoff. This is a local schema,
not a compatible implementation of the donor's qsc-framework-interface/2,
not a tensor calculus engine and not a native proof or trust authority.

## Reproduction

Python standard library only (3.10+), from repository root:

```sh
uv run --no-project python scripts/verify_qada200_sources.py
uv run --no-project python -m unittest discover -s tests -p test_qada200.py -v
out="$(mktemp -d)"
uv run --no-project python scripts/qada200_bridge.py create fixtures/qada200/context.json fixtures/qada200/continue.json "$out/receipt.json"
uv run --no-project python scripts/qada200_bridge.py verify fixtures/qada200/context.json fixtures/qada200/continue.json "$out/receipt.json"
```

For independent byte verification, obtain the two exact, reviewed external
checkouts outside QEC-ADA (see [source qualification](../research/QADA200_SOURCE_QUALIFICATION.md)).
No donor imports or execution. The verifier uses only fixed read-only Git
operations with a locally resolved Git executable, validated SHA-1 operands,
canonical paths, disabled shell and transport, and a 15-second timeout.
The host Git installation, checkout metadata and filesystem are trusted;
this is not a sandbox for malicious Git installations or concurrent writers.

```sh
uv run --no-project python scripts/verify_qada200_sources.py --companion /path/to/QuantumSphere-Unfold --interface /path/to/qam-framework-interface
```

The adapter consumes local bounded JSON. Eight object kinds, 64-bit
hexadecimal occupancy masks, SHA-512 payload identifiers (not verified
payload bytes), four typed relation signatures, explicit target-scoped
guard declarations and witness residuals. EXPORT shows the entire context;
SCRUB checks a relation by ID and exact ordered argument IDs. All relevant
relation and participant guards are considered even when omitted from the
request. A missing relation-scoped guard or open relation is guarded;
unknown or unrelated request guards and wrong pairs are rejected.
An unrelated clear guard cannot authorize a different relation.
Open residuals and unproved relations are always preserved; identical
payload hashes cannot imply mathematical equivalence. A declared_clear
guard records an assumption, not a discharged proof. No actual numerical
operation, transport, ledger mutation or automatic correction is executed.

Strict ASCII JSON, 256 KiB input cap, maximum JSON nesting depth eight, 64 records per collection, exact field
sets, identifiers at most 64 characters, bounded evidence text, no floats,
duplicate keys/IDs rejected. Only canonical local serialization is claimed,
not general RFC 8785 conformance. SHA-512 context/request/receipt hashes
remain distinct from SHA-256 source identities. Receipt schema v2 binds the
manifest, bridge module and actual imported source-verifier module bytes;
replay reconstructs all fields from original inputs. Earlier draft v1
receipts lack the helper identity and are not accepted by v2 replay. Preserve
old receipts; create a fresh v2 observation rather than rewriting them.
These are source-file identities in a trusted, quiescent installation, not
runtime attestation, authentication or proof. Atomic no-overwrite creation uses a
same-directory hard link; no crash durability or hostile filesystem claim.
A structurally rejected or guarded result is still a valid reproducible
research observation; create/verify exit zero means receipt creation/replay
succeeded, NOT mathematical admission. Invalid inputs exit nonzero.

Independent synthetic controls exercise continue/guard/reject, the finite
guard truth table, exact ordered pair and residual preservation. Donor
wire-format parity and external Lean execution are not established.
See [Generation II](../ROADMAP-V2.md) and [theorem registry](../formal/registry.json).
