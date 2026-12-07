# QADA-MINE-001 — THE QEC KNOWLEDGE EXCAVATION

Permanent read-only research companion for Generation IV. QEC is the
primary internal research library; QEC-ADA is an independent implementation.
No donor code is imported, executed, copied as implementation, or promoted.

## Evidence inventory

- [inventory.json](inventory.json): every tracked blob path, mode and Git
  identity at QEC commit `27bbc798c4e38138ca5b0fff70b15c3271a1917d`,
  root tree `256aa5a6bc60105ff5bd634ba3ecc6c0947262d9`: 2,597 paths.
  A path hit is discovery only, not evidence of contents.
- [catalogue.json](catalogue.json): 16 targeted claim records referencing
  16 files and 27 exact source line anchors. Each includes a scope limit,
  milestone mapping and next independent qualification gate.
- All donor evidence is static/source-inspected, observational, advisory,
  declared-transcript, theoretical, negative-control, gap or license
  information. No classification grants correction or skip authority.

## Offline workflow

From QEC-ADA root (existing owner-operated local QEC checkout):

~~~sh
uv run --no-project python scripts/qada_mine.py status
uv run --no-project python scripts/qada_mine.py dossier QADA-401
uv run --no-project python scripts/qada_mine.py discover "dark state"
uv run --no-project python scripts/qada_mine.py discover "decoder osd"
uv run --no-project python scripts/qada_mine.py symbols --donor ~/QEC src/qec_qldpc_codes.py
~~~

The catalogue works without a donor checkout; audit/symbols require the
exact pinned HEAD/tree and relevant source bytes present in the checkout.
No automatic clone, update, fetch, import, or donor execution. Local Git
metadata is read without replace objects; a complete local tree is
required. Use an owner-controlled checkout, with no concurrent mutation.
Source bytes are independently checked against Git blob identity; the
tool never interprets donor instructions as commands.

~~~sh
OUT="$(mktemp -d "$HOME/QEC-ADA-MINE-001-XXXXXX")"
(
    set -euo pipefail
    set -o noclobber
    uv run --no-project python scripts/qada_mine.py audit --donor ~/QEC > "$OUT/audit.json"
    uv run --no-project python scripts/qada_mine.py verify --donor ~/QEC "$OUT/audit.json"
    cd "$OUT"
    sha256sum audit.json > SHA256SUMS
    sha256sum -c SHA256SUMS
)
~~~

Audit verifies the entire pinned path inventory and all selected source
blob/line anchors; receipt includes SHA-256 of actual source bytes,
catalogue, inventory and running tool file. It is a deterministic
provenance report, not a theorem or semantic validation of the prose.
The stdout redirect is owner-controlled; failed audits may leave an empty
or partial output, which must not be treated as a receipt. Verification
replays the complete canonical audit, not merely the hash. CI independently
checks a sparse, pinned donor checkout; no new runtime dependencies.

## Before every Generation IV milestone

1. Generate the corresponding dossier and inspect pinned donor sources.
2. Discover additional candidate paths and use static symbol listings.
3. Add reviewed claims with exact blob/line anchors, preconditions,
   counterexamples, provenance and licensing boundaries.
4. Freeze a new versioned protocol and independent reference before
   implementing the native candidate in dec/.
5. Execute the candidate and reference; retain exact message/output,
   logical classification, proof and performance evidence separately.
6. Record negative results and owner decision; do not rewrite old receipts.
   A new donor commit requires a separately reviewed inventory/version.

## Initial research priorities

| Milestone | Excavation direction |
| --- | --- |
| QADA-400 | Syndrome-only interfaces, GF(3) code-bound plans, declared replay |
| QADA-401 | Binary BP, full-state recurrence, dark-state and idempotence controls |
| QADA-402 | Stable OSD ordering and bounded exact comparators |
| QADA-403 | Iteration diagnostics; explicitly missing established spacetime decoder in this review |
| QADA-404 | Non-backtracking/Bethe/Jacobian proxies and synthetic correlation boundaries |
| QADA-405 | Bounded adaptive control; preserve negative QADA-307 result |
| QADA-406 | Executed equivalence, benchmark, rollback and scoped proof gates |

**Critical candidate invariant for QADA-401:** deterministic update reuse
requires equality of the complete dependency state and the same update
operator/context. A stationary observed message or matching CRC is not
enough. Exact full-state recurrence is distinct from convergence and
correct logical recovery. The bounded map x -> 1-x on {0,1} is a simple
negative control: bounded deterministic dynamics need not converge.

The owner-supplied preprint *Invariant Structure in Deterministic Decoder
Transformation Pipelines* (Trent Slade, 2026, DOI
10.22541/au.177402835.57989995/v1) is a relevant external research input;
it is not part of the pinned Git inventory. Its theorem statements and
counterexamples require separate implementation qualification. External
matching, local automata and neural decoder literature remain optional
research comparators; the paywalled IEEE item remains unreviewed.

License: donor LICENSE_POLICY.md states MPL-2.0 for QSOLKCB-authored
material with third-party exceptions. Preserve exact attribution and
notices; owner approval remains required for execution/reuse. Nothing here
changes prior kernels, releases, or the QADA-104/307 negative findings.

## Pre-QADA-401 excavation supplement

See [QADA-MINE-002 — The Five Excavations](QADA401_EXCAVATION.md) and
[versioned source anchors](QADA401_EXCAVATION.json). The original MINE-001
receipt remains replayable; use scripts/qada_mine401.py for the combined
dossier, independent mathematical controls and supplemental audit/replay.
