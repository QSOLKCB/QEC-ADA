# QEC-ADA — Beyond Conformance

Candidate destination: **v1.0.0 — The Verified Quantum Kernel** (not a release
commitment). This is the active QEC-ADA roadmap; the historical QEC roadmap in
the verbatim mirror is immutable. See [porting history](docs/PORTING.md).

## Baselines

- QEC v177.2: `27bbc798c4e38138ca5b0fff70b15c3271a1917d`; see the mirrored
  [qutrit conformance](docs/reference/qec/research/QUTRIT_CSS_DECOUPLING_CONFORMANCE.md)
  and [Phase 623](docs/reference/qec/security/PHASE623_END_TO_END_ADVERSARIAL_TRIAL.md).
- QEC-ADA Phase 1I: `ec166893f0e5d415cf84b3d192754f61a33da874`. Preserve the Phase 1A–1I
  evidence, including negative IPR findings and the isolated 28-check
  arithmetic proof. No decoder promotion, hardware or threshold claim.
- Phase 1J noisy-syndrome/repeated-measurement research remains planned;
  it is not superseded by the qutrit branch.

## Milestones (one scoped PR each)

| ID | Deliverable | Acceptance before promotion |
| --- | --- | --- |
| QADA-101 | Algebraic Foundation | Native GF(3) rank, row-space, SUM/SWAP, inverse finite circuits; six pinned cases, exact matrix action and inverse, negative controls; actual gate-unit SPARK obligations separately discharged |
| QADA-102 | Toric Engine | Native periodic CSS construction, rank/logical dimension, sparse immutable radius-one coset leaders; all 144 single-site errors on 3×3; 2×2 ambiguity negative control; scalar/OPT parity |
| QADA-103 | Proof Discipline | Production-linked GF(3) algebra, elimination, code-snapshot/cache integrity, circuit and bounded decoder safety; enumerate discharged and open obligations |
| QADA-104 | Correlated Decoder | Native GF(2) CSS residual classification; paired X/Z-aware candidates, matched Phase 1I error tapes and exact small-code oracle; preregister improvements before held-out trials; separate Phase 1J noisy/repeated syndrome and correlated-noise protocols |
| QADA-105 | Trusted Evidence Kernel | Verify signed source/input/result identities with established crypto backend; SPARK authorization, monotonic revocation, fail-closed capacity; test applicable Phase 623 scenarios, concurrent admission and restart/recovery under explicit storage assumptions |
| QADA-106 | Performance Observatory | Invariant-based optimization, scalar/native differential tests, deterministic workload/receipt, latency and post-exec memory measurements; only claim measured equivalent-workload improvements |

QADA-101 merged via PR #12 at `9b6e0863a409cf4d0bc274c216bad5bbfdda6824`.
QADA-102 merged via PR #13 at `e8cc6d181c598ad62ac86989b32ea428ada70f55`.
QADA-103 merged via PR #14 at `8a54ec117cdb974285de29c4d390fc93f8a50ae6`.
QADA-104 merged via PR #15 at `82c9d35079e27340f85e1d3e023ab75dc35a445b`.
QADA-105 merged via PR #16 at `619547a5964f8bc072a21b7518c415572b91024d`.
QADA-106 is the final implementation candidate: [performance observatory](docs/QADA106_PERFORMANCE_OBSERVATORY.md).
Release v1.0.0 remains subject to exact-head qualification and owner approval. Keep frozen source bytes, licences, deterministic
ordering, independent oracles, exact commit/tree identity, and separate
build, runtime, proof, performance and hardware claims. Each PR requires
full regression and independent review; no automatic merge/tag/deployment.
