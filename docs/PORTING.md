# Independent QEC-ADA porting plan

This guide preserves the historical porting sequence and links the completed
Generation I milestones. For new work, start with the
[active Generation III roadmap](../ROADMAP-V3.md); [Generation II](../ROADMAP-V2.md) is released.

## Phase 0 — Bootstrap (historical)

- Byte-exact pinned QEC documentation mirror; explicit binary/data exclusions.
- Stable offline docs CLI, manifest verifier, machine-readable list.
- Minimal native GF(3) ring arithmetic, bounded syndrome demonstration.
- Separate GUI for document browsing and educational computation.
- CI compile/test baseline; no automatic web publication.

## Phase 1A — Fixed qutrit decoding and routing pilot (additive)

- Independently implement the cyclic [[5,1,3]]₃ stabilizer code and
  deterministic weight-one bounded syndrome lookup in native Ada.
- Preserve the scalar syndrome path; add immutable OPT one-site contributions
  with exhaustive 3^10 exact-equality gating, never heuristic equivalence.
- Introduce a bounded classical first-free selector pilot based on QEC's
  Strowger ordering without claiming its receipt or pulse protocol.
- Run independent oracle and native executable tests on CI.
- [Implementation scope and limitations](PHASE1A_DECODER_ROUTING.md).

## Phase 1B — Configurable code definitions and exact OPT binding

- Bound 1–5 qutrit sites, 1–4 commuting independent generators and an exact
  radius-one syndrome table to an immutable code snapshot.
- Reject duplicate/linearly dependent or noncommuting checks and ambiguous
  bounded error sets rather than inventing representative choices.
- Prove scalar and precomputed path parity across every effective Pauli input.
- Introduce and execute a separate, narrow SPARK GF(3) mathematical proof
  harness (28 checks proved; configurable decoder not proved).
- [Phase 1B contract](PHASE1B_CONFIGURABLE.md).

## Phase 1 — Algebraic correctness

Specify and independently implement GF(2), GF(3), GF(4) algebra.
The fixed GF(3) qutrit slice is an additive pilot; standalone GF(2) and
GF(4) implementations remain pending. GF(4)
requires an irreducible polynomial and must **not** be implemented as
integers modulo four. Compare exhaustive small cases with an independently
generated mathematical oracle.

## Phase 2 — Frozen decoder parity

Pin a specific source commit, identify narrow interfaces and immutable QEC
fixtures. Port one small decoder operation at a time. Validate syndrome,
representative selection, invalid-input rejection and byte-level outputs.
No incidental mutation of QEC's frozen baseline.

## Phase 1C — Classical Strowger replay (proposed)

- Use explicit immutable topology and source-bound initial state.
- Add canonical event streams, deterministic pulses, no hidden work,
  route/dark/check tone verification and independent receipt replay.
- See [Phase 1C proposal](PHASE1C_STROWGER_PLAN.md).
- No physical quantum-routing claim or automatic decoder replacement.

## Phase 1D — Sparse Spectral Observatory

- Native read-only Tanner directed-edge Hashimoto operator, SCC-aware
  recurrent-mode computation, IPR, EEEC and stable edge rankings.
- Exact finite graph/trace regression preserved and independent known
  eigenvalue fixtures added, including periodic/disconnected cases.
- Strict convergence reporting and no claim of universal floating-point
  bit identity or a full reducible-graph eigenvector.
- [Phase 1D implementation and limitations](PHASE1D_SPARSE_SPECTRAL.md).

## Phase 1E — Scaled spectral diagnosis and controlled BP failure tests

- Native read-only sparse observatory beyond the five-qutrit pilot;
  128×128 nodes and 2,048 edges with independent analytic eigenvalues.
- Controlled deterministic classical GF(2) min-sum decoding trials
  separate from the protected native GF(3) decoder.
- Prespecified graph-blocked holdout and honest AUROC/AP/negative outcomes;
  full source-bound trial corpus and offline replay.
- [Phase 1E methods, results and limitations](PHASE1E_SCALED_SPECTRAL_BP.md).


## Phase 1F — Cross-topology uncertainty and source-pinned QEC BP bridge

- Preserve the original Phase 1E negative IPR prediction result.
- Resample complete held-out graph clusters, not correlated trials; retain
  undefined class draws and report exploratory paired AUROC ranges.
- Execute actual pinned QEC `bp_decode` on matched binary Tanner/channel
  inputs in a separate, explicitly opted-in NumPy reference lane.
- Record full source/file provenance, actual decoder outputs and
  byte-reproducible reruns; do not assert algorithmic/physical parity.
- [Phase 1F method, receipt formats and limitations](PHASE1F_GRAPH_BLOCKED_QEC_BP.md).


## Phase 1G — Source-verified QEC CSS graph families and held-out BP

- Generate bounded GF(8)-protograph CSS parity checks through a separately
  pinned, explicitly opted-in QEC `create_code` implementation.
- Independently check binary symbols, GF(2) CSS orthogonality, row rank,
  graph SHA-256 identity, unique topologies and source-containment.
