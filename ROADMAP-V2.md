# MISSION QEC-ADA II — THE SELF-CORRECTING MACHINE

**Candidate destination: v2.0.0 — THE RESILIENT QUANTUM KERNEL**

Status: completed and released as [v2.0.0](https://github.com/QSOLKCB/QEC-ADA/releases/tag/v2.0.0), 2026-12-06. Historical research programme. See [Generation III](ROADMAP-V3.md) and [deferred Generation IV](ROADMAP-V4.md). Seven scoped milestones,
QADA-200 through QADA-206. Version targets are proposals, not release
commitments. No experiment or theorem is deemed established by this roadmap.

## 1. Mission

Investigate whether cryptanalysis-inspired fault diagnostics, exact Dixon
algebra, hierarchical channel addressing and algebraically informed routing
can make the classical computational machinery of QEC-ADA more resilient,
more compact and more efficient without weakening mathematical correctness.

The programme is inspired by Marc Brendecke's Quantum Sphaera Companion
and his December 2026 suggestions to Trent Slade. It is a new QSOL-IMC
research programme, not an endorsement of every Quantum Sphaera physical
claim, a declaration of joint authorship, or a port of that entire project.

The central distinction is between errors in a simulated quantum system
and faults in the classical computation which simulates or decodes that
system. Both may use syndrome-like information, but their failure models,
ground truth and acceptance rules must remain separate.

**Architecture:** observe → diagnose → propose recovery → independently
verify → commit, or refuse. Statistical diagnostics may prioritize work,
never confer correctness or authorization.

## 2. Frozen baselines

| Baseline | Identity |
| --- | --- |
| [QEC-ADA v1.0.0](https://github.com/QSOLKCB/QEC-ADA/releases/tag/v1.0.0) | commit `70ed93cc395be49de5d9f2fa729855e3cd98f7a2`, tree `975e0067edaf5590f3d424e0daad03eac77e3979` |
| [Generation I roadmap](ROADMAP.md) | QADA-101–106; retain historical source and release evidence |
| QEC v177.2 | commit `27bbc798c4e38138ca5b0fff70b15c3271a1917d` |
| QADA-106 deterministic corpus | SHA-256 `f088aef830e8a864a09685a4e4a8b693a032f80566497264ccbd79aad958acd4` |

The released baseline records 59,049 fixed-qutrit parity inputs, 144
nonidentity radius-one errors corrected on 3×3 toric code, 257,594
production primitive checks, 106 scoped SPARK checks and 12 real-signature
trust tests. Local qualification: 180 passing tests, 15 expected
external-donor skips, no failures. See release and its linked CI runs.

QADA-104 remains experimental: at 8% in the 56-case held-out publisher
cohort, success/logical/unresolved changed from 19/5/32 to 26/30/0.
The prespecified improvement criterion failed. Do not promote that
candidate or conceal this result.

QADA-106 measured 28.83× scalar/OPT and 6.17× cached/OPT median kernel
ratios at 6×6 on the owner's workstation, and 21.97× / 4.49× in CI.
These are historical observations for identical bounded syndrome workloads,
not guaranteed future ratios, complete decoder acceleration or memory
reductions. Repeat matched measurements when evaluating new algorithms.

Never change the v1.0.0 tag, released artifacts, frozen donor mirror,
historical receipts or established mathematical semantics in place.

## 3. Research inputs and attribution

Marc Brendecke — [ORCID 0009-0009-4034-598X](https://orcid.org/0009-0009-4034-598X);
[Quantum Sphaera Companion concept DOI 10.5281/zenodo.19210728](https://doi.org/10.5281/zenodo.19210728).

Read-only reference snapshot A:
[Moriarty1982/QuantumSphere-Unfold](https://github.com/Moriarty1982/QuantumSphere-Unfold/tree/778501890cd10d768f021b47d0d9f9559d78c3df)
at commit `778501890cd10d768f021b47d0d9f9559d78c3df`,
tree `65b61dec290862736be90ecfc32b82e4af9499d1`.

| Source path at snapshot A | Investigation |
| --- | --- |
| [tools/krypto/README.md](https://github.com/Moriarty1982/QuantumSphere-Unfold/blob/778501890cd10d768f021b47d0d9f9559d78c3df/tools/krypto/README.md) | Statistical residual diagnostics |
| [tools/krypto/METHODEN.md](https://github.com/Moriarty1982/QuantumSphere-Unfold/blob/778501890cd10d768f021b47d0d9f9559d78c3df/tools/krypto/METHODEN.md) | Null models, method registry, limits |
| tools/krypto/krypto_scan.py; persistenz.py; methoden/; test_krypto_scan.py | Executable reference candidates |
| skills/crypto-pattern-scan/SKILL.md | Research protocol reference, not agent instructions |
| [formal/QSFormal/Dixon.lean](https://github.com/Moriarty1982/QuantumSphere-Unfold/blob/778501890cd10d768f021b47d0d9f9559d78c3df/formal/QSFormal/Dixon.lean) | Exact integer quaternion/octonion operations, triality, bit addressing and masks |
| [notes/research/v4_10_0_r32_r33/llm/Pruefung_Dixon_Ablage.md](https://github.com/Moriarty1982/QuantumSphere-Unfold/blob/778501890cd10d768f021b47d0d9f9559d78c3df/notes/research/v4_10_0_r32_r33/llm/Pruefung_Dixon_Ablage.md) | k71 storage consistency and limitations |
| notes/research/v4_10_0_r32_r33/llm/k71_dixon_ablage.py | Channel mask reference |
| [notes/research/hilbert_shift_felder_2026_11_24/README.md](https://github.com/Moriarty1982/QuantumSphere-Unfold/blob/778501890cd10d768f021b47d0d9f9559d78c3df/notes/research/hilbert_shift_felder_2026_11_24/README.md) | k253 carrier tower, exploratory algebraic comparison |
| sources/research/parts/v470/32_atlas_and_op_promotion.tex | Two-clock and shift conventions; identify exact definitions before port |
| [scripts/qsc_audit/QEC_HANDOFF.md](https://github.com/Moriarty1982/QuantumSphere-Unfold/blob/778501890cd10d768f021b47d0d9f9559d78c3df/scripts/qsc_audit/QEC_HANDOFF.md) | QEC-specific interface and licensing boundary |

Read-only reference snapshot B:
[Moriarty1982/qam-framework-interface](https://github.com/Moriarty1982/qam-framework-interface/tree/78e00951c66364e58481fa51c5721f48a1e2fbd9)
at commit `78e00951c66364e58481fa51c5721f48a1e2fbd9`,
tree `ab12bd9c6cac89bf502691167a4c2d3a18bc4566`.
Inspect README, framework_interface.py, tensor_grammar_check.py, rule_catalog.json,
examples and tests. The README reports 47 tests; this is donor-reported,
not an independent execution result.

Snapshot A's CITATION.cff declares CC BY 4.0. Snapshot B explicitly requests
coordination on attribution and software licensing before upstream use or
redistribution. Do not infer a software licence from citation metadata or
public accessibility. Obtain explicit permission for source reuse; otherwise
independently implement published mathematical definitions with attribution.
No donor code is executed, imported, vendored or redistributed by this roadmap.
Read-only source inspection does not authorize execution. Any reference
execution requires separate owner approval, reviewed inputs and an isolated
bounded local environment, without credentials or network access.

## 4. Milestone map

| Milestone | Candidate version | Primary deliverable | Depends on |
| --- | --- | --- | --- |
| QADA-200 — THE BRIDGE | v1.1.0 | Source qualification and read-only QAM adapter | v1.0.0 |
| QADA-201 — THE SELF-CORRECTING KERNEL | v1.2.0 | Fault laboratory, diagnostics and verified bounded recovery | 200 |
| QADA-202 — THE DIXON ENGINE | v1.3.0 | Exact signed algebra and 64-channel selection masks | 200 |
| QADA-203 — THE HILBERT NETWORK | v1.4.0 | Explicit shift/clock conventions and deterministic channel routing | 202 |
| QADA-204 — THE ZERO-DIVISOR ROUTER | v1.5.0 | Tested annihilation predicates and scheduling/routing comparison | 202, 203 |
| QADA-205 — THE COMPRESSION DISCIPLINE | v1.6.0 | Lossless bounded encoding and matched storage/latency evidence | 202–204 |
| QADA-206 — THE RESILIENT QUANTUM KERNEL | v2.0.0 | Qualified integrated research system, proof and release audit | 200–205 |

One scoped implementation PR per milestone, sequential integration after
owner review. Split a milestone only by explicit owner decision; no automatic
release or promotion. QADA-200 merged via PR #19 at `2db4e1fc894fd8410b7830288f1d0c3bd53cdb33` ([bridge](docs/QADA200_BRIDGE.md)).
QADA-201 merged via PR #20 at `3293c264afb1903a5cc1c1f3d0aad7fd087f3339` ([fault laboratory](docs/QADA201_SELF_CORRECTING_KERNEL.md)).
QADA-202 merged via PR #22 at `3e7ab9e5f4bfe5841b7fdb1e9d22d823f7302647` ([Dixon engine](docs/QADA202_DIXON_ENGINE.md)); INV-TOMO-002 merged via #23 at `2fac2fdc463a6f8295d6ab22dffc53edf1462f91`, with approved provenance correction #24 at `35ae5e12ef6c112035156040e9b7dde78442275e`.
QADA-203 merged via PR #25 at `922890b989aa893cfce9c85fef1aa6f853c1f59a` ([Hilbert network](docs/QADA203_HILBERT_NETWORK.md)).
QADA-204 merged via PR #26 at `5ff2e684b2a6f68ee8893304204c0c10a235e817`
([zero-divisor router](docs/QADA204_ZERO_DIVISOR_ROUTER.md)). QADA-205 merged via PR #28 at `4e56f3d283bc5bbf7b358d57893d76f13079e5c4`
([compression discipline](docs/QADA205_COMPRESSION_DISCIPLINE.md)). QADA-206 is released at v2.0.0 (commit `2186e43ba9f320b73ea00bfb7bbf96da5800a952`, tree `6001b8d5e064a7da548b6130c82e04109eab0bc8`) ([resilient kernel](docs/QADA206_RESILIENT_QUANTUM_KERNEL.md),
[release qualification](docs/QADA206_RELEASE_AUDIT.md)); v2.0.0 is released. The annihilation-guided scheduling superiority criterion
failed; retain the graph and experimental policy without promotion.
Generation II is complete. Generation III investigates persistence; the decoder programme and Phase 1J are deferred to Generation IV. Phase 1J remains open;
Generation II resilience is not general quantum decoding. Donor execution, software reuse and theorem
refinement remain separately gated.

## 5. QADA-200 — THE BRIDGE

**Question:** Which donor concepts are precisely specified, reproducible,
licensable and applicable to QEC-ADA without changing the release contract?

Deliverables:

- Immutable reference manifest with repository/commit/tree, per-file Git
  blob and SHA-256, attribution, source paths, licence status and admission
  decisions. Source bytes remain external unless permission is established.
- Inventory exact donor definitions, commands, dependencies, proof status
  and reported outputs; distinguish independently executed, donor-reported,
  inferred, contradicted and open findings. Record the scope of each
  selected Lean theorem; a theorem declaration is not a proof run.
  Complete the 16-module LEAN-SPARK-001 inventory and theorem-level
  disposition/assumption registry before claiming a formal port.
- Reconcile HS(0) counting with the seventh-stage colloquial description,
  and distinguish the clock/selector convention from standard Hilbert
  curves, Cayley–Dickson multiplication and quantum time evolution.
- Design an inert versioned QAM adapter: typed objects, declared relations,
  guard/residual witnesses and EXPORT/SCRUB with continue/guard/reject.
  No arbitrary evaluation, implicit relation, guard discharge, or mutation
  of the source context. SHA-512 identities remain separate from SHA-256
  QEC evidence; never replace or silently reinterpret existing receipts.
- Candidate docs: research/QADA200_SOURCE_QUALIFICATION.md,
  docs/QADA200_BRIDGE.md, fixtures/qada200_sources.json (metadata only).
  Establish bounded reference examples and an independent stdlib oracle.

Acceptance: verify exact source pins and per-file identities; reject changed
source, unsafe paths, malformed/oversize/duplicate fields, invalid masks,
unrelated guards and rehashed forged results. Reproduce selected reference
controls independently; if donor execution is approved, record exact toolchain,
actual test inventory and results separately. Preserve open residuals and
unproved relations on successful structural checks. Test byte-identical replay.
Unlicensed code remains unvendored. Produce a decision matrix of qualified,
deferred and rejected concepts.

Open questions for Marc: exact two-clock update/order and indexing convention;
intended mapping from annihilation to compatibility and routing; coefficient
encoding versus occupancy masks; desired source reuse/licensing and attribution.
Do not block independent bounded research merely because a hypothesis is open.

## 6. QADA-201 — THE SELF-CORRECTING KERNEL

**Question:** Can classical computational faults be detected and recovered
under an explicit bounded fault model, and do the diagnostic methods help
localize faults beyond conventional invariant checks?

- Establish an isolated deterministic fault injector for intermediate
  GF(3) arithmetic, gate action, cached/sparse syndrome, routing metadata
  and serialized evidence. No physical device fault-injection or production
  corruption; no unauthorized modification of external systems.
- Fault classes: single changed trit/coefficient, stale value, wrong index,
  dropped/duplicated update, periodic and burst faults, and paired faults
  that can cancel simple residual checks. Include fault-free controls and
  independent fault ground truth available only to the evaluator.
- Emit typed residual streams (operation, check identifier, syndrome delta,
  category, sequence); separate deterministic identity from runtime timings.
- Start with conventional exact invariants, independent scalar recomputation
  and checkpoint validation. Add diagnostic candidates: frequency/IC,
  Kasiski, Friedman, runs, Markov and spectral persistence. Prespecify
  symbolization, window sizes, search range, null models, seeds, multiple
  testing and held-out tapes. Use Markov/null controls when appropriate.
- Compare exact-invariant-only, diagnostics-only (observational), and
  invariant plus diagnostic-prioritized recovery on matched tapes.
  Diagnostics propose verification order, not permission to accept output.
- Recovery state machine: VALID → SUSPECT → RECOVERING → VERIFIED or
  REFUSED. Bound retries and resources, restore a verified checkpoint
  or independently recompute, verify entire result and applicable logical
  class before publishing. No silent correction, guessed repair or
  rewriting original evidence. Use executing SPARK contracts for state
  and admission properties; report unsupported fault classes explicitly.

Acceptance: exhaustive single-fault injection on a declared small domain,
at least 1,000 deterministic held-out trials spanning declared fault/no-fault
classes, no accepted wrong output in tested domain, no wrong rejection
accounting, replay exact identities; count detected, missed, recovered,
refused and incorrectly accepted separately. Report false alarms, recovery
latency, overhead, localization accuracy and uncertainty. Demonstrate
unrecoverable and cancellation counterexamples. A zero observed miss count
is not proof of universal fault coverage. If diagnostics add no measured
benefit, retain the negative finding and do not admit them as authority.

## 7. QADA-202 — THE DIXON ENGINE

**Question:** Can the 64-channel algebra be represented exactly and its
useful identities be checked with native Ada, independent of speculative
physical interpretation?

Define D = C ⊗_R H ⊗_R O, dimension 2·4·8 = 64 over R, with
factorwise multiplication extended bilinearly and explicit parentheses.
Start with bounded signed integer coefficients, not arbitrary real arithmetic;
document overflow policy, coefficient domain and basis ordering.

- Native complex/quaternion/octonion multiplication, conjugation and tensor
  product; explicit sign convention and independent reference multiplication.
- Define basis index k = 32a + 8b + c for 0≤a<2, 0≤b<4, 0≤c<8.
  Implement native 64-bit modular masks, inverse decoding, popcount, set
  operations, partner transforms and explicit finite complement universe.
  Mask data is separate from numerical coefficient payload.
- Validate source-referenced channel cardinality, 24-channel triplet,
  9-channel submask and partner disjointness. Keep algebraic claims
  distinct from any physical interpretation of generations or colour.
- Enumerate bounded zero-divisor/annihilator families using exact products.
  Record left and right annihilation separately, nonzero witnesses and
  nonassociative counterexamples. Example u = I⊗i⊗1, u² = 1;
  (1+u)(1−u)=0, even though the two supports coincide.
- A separate optional GF(3) reduction must define its own algebra and
  validate its identities; characteristic two collapses signs and cannot
  silently serve as an equivalent signed algebra.
- Candidate native modules: codes/qec_dixon.*, codes/qec_dixon_masks.*;
  independent stdlib oracle; executing SPARK contracts for bounded indexing,
  masks, checked arithmetic and selected algebraic identities.

Acceptance: compare all 4,096 basis products and all 64³ basis associators
against independent exact implementation; exhaustive 64-channel encode/decode,
single-bit operations and bounded coefficient fixtures, signed cancellation,
zero-divisor and nonassociativity witnesses; at least 1,000 seeded mixed
products; reject out-of-range coefficients/overflow and invalid dimensions.
No claim of associativity, division algebra or general lossless compression.

## INV-TOMO-002 — THE KERNEL INTERSECTION

Owner-directed standalone implementation checkpoint after QADA-202 and
before QADA-203. See [protocol](research/INV-TOMO-002.md) and
[implementation](docs/INV-TOMO-002.md). Preserve QADA-202's original
experiment, oracle, sources and receipts. Compare the nine-row reduced
legacy stack with the nine-trit GF(81) quadratic signature, exact
rank/nullity, complete weight-one/two/three fault catalog, collision and
alias witnesses, conditional localization and matched costs. No
signature may confer recovery authority. Hilbert network remains planned.

## 8. QADA-203 — THE HILBERT NETWORK

**Question:** Is the donor's two-clock/selector addressing useful as a
deterministic routing topology when separated from physical interpretations?

- Explicit carrier C_n = 2^n, selector count 2^(C_n), HS(0)…HS(6).
  Distinguish seven indexed stages from six increments. At HS(6), the
  64-dimensional Dixon tensor product is not the sixth Cayley–Dickson
  algebra. Do not materialize 2^64 masks.
- Reconstruct and verify the exact H_0/H_mask/back conventions from pinned
  source; specify index base, boundary tag, carry/overflow behaviour and
  inactive mask. Until confirmed, label any alternative as a QEC-ADA
  proposed mapping rather than Marc's implementation.
- Develop a bounded channel graph with explicit links, capacities, costs,
  guards and payload IDs. Specify whether edges follow carrier hierarchy,
  partner transform, algebraic multiplication or an independent network
  rule; do not conflate these relations.
- Compare flat channel indexing, existing first-free/Strowger routing,
  BFS for unit weights and Dijkstra for nonnegative weights. Deterministic
  tie-break and canonical routes; preserve input/payload bytes.
- Keep route discovery, reservation, release, blocked/unreachable status
  and integrity admission separate. No actual network traffic or
  physical transport claim.

Acceptance: all channels, hierarchy levels and boundaries round-trip;
verify every source/destination pair on the 64-node reference topology
against an independent shortest-path oracle; test disconnected graphs,
ties, invalid indices, zero masks, blocked links, bounded congestion and
capacity. At least 1,000 deterministic allocation/release cycles with no
lost or duplicate payload and no leaked capacity. Measure routing costs,
path lengths, explored nodes and overhead; no speed claim without parity.

## 9. QADA-204 — THE ZERO-DIVISOR ROUTER

**Question:** Do exact annihilation relations add useful predictive or
structural information for routing and scheduling compared with simpler
mask and graph techniques?

- Construct a directed graph for left/right zero products on a finite
  declared set of nonzero algebra elements. Use exact signed coefficient
  products; preserve ordering/parentheses. Treat an annihilating pair as
  a candidate relation, not a proven independence or compatibility rule.
- Compare three predicates separately: disjoint occupancy masks,
  algebraic annihilation, and actual resource conflict/dependency
  predicate of the target workload. Include disjoint-support nonzero
  products and overlapping-support zero products as negative controls.
- Test whether graph-derived candidate routing or scheduling lowers cost
  under an independently defined feasibility contract. Never assume
  pairwise compatibility implies global or higher-order compatibility.
- Compare canonical first-free, shortest path, ordinary load balancing,
  mask-only and annihilation-guided policies on identical request tapes,
  topology and capacities. Measure completion, fairness, max load,
  latency, route cost, search work and failed reservations. Require
  actual resource checks before committing a route.
- Prespecify hypothesis, primary metric, admissible overhead and
  improvement criterion before held-out evaluation; record tuning
  separately and report all failures.

Acceptance: exact graph reproduction; verify every recorded zero-divisor
edge with independently computed products; test directional asymmetry,
nonassociative multi-step counterexamples and cancellation; prove or test
bounded route reservation/release invariants. At least 1,000 held-out
requests including adversarial conflicts and saturated resources. No
infeasible path or false acceptance in tested domain. Admit the heuristic
only if correctness gates pass and prespecified benefit is measured;
otherwise retain an observational graph and negative result.

## 10. QADA-205 — THE COMPRESSION DISCIPLINE

**Question:** Does a mask-plus-payload representation reduce real storage or
work on qualified workloads, after all metadata and validation are counted?

- Distinguish 64 Boolean occupancy flags (64 bits), 64 arbitrary trits
  (at least ceil(log2(3^64)) = 102 bits) and signed coefficient payloads.
  A 64-bit selector cannot encode an unrestricted Dixon element.
- Compare dense coefficient arrays, ordinary sparse index/value pairs,
  mask plus canonical ordered payload, and any qualified algebra-aware
  representation. Explicit bit order, byte order, coefficient range,
  schema, version and unique canonical representation.
- Round-trip exact payload and selection semantics; reject malformed,
  duplicate, truncated, oversized and noncanonical encodings.
  Zero coefficients, sign changes, cancellation and all-active cases
  must be handled without data loss.
- Measure serialized bytes, metadata, alignment, in-memory allocation,
  native post-exec RSS, encode/decode latency, setup and end-to-end cost.
  Compare same input/output, compiler flags and validation work; retain
  all densities and slower cases. Include conventional bitset baseline
  to distinguish useful generic sparsity from genuinely algebraic gain.
- Preserve QADA-106 scalar/cached/OPT evidence and workload identities;
  use separate schemas for new measurements.

Acceptance: exhaustive small-domain encoding oracle and at least 1,000
deterministic mixed-density round trips; boundary and adversarial cases;
no collisions for canonical admitted states, byte-identical replay,
full payload equality before timing. Use balanced A/B orders, raw samples,
median/distribution, preparation and process time, native post-exec RSS.
Claim only measured improvement for admitted domains. No general
compression or information-theoretic gain from annihilation alone.

## 11. QADA-206 — THE RESILIENT QUANTUM KERNEL

**Question:** Which independently qualified capabilities compose safely
and produce measurable benefits on classical QEC execution?

- Integrate only accepted QADA-200–205 functionality, in explicit opt-in
  research lanes first. Preserve the v1.0.0 mathematical kernel, decoder
  semantics and receipt compatibility; keep QADA-104 unpromoted.
- Provide native CLI demonstrations of fault observation, diagnostic
  analysis, verified recovery, algebraic channel mapping, deterministic
  routing and lossless data replay. Read-only QAM bridge retains unresolved
  guards. No new daemon, cloud dependency or network operation.
- Define immutable job snapshots, checked checkpoints and a bounded
  deterministic scheduler. Recovery never weakens QADA-105 operator
  authorization, consumes an operation twice or silently changes a
  historical receipt. Keep authorization separate from mathematical proof.
- Exercise fault-free, detected/recovered, detected/refused, missed-fault
  negative controls, malformed inputs, capacity, concurrency, interrupted
  commit and restart under explicit storage assumptions. Do not claim
  physical quantum self-correction or exactly-once distributed delivery.
- Execute existing native selftests, full regression, strict prior SPARK
  gates, new scoped production proof targets and independent oracles.
  Maintain exact-head reviewed proof/claim matrix and reproducible
  evidence package, including failed hypotheses and rejected candidates.
- Compare equivalent protected work against v1.0.0 and simpler algorithms.
  Measure overhead of diagnostics and recovery, including preparation,
  checkpoint costs and unsuccessful recovery; do not benchmark only
  successful paths.

Acceptance: complete existing release gates without weakening; ≥1,000
deterministic integrated cycles plus matched fault-injection battery,
full replay and no incorrect output accepted in the declared tested domain.
All production-linked proof claims list actual discharged and open
obligations. Owner reviews release candidate, source licensing, scientific
claims, CI and local SHA-256 inventory before creating v2.0.0. If an
experimental capability fails qualification, leave it isolated/disabled,
record why, and reassess the release scope rather than force promotion.

## LEAN-SPARK-001 — THE EXECUTABLE THEOREM

A cross-cutting programme across QADA-200–206. Retain Lean 4/Mathlib as a
permanent mathematical companion; do not replace general theorems with
bounded executable checks or force continuous mathematics into SPARK.

### Theorem-level allocation

The initial inventory covers all 16 substantive modules at snapshot A
(`formal/QSFormal/*.lean`). The following is a proposed allocation based
on source inspection, not a claim of an executed port or discharged proof.

| Module | Native Ada/SPARK target | Retain in Lean 4 |
| --- | --- | --- |
| Dixon | Exact bounded signed quaternion/octonion operations, triality and masks | General integer identities and original theorems |
| Ladungen | Signed basis permutations, bounded algebraic checks | General identities and conditional sector assumptions |
| Sektoren | Scaled integer projectors, sector invariants | Abstract projector identities and remaining rank/trace reasoning |
| Lesarten | Signed 2×2 transformations, finite symmetry checks | General integer identities and readout assumptions |
| QAM | Typed bounded tags, round-trip addressing, explicit guard predicates | Parametric models, axioms and closure theorems |
| Route | Finite route admission and path composition under a verified model | Abstract route theorem and its explicit composition assumption |
| Models | Finite total/empty countermodels and regression controls | General model constructions and equivalence results |
| Store | Bounded operational state machine, snapshot and atomicity contracts | Abstract list-based operational semantics |
| StoreProgress | Bounded transition/status, progress, atomicity and lineage | General program-length/lineage induction |
| ClockBound | Exact bounded rational formulas and denominator guards | Real-valued identities, uniqueness and stated assumptions |
| Zaehlung | Exact integer/half-integer counting and saturation checks | Real inequalities and conditional boost relations |
| Doublet | Exact rational matrices, projections and discrete symmetries | General trigonometric rotation results |
| StateDisk | Gram matrices, determinants, dot/cross products, bounded rational cases | Real spectral, geometry and trigonometric theorems |
| Boost | Bounded numerical transformations and invariant checks | General Lorentz and hyperbolic identities under hypotheses |
| Frames | Discrete permutations, rational frame transforms | General real/complex analytical statements |
| Entropy | Numerical evaluation only if required by a qualified workload | Entropy monotonicity, calculus, derivatives, integration and bounds |

All original theorems stay available at the pinned external source even
after a corresponding native port qualifies. The nine discrete/operational
modules are strong initial candidates; six analytical modules are partial
ports and Entropy is primarily Lean-only. These are planning categories,
not promises that every theorem has a feasible SPARK refinement.

### Refinement and evidence

- QADA-200 inventories theorem identifiers, source blobs, exact assumptions,
  quantifiers, domains and dependencies, including axioms, omissions and
  unproved hypotheses. Pin Lean/toolchain and Mathlib revisions from the
  admitted source; do not count declarations as verified results.
- Map Lean mathematical integers/naturals to explicitly bounded native
  types with overflow contracts or justified exact big-integer operations.
  A bounded proof is not a proof over unbounded integers. Preserve
  non-associative multiplication order, signs and independent oracles.
- For continuous results use exact rational reductions when possible;
  otherwise fixed-point/interval or bounded numerical algorithms with
  separately justified error bounds, defined rounding, admissible domains,
  singularities and failure modes. A tolerance test is conformance evidence,
  not a formal error bound or a proof of refinement.
- A Lean theorem is conditional on its premises; never promote an axiom,
  supplied composition law, model assumption or physical interpretation to
  a proven runtime property. SPARK proves contracts of the actual executing
  units. Prove the abstraction/refinement relation separately before
  describing the pair as dual-proved.
- Store/StoreProgress transition accounting belongs to a bounded research
  trace, not the QADA-105 security ledger. Do not persist every denial,
  consume trust quota or claim crash durability from abstract atomicity.
- Preserve a theorem registry with source commit/blob, qualified theorem
  name, original domain and assumptions, native representation and
  contract, Lean execution receipt, GNATprove receipt, refinement evidence,
  independent oracle/test inventory, numerical bounds (if applicable),
  open obligations and decision. Use independent evidence fields for
  each proof/test status; a classification is not a substitute for evidence.

| Classification | Meaning |
| --- | --- |
| DUAL_PROVED | Both relevant proofs and the correspondence/refinement are discharged |
| SPARK_BOUNDED | Native property proved only for the specified bounded domain |
| LEAN_ONLY | Deliberately retained as a mathematical theorem; record actual Lean verification status separately |
| NUMERICAL_BOUNDED | Numerical implementation with separately established error bound |
| CONFORMANCE_TESTED | Executed independent comparisons; no implied formal refinement |
| CONDITIONAL | Explicit premises/assumptions remain necessary |
| OPEN | Unproved, unavailable or unqualified obligation |

Suggested future paths: `formal/lean/` (independently authored or explicitly
licensed material), `formal/refinement/`, `formal/registry.json`, and existing
`spark/`, `codes/`, `routing/`, `invariants/`, `fixtures/`, `tests/`.
These are planned locations, not created modules. Keep donor source external
until licensing is agreed; do not execute donor code without separate owner
approval, review and isolation. Lean and Mathlib are proof-time only, not
native runtime dependencies.

### Verification lanes

| Lane | Responsibility |
| --- | --- |
| Native | Existing GNAT/GPRbuild compilation, regression and bounded execution |
| SPARK | Strict GNATprove on executing native units, with raw logs and open obligations |
| Lean | Independently pinned Lean/Mathlib checks of admitted mathematical statements, actual results/axiom audit |
| Conformance | Independent exact or bounded numerical oracle, refinement controls, canonical replay |

Keep all four status reports distinct; a missing tool, skipped check,
external-only proof or unproved refinement must be visible. Verify exact
source and toolchain identity; no synthetic proof receipts, weakening proof
flags or substituting tests for proofs. Add the Lean lane only when its
sources, dependencies, execution approval and licence are qualified; keep
the established native and SPARK lanes unchanged in the interim.

| Milestone | LEAN-SPARK-001 deliverable |
| --- | --- |
| QADA-200 | All 16 module inventory, theorem registry, exact source/assumption mapping and proof-lane plan |
| QADA-201 | Bounded Store/StoreProgress-inspired recovery transitions, atomicity and status contracts |
| QADA-202 | Dixon, Ladungen, Sektoren and Lesarten exact algebraic subset with independent parity |
| QADA-203 | QAM tag/shift, Models negative controls, Route finite refinement |
| QADA-204 | Exact annihilation and route feasibility contracts, explicit composition hypotheses |
| QADA-205 | Table/mask optimization refinement and lossless representation contracts |
| QADA-206 | Dual verification audit, integrated native proof and conformance receipts; retain Lean-only mathematics |

Acceptance: complete inventory and explicit disposition for every in-scope
theorem, qualified native/Lean/SPARK checks on exact pinned sources as
applicable, independent conformance and negative controls, no claim of
DUAL_PROVED without a discharged bridge. A Lean-only result is a valid
final disposition, not a failed port. Unqualified or unnecessary analytical
implementations may remain deferred; preserve the theorem and its scope.

## INV-TOMO-001 — THE ALGEBRAIC FAULT OBSERVATORY

Cross-cutting research programme, additive to QADA-202–206 and
LEAN-SPARK-001. See [research specification](research/INV-TOMO-001.md).
Study persistent perturbations as diagnostic signals, not as evidence of
self-stabilization. Compare conventional residual checks against independent
positional, quadratic, projector, annihilation and temporal signatures.
Detection, localization, recovery and convergence are separate claims.
Preserve the original QADA-201 protocol and results; retrospective analysis
and independently seeded prospective evaluation must be labelled separately.

| Milestone | Additional research deliverable |
| --- | --- |
| QADA-202 | Exact signed perturbation invariants, finite-field parity/check signatures, triality/projector controls; Lean/SPARK scope mapping |
| QADA-203 | Local route coverage, typed leakage and debt registers, unreachable and incomplete-topology witnesses |
| QADA-204 | Bounded fault-signature collision and observability analysis, compare annihilation with conventional conflict checks |
| QADA-205 | Compact signature representations, collision/coverage tradeoffs, equivalent-workload cost including verification |
| QADA-206 | Integrate only qualified diagnostic paths, persistent perturbation counterexamples and exact-versus-bounded termination contracts |

New reference snapshot: Quantum Sphaera source-only v5-r30, commit
`83cf83c7033da8624f91e15d656455264ded70fe`, supplementary to (not replacing)
QADA-200. H496 is conditional on its stated matrix premises; H416 rejects
the tested self-stabilization hypothesis. OP1–OP5, C5 and C6/T2 remain open
in the donor project. No physical interpretation is required for the
computational experiments; do not infer closure or recovery from a zero
signature or norm preservation. No donor source copied or executed.

Acceptance is defined by the research specification: prespecified matched
fault tapes and baselines, detection/localization denominators, signature
collision inventory, explicit observability and stability counterexamples,
exact admission maintained and measured costs. Negative findings are valid
research dispositions; no promotion based on a smaller residual alone.

## 12. Common engineering and research rules

- Native Ada/SPARK for authoritative bounded execution; Python stdlib and
  uv for independent oracles, experiments and receipts. No Docker,
  Kubernetes, Node/npm or cloud runtime dependencies by default.
  Lean 4/Mathlib are permanent companion proof-time tools under
  LEAN-SPARK-001; Wolfram and NumPy remain optional reference tools.
  Pin and separately authorize external execution. No new runtime
  dependency without justification.
- Keep structural checks, empirical diagnostics, proof, execution,
  mathematical equivalence, trust authorization and physical claims distinct.
  Statistical significance is not a correctness certificate.
- Freeze hypothesis, protocol, seeds, denominators, fault classes, held-out
  split and improvement criteria before evaluation. No retroactive threshold
  changes or promotion after inspecting data. Preserve negative results.
- Every receipt records schema, exact commit/tree, input/output identities,
  workload counts, algorithm/mode, environment and proof/test status;
  canonical serialization, SHA-256 inventory, independent semantic replay,
  atomic no-overwrite publication. Hashes alone are not proof of authenticity.
- No performance claim from operation counts, unbalanced trials, unequal
  workloads or inherited launcher memory. Preserve raw observations,
  failures, overhead and source/build/binary provenance.
- Existing local/donor gates, trust ledger and proof flags remain intact.
  Each PR has a bounded test inventory, executable positive and negative
  controls, independent review and explicit executed/not-run status.
  Do not assume tests executed simply because CI is green.
- New documents in docs/ and research/; new source in established native
  directories. Do not modify docs/reference/qec/. Maintain CODEOWNERS for
  new security/proof/evidence paths. No automatic merges/tags/deployments.

## 13. Exit dispositions

Use QUALIFIED, EXPERIMENTAL, NEGATIVE, BLOCKED or DEFERRED for each hypothesis.
A milestone may finish with a defensible negative result. Qualification
requires evidence for the specific admitted behaviour, not a desired outcome.

The roadmap establishes a research direction, not a physical theory.
Dynamic Phase 1J quantum syndrome extraction and genuine geometry-correlated
physical noise remain separate open research lanes.

**Correctness before optimization. Evidence before assertion.
Discovery before promotion.**
