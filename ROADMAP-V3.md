# MISSION QEC-ADA III — THE PERSISTENCE ENGINE

**Destination: v3.0.0 — THE PERSISTENCE ENGINE**

Status: owner-directed research programme, 2026-12-07. Candidate versions are
planning targets, not released capabilities. Generation IV decoding is deferred,
not abandoned. One scoped PR per milestone; owner review and integration between
milestones. No automatic merge, tag, deployment or promotion.

## Frozen baselines and research question

- QEC-ADA v2.0.0: commit `2186e43ba9f320b73ea00bfb7bbf96da5800a952`, tree `6001b8d5e064a7da548b6130c82e04109eab0bc8`.
  [Release](https://github.com/QSOLKCB/QEC-ADA/releases/tag/v2.0.0);
  [baseline correctness CI](https://github.com/QSOLKCB/QEC-ADA/actions/runs/47619111445).
- [Generation I](ROADMAP.md), [Generation II](ROADMAP-V2.md), and their original
  receipts, source mirrors, decoder semantics and negative findings remain intact.
- Retain INV-TOMO-002 and the 18-frame GF(81) quadratic observation horizon
  under its declared cyclic model. Neither it nor the 192-state native temporal
  reconstruction establishes general error correction.
- QADA-104 correlated-decoder and QADA-204 scheduling promotion criteria failed;
  do not reinterpret these outcomes.

Can reusable historical perturbation knowledge reduce diagnostic work on new
classical computational faults without increasing incorrect acceptance?
Distinguish detection, identifiability within a model, latent prediction,
candidate ordering, exact recovery, and logical quantum decoding.

## Research sources and qualification

Inspired by Marc Brendecke (ORCID 0009-0009-4034-598X), Quantum Sphaera Companion,
and his December 2026 proposal. Read-only donor snapshot:
[Moriarty1982/QuantumSphere-Unfold](https://github.com/Moriarty1982/QuantumSphere-Unfold/tree/0730d227c49cc3bef6fc6c6c3331a7a708c1f36d).
Source paths to qualify: tools/krypto/persistenz.py, tools/krypto/METHODEN.md,
tools/krypto/vergleich/, and the H270, H388, H389 investigations under
notes/research/hilbert_shift_felder_2026_11_24/. Record exact commit/tree and
per-file Git blob/SHA-256, definition, domain, assumptions, and executed vs
reported status before any adoption. No donor code reuse or execution without
the established licence and owner-approval gates. Marc's intended coupling
remains an open question; independently proposed operators must be labelled.
The source describes a diagnostic Kasiski/hash/Markov/sieve/spectral/Newton
pipeline, not a proof that such a pipeline improves QEC-ADA.

## Milestones

| ID | Candidate version | Deliverable |
| --- | --- | --- |
| QADA-300 — THE PERSISTENCE LAB | v2.1.0 | Bounded recurrence diagnostics, exact conditional nulls, replay |
| QADA-301 — THE COMPENSATOR | v2.2.0 | Explicit involution and complementary symmetry sectors |
| QADA-302 — THE DIRAC BRIDGE | v2.3.0 | Exact finite-field structural operator experiments |
| QADA-303 — THE RAINBOW ARCHIVE | v2.4.0 | Project/model/source-bound persistent diagnostic catalogue |
| QADA-304 — THE HIDDEN STATE | v2.5.0 | Markov and hidden Markov prediction with unknown states |
| QADA-305 — THE NEWTON ENGINE | v2.6.0 | Bounded continuous-parameter refinement |
| QADA-306 — THE ADAPTIVE KERNEL | v2.7.0 | Integrated candidate ranking, OPT and native Ada/SPARK |
| QADA-307 — THE PERSISTENCE ENGINE | v3.0.0 | Independent qualification, adversarial trials, release audit |

QADA-300 merged via [PR #30](https://github.com/QSOLKCB/QEC-ADA/pull/30) at `4e3e4aafda5e3b8ae0b5ae61e59e0801926c110f`; final PR correctness [run 47792857518](https://github.com/QSOLKCB/QEC-ADA/actions/runs/47792857518) passed. QADA-301 merged via [PR #31](https://github.com/QSOLKCB/QEC-ADA/pull/31) at b8f7838634fe4ead9c32fdee92d3539ec738ef73; final PR correctness [run 47799696197](https://github.com/QSOLKCB/QEC-ADA/actions/runs/47799696197) passed. QADA-302 merged via [PR #32](https://github.com/QSOLKCB/QEC-ADA/pull/32) at 5afc39c459bda894c11ed57b85fea9480ddaa92d; final PR correctness [run 47806778577](https://github.com/QSOLKCB/QEC-ADA/actions/runs/47806778577) passed. QADA-303 merged via [PR #33](https://github.com/QSOLKCB/QEC-ADA/pull/33) at 50c61cd5cdd32a96f87426669e5ae73b4c4b4da3; final PR correctness [run 47811919517](https://github.com/QSOLKCB/QEC-ADA/actions/runs/47811919517) passed. Owner reported 16/16 passing at the merge tree. QADA-304 merged via [PR #34](https://github.com/QSOLKCB/QEC-ADA/pull/34) at 08a0599f9ba9b9306a93eb32fe935617e892b096; final PR correctness [run 47816949973](https://github.com/QSOLKCB/QEC-ADA/actions/runs/47816949973) passed. Owner reported 8/8 QADA-304 and 16/16 QADA-303 tests. See [owner-reported results](research/QADA304_OWNER_RESULTS.md); no classifier promotion. QADA-305 merged via [PR #35](https://github.com/QSOLKCB/QEC-ADA/pull/35) at 7fdea3a52698d5d906805fbb4b0404bc04c3b702; final PR correctness [run 47821154345](https://github.com/QSOLKCB/QEC-ADA/actions/runs/47821154345) passed. Owner reported 14/14 and receipt verification; see [owner results](research/QADA305_OWNER_RESULTS.md). QADA-306 merged via [PR #36](https://github.com/QSOLKCB/QEC-ADA/pull/36) at d5a4a9bf5c9c0baad5face72075f162a65714f8f; final correctness 47825426509, proof 47825426314 and post-merge correctness 47826770898 passed. Owner reported 10/10 tests and 3332 native checks; see [owner results](research/QADA306_OWNER_RESULTS.md). QADA-307 is the v3.0.0 candidate, not a release.

### QADA-300 — THE PERSISTENCE LAB

Extend QADA-201 without changing its frozen 8-frame diagnostics. Establish
a separate 12-frame binary residual research domain, with periods 2–6,
Kasiski-style repeated nonoverlapping trigram distances, Friedman-style
within-phase index of coincidence and exact folded-energy scores. Compare
max-statistic tails under fixed-composition and first-order Markov-conditioned
nulls, correct across methods, retain ties/degenerate cases. Evaluate the fixed
1,200-tape synthetic cohort (IID, correlated Markov, periodic, burst, constant,
out-of-range period). Report false flags on null-model lanes, period-set
coverage and ambiguity separately. See [protocol](research/QADA300_PROTOCOL.md).
Exact finite null enumeration and deterministic replay are infrastructure
gates, not evidence of diagnostic superiority. No new correction authority.

### QADA-301 — THE COMPENSATOR

Qualify H388/H389 definitions independently, distinguishing frame swaps,
kernel projections and left/right actions. For any declared odd-characteristic
vector space and involution J with J²=I, verify C=(I+J)/2, A=(I−J)/2,
C²=C, A²=A, CA=AC=0, C+A=I and reconstruction. GF(3) inverse of 2 is 2.
Do not apply this construction in characteristic two. Enumerate bounded
basis/combined vectors, ranks, aliases and counterexamples; distinguish
algebraic complementarity from orthogonality under a declared bilinear form.
Compare raw vs transformed observation costs and collision partitions;
no assertion that invertible relabelling adds information.
See [QADA-301 protocol](research/QADA301_PROTOCOL.md), [source inventory](fixtures/qada301_sources.json) and [implementation guide](docs/QADA301_COMPENSATOR.md).

### QADA-302 — THE DIRAC BRIDGE

Qualify H270 and the intended L, carrier, inner product and momentum domains.
For a declared L and complementary projectors, independently verify the
identity (ALA)²=AL²A−ALCLA. Any further reduction requires its own hypotheses.
Finite-field candidate is an independent structural operator, not a physical
Dirac equation. Compare rank, nullity, kernels, collisions and operation
counts with raw/compensator-only baselines and exact GF(3)/GF(81) oracles.
Preserve counterexamples and never infer extra independent observations
from deterministic transforms of the same data.
See [protocol](research/QADA302_PROTOCOL.md), [source inventory](fixtures/qada302_sources.json) and [implementation guide](docs/QADA302_DIRAC_BRIDGE.md).

### QADA-303 — THE RAINBOW ARCHIVE

Implement local stdlib SQLite diagnostic indexing (not cryptographic rainbow
table inversion). Bind full canonical observation bytes and hash to project,
schema, exact code/model identity, fault model, workload and observation horizon.
Retain collisions, negative evidence, ambiguity, unknown and refusal outcomes.
Separate verified historical labels from current predictions; no training on
held-out evaluator labels or active QADA-105 authorization ledger. Bounded
rows/bytes/queries, parameterized SQL, atomic transactions, deterministic tie
ordering, no overwrite of evidence, explicit schema migration and stale/model
mismatch refusal. Test restart, duplicates, collisions, corrupted/stale data,
capacity, rollback, and cold/warm cost against exact lookup.
See [QADA-303 protocol](research/QADA303_PROTOCOL.md) and [implementation guide](docs/QADA303_RAINBOW_ARCHIVE.md).

### QADA-304 — THE HIDDEN STATE

Compare frequency, exact lookup, first-order Markov and HMM filtering on
matched held-out tapes. Train only on historical training groups; partition
whole generator/seed/workload families, including unseen families. Freeze
state vocabulary, transitions/emissions, smoothing and tie rules before
evaluation. Include abstention, unknown state, calibration, log loss,
per-class confusion and missing/degenerate cases. Validate small HMMs by
enumerating paths; bound numerical failure, underflow and compute. No posterior
probability grants admission.
See [QADA-304 protocol](research/QADA304_PROTOCOL.md) and [implementation guide](docs/QADA304_HIDDEN_STATE.md).

### QADA-305 — THE NEWTON ENGINE

Use only continuous frequency/damping lanes, after discrete candidate
selection. Compare bounded Newton or safeguarded Gauss-Newton refinement
against a grid/bracket baseline on matched noisy oscillations. Freeze
search ranges, tolerances, maximum iterations and convergence criteria.
Report wrong basin, singular curvature, divergence and abstention; compare
error and wall time with an independent objective evaluation. No Newton
approximation of exact GF(3) elimination or discrete correction authority.
See [QADA-305 protocol](research/QADA305_PROTOCOL.md) and [implementation guide](docs/QADA305_NEWTON_ENGINE.md).

### QADA-306 — THE ADAPTIVE KERNEL

Compare fixed-order full verification, exact history lookup, Markov/HMM,
and structural-feature variants under identical tapes and acceptance rules.
Use the existing Generation II independent full-result oracle, not learned
labels. Port qualified bounded primitives to native Ada/SPARK with independent
stdlib differential tests, executing contracts and separate GNATprove evidence.
Keep SQLite outside trusted arithmetic/admission and no new cloud/runtime
dependency. Measure cold/warm time, storage, candidate counts, work and memory;
retain negative results, ablations, collisions and full verification overhead.
See [QADA-306 protocol](research/QADA306_PROTOCOL.md) and [implementation guide](docs/QADA306_ADAPTIVE_KERNEL.md).

### QADA-307 — THE PERSISTENCE ENGINE

Freeze preregistered held-out groups and matched baselines before qualification.
At least 1,000 deterministic held-out integrated cases with clean, recurring,
correlated, unseen, ambiguous, stale/poisoned history and damaged-checkpoint
controls. Every accepted result must match the independent full-result oracle;
report all detections, misses, false alarms, recovery, refusal and incorrect
acceptance. Require zero observed incorrect acceptance for release; this is
not a universal proof. Efficiency promotion requires reduced matched work
without weaker acceptance, with uncertainty and overhead reported. Preserve
replay, source hashes, exact tree, native build, proof scope and negative
results; owner alone approves release/tag. Negative scientific results may
ship as explicitly unpromoted research, never as successful optimizations.
See [frozen QADA-307 protocol](research/QADA307_PROTOCOL.md), [fixture](fixtures/qada307_protocol.json) and [release audit](docs/QADA307_RELEASE_AUDIT.md).

## INV-TOMO-003 — companion research programme

Investigate observation horizons, symmetry sectors, operator kernels and
collision classes across QADA-300–306. Keep full temporal observation model
and source pins; compare raw and transformed rank over the correct field,
enumerate small domains and construct nonidentifiability counterexamples.
Do not change INV-TOMO-001/002 evidence. Distinguish additional independent
measurements from re-encoding old measurements.

## Architecture and enduring constraints

Observe → characterize → propose candidate order → independently verify →
commit or refuse. Catalogue/Markov/Dirac/Newton results are untrusted hints.
No diagnostic output can discharge a guard, approve a repair, mutate a
production decoder or authorize privileged actions. No physical threshold,
hardware fault tolerance or general quantum logical correction claim.
Local-first Python stdlib/uv; qualify before native promotion. Retain exact
reference fixtures and use deterministic receipt replay, not hash-only trust.

## Deferred Generation IV

See [ROADMAP-V4.md](ROADMAP-V4.md). Phase 1J and scalable native quantum
decoding are deferred until the Generation III release decision. Conventional
decoder baselines remain required; persistence-assisted decoding is an
experimental comparator, not a prerequisite to a valid conventional decoder.