- Train on two original code-rate families; evaluate an unseen third
  family with preregistered IPR direction and edge-density baseline.
- Compare the original integer min-sum pilot and actual QEC floating
  min-sum BP only on shared classical H/BSC inputs, without claiming
  identical correction or hardware validity.
- Retain whole-family evidence, missing-class results, unchanged
  Phase 1E/1F negative baselines, and full source reexecution verification.
- [Phase 1G design and limitations](PHASE1G_QEC_CSS_FAMILY.md).


## Phase 1H — Independently sourced published CSS parity-check datasets

- Pin published H_X/H_Z matrix byte identities from two public,
  non-QEC-owner source repositories with clear licence metadata.
- Parse dense binary and Matrix Market COO input safely without
  executing third-party matrix-provider source or copying raw
  copyrighted matrices into QEC-ADA.
- Verify source commits and Git blobs; reject tampering, duplicate
  graphs, broken CSS commutation and exceedance of native limits.
- Compare read-only native/independent Tanner spectral modes and two
  *different* controlled classical BP decoders with publisher-blocked
  holdout, preregistered thresholds, and source-bound receipts.
- Preserve Phase 1E/1F/1G negative results, missing-class policy and
  post-exec memory measurement.
- [Phase 1H source provenance, results and reproducibility](PHASE1H_EXTERNAL_CSS.md).


## Phase 1I — Ideal-syndrome CSS Pauli decoding and logical-fault observatory

- Admit exact external H_X/H_Z sources through the existing
  pinned Phase 1H provenance and GF(2) commutation checks.
- Construct a deterministic phenomenological depolarizing X/Y/Z
  channel; Y corresponds to *correlated* X and Z components.
- Decode **only ideal measured X/Z check syndromes** using a bounded
  independent CSS integer-min-sum pilot (no true-error position leak).
- Identify logical faults by GF(2) residual stabilizer coset tests,
  not solely by syndrome zero; report unresolved detected faults
  as a distinct outcome, never falsely as a measured logical failure.
- Reexecute complete source/Pauli/correction/evaluation receipts
  while retaining third-party raw-matrix rights boundaries.
- Keep the old GF(3) native decoder and negative IPR predictor
  results unchanged; no circuit-level or physical quantum claims.
- [Phase 1I methodology and limitations](PHASE1I_CSS_PAULI_LOGICAL.md).

## Phase 3 — Formal proofs

Use GNATprove on explicit SPARK proof obligations for finite ranges,
bounds, totality, determinism and relevant algebraic identities. Publish
tool versions, proof results and remaining unproved obligations.
**Annotations alone do not count as proof.**

## Phase 4 — Evidence and CLI

Version canonical schema, rejection paths, SHA-256 receipts and provenance
separately. Cross-language outputs must agree under an explicit equivalence
definition; differences must be accounted for, not erased by normalisation.

## Phase 5 — Cross-platform packaging

Package Ada CLI and optional offline GUI separately for Linux, Windows and
macOS. All functionality must remain available from a terminal without GUI.
No container or hosted service needed.

## Out of scope at bootstrap

Quantum hardware thresholds, physical protection, scientific benchmarks,
feature completeness, official replication and verified production-grade
decoders are not claimed.

## Beyond Conformance — Generation I (released)

[ROADMAP.md](../ROADMAP.md) records QADA-101–106, released as [v1.0.0 — The Verified Quantum Kernel](https://github.com/QSOLKCB/QEC-ADA/releases/tag/v1.0.0).
Phase 1J remains open and is deferred to [Generation IV](../ROADMAP-V4.md).
For completed research milestones QADA-200–206 and the Lean/SPARK companion
verification programme, see [ROADMAP-V2.md](../ROADMAP-V2.md). Active persistence
research is specified in [ROADMAP-V3.md](../ROADMAP-V3.md). The earlier sections preserve the original
porting sequence and its historical scope; they are not current assignments.
[QADA-101](QADA101_ALGEBRAIC_FOUNDATION.md) adds the independent native
algebra and circuit lane without promoting any decoder.

## QADA-102 — Native toric engine

[Implementation and limits](QADA102_TORIC_ENGINE.md): finite GF(3) CSS
construction, immutable sparse radius-one candidates, syndrome-only lookup
and exact residual classification. Preserve existing decoder lanes.

## QADA-103 — Production-linked proof discipline

[Scope and reproduction](QADA103_PROOF_DISCIPLINE.md): actual executing
SPARK primitives, strict proof receipts and explicit open obligations.

## QADA-104 — Correlated decoder

[Protocol and limits](QADA104_CORRELATED_DECODER.md): native GF(2) residual
classification and paired-support candidates with matched and separate noise lanes.

## QADA-105 — Trusted evidence kernel

[Trust, storage and proof boundaries](QADA105_TRUSTED_EVIDENCE.md): local
signed evidence admission, native decision, persistent one-use ledger.

## QADA-106 — Performance observatory

[Protocol and limits](QADA106_PERFORMANCE_OBSERVATORY.md): validated sparse
toric contributions, full-output differential replay and balanced native
latency/post-exec RSS observations. No performance claim before execution.
