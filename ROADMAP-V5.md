<!-- SPDX-License-Identifier: MPL-2.0 -->
# MISSION QEC-ADA V — THE FOURTH STATE

**Proposed programme; target v5.0.0.** No implementation or release is implied by this roadmap.
Released v4.0.0: [The Adaptive Quantum Decoder](https://github.com/QSOLKCB/QEC-ADA/releases/tag/v4.0.0), commit `ff1762f147826b9e37841fadb5018742cb462758`.
Planning baseline: main `7c34dfe28482465413638662fcdc299481e5ac8d`, tree `e2c77ba3e1d29efd5de52e19f50d580e8effb128`.

**Discover · Differentiate · Encode · Observe · Recover · Verify · Optimize.**

## Objective

Extend the independent Ada/SPARK decoder architecture to four-dimensional quantum systems, with exact discrete arithmetic, independent quantum-state simulation, and evidence-gated native acceleration. Preserve Generations I–IV, existing interfaces and historical evidence. New production decoder code belongs in dec/. No dependency on external providers for core operation.

A four-state symbol fits in two bits; a phase-independent single-site Pauli label needs four bits. A ququart is a four-dimensional Hilbert space, not a claim about physical hardware. Distinguish three operator models:

- Cyclic Weyl: X|j> = |j+1 mod 4>, Z|j> = i^j|j>, ZX = iXZ. Exponents live in Z/4Z; nonzero zero divisors forbid field elimination.
- GF(4): polynomial basis GF(2)[a]/(a²+a+1), trace to GF(2), displacement commutator determined by trace of the symplectic product. Addition is XOR, multiplication is not integer mod 4.
- Packed two-qubit Pauli: binary symplectic coordinates with an explicit trace-dual conversion from GF(4). Retain complex phases for coherent operator expansions, not merely phase-free labels.

Full uniformly weighted nonidentity Pauli/Weyl depolarization gives the same channel with matched p, but biased, coherent and correlated channels need not agree. Correcting a complete single-site operator basis also corrects its linear span under the Knill–Laflamme conditions; a different basis alone is not a reason for decoder failure. Stabilizer rank/commutation over a ring cannot be inferred from field algorithms.

## Starting evidence

See [the December 8 evidence archive](research/fourth-state/evidence/2026-12-08/README.md). Owner-reported QuTiP 5.3.1 runs contain 34 distinct PASS checks, including all 16 GF(4)/packed phase-free correspondences, four GF(4)/cyclic correspondences in the declared basis, and six matched depolarization probabilities. Source files and dependency lock are not yet provided. One remote QIR simulator counts record reports 1000/1000 in 100 for the negative phase control. Other jobs have completion/failure metadata only; no physical fidelity claim.

## Implementation sequence

Each mission is a separately reviewable PR with a frozen protocol, guide, independent evaluator, deterministic fixtures, negative controls, limitations and owner receipt. Version numbers below are candidates, not publication authorization.

| Mission | Candidate | Scope |
|---|---|---|
| QADA-500 · THE GREAT EXCAVATION | v4.1.0 | Source-bound donor inventory and preliminary evidence admission |
| QADA-501 · THE FOURTH STATE | v4.2.0 | Typed GF(4), Z4 and packed Pauli kernels; independent matrix correspondence |
| QADA-502 · THE QUQUART ORACLE | v4.3.0 | Five-site packed code, million-pattern exact classification and QuTiP code-space recovery |
| QADA-503 · THE NEXUS ENGINE | v4.4.0 | Reversible geometry, four matchings and structured perturbations |
| QADA-504 · THE SWITCHING ENGINE | v4.5.0 | Sparse syndrome transport, routing and deterministic scheduling |
| QADA-505 · THE HARMONIC OBSERVER | v4.6.0 | Acoustic/spectral observation, fail-closed receiver and offline laboratory |
| QADA-506 · THE INFORMATION ENGINE | v4.7.0 | Observation kernels, admissibility, ambiguity and recovery invariants |
| QADA-507 · THE ADAPTIVE QUQUART | v4.8.0 | Joint and repeated-measurement decoding, bounded search and held-out comparisons |
| QADA-508 · THE INQUISITION | v4.9.0 | Adversarial conformance, independent proof and compiler audit |
| QADA-509 · THE PACKED REVOLUTION | v5.0.0 candidate | Matched native optimization and final qualification |

### QADA-500 — excavation
Use [donor pins](research/fourth-state/DONORS.md), resolve actual file paths and Git blobs, verify licenses, record exact commit and tree, dependency closure, rights and boundaries before any reuse. Historical QEC v170.0.0 and v170.1.0 are primary; v169.6.9 and v177.2 are ternary controls. Recover missing owner source/lock hashes and raw job counts with bit-order documentation; retain failures and unknowns. No donor execution without existing opt-in. Gate: independently validate complete admitted source identities; missing evidence is NOT_RUN, not PASS.

### QADA-501 — algebra
Implement separate Ada types and serialization IDs for GF(4), Z4, binary symplectic, and phase-bearing operator data; reject mixed-model dispatch. Exhaust all 16 local addition/multiplication pairs, 64 triples, all 16 field displacements and 256 commutator pairs, nonzero inverse cases and ring zero-divisor negatives. Verify field/packed bijection and full complex change-of-basis coefficients with QuTiP and independent exact integer/complex-phase fixtures. SPARK contracts plus actual scoped proof receipts (or NOT_RUN). Preserve GF(2)/GF(3) results and CLI compatibility.

### QADA-502 — exact oracle and quantum recovery
Extract and independently reconstruct the declared historical packed [[5,1,3]]_4 stabilizer code; validate 10-qubit representation, commutation, rank eight binary generators, four-dimensional code space and distance three in site weight. Verify logical operators and all 76 identity/single-site representatives. Enumerate all 16^5 = 1,048,576 phase-free packed Pauli patterns; compare per-pattern syndrome, correction/refusal and stabilizer-equivalence outcome against pinned reference. Historical weight enumerator (release-reported; re-execution required):

| Weight | Total | Corrected | Detected uncorrectable | Logical failure |
|---:|---:|---:|---:|---:|
| 0 | 1 | 1 | 0 | 0 |
| 1 | 75 | 75 | 0 | 0 |
| 2 | 2250 | 0 | 1800 | 450 |
| 3 | 33750 | 300 | 23400 | 10050 |
| 4 | 253125 | 5175 | 178200 | 69750 |
| 5 | 759375 | 13905 | 533880 | 211590 |

Total corrected 19,456; detected 737,280; logical failure 291,840. Compare exact independent-per-site channel FER polynomial, leading 10p² under this declared decoder. Do not equate uniform enumeration with physical noise probability.

QTIP-003: build explicit 1024x4 encoding isometry using independently checked stabilizers; verify V†V = I, code projector, logical action, Knill–Laflamme overlaps for identity plus 75 single-site packed errors. Test all 75 cyclic errors separately and coherent linear combinations, amplitude damping, entangled reference and trace-preserving syndrome-conditioned recovery. Use sparse operators and isometries; no dense 1024²-by-1024² superoperator. Predeclare tolerances, measure logical entanglement fidelity (squared overlap), leakage and trace, with uncorrectable multi-site controls. No planted fault labels in recovery. An independently constructed native cyclic code, if attempted, is a separate research contract, not the same stabilizer by assumption.

### QADA-503 — geometry
Pin NEXUS v1.0.0; derive cuboctahedral graph, four disjoint perfect matchings and reversible Z4 lattice independently. Verify complete matching coverage, forward/inverse parity, bounded deterministic trajectories and Rust/Lean scope. Compare structured schedules with shuffled/matched marginals; no geometry-to-physical-noise inference. No automatic decoder authority or mandatory Rust/GPU dependency.

### QADA-504 — switching
Excavate Strowger/Panel/Crossbar, ESS, TDM and packet fabric evidence. Map declared syndrome envelopes to sparse deterministic transport with ownership, capacity, bounds, contention, replay, explicit drop/reorder/duplicate/timeout outcomes and independent continuity checks. Verify transport preserves bytes and observation identity, not decoder correctness. Isolate ideal and imperfect readout.

### QADA-505 — observer
Use QEC acoustic transport, SONIFICATION and SPECTRAL as independent research donors. Implement opt-in synthetic PCM symbol transport and calibrated receiver; separate original/noisy/filtered/candidate/verified observations. Validate rejection of ambiguity, aliasing, incorrect tones and rehashed corruption. Build local-first offline viewer of operator matrices, syndrome histories, exact FER and evidence receipts. Audio and spectral features are declared mappings, not physical quantum measurements.

### QADA-506 — information
Use UFT-ID 3.0 and existing invariant work to formalize state, admissibility, observation map, recovery, transport and information functional separately. Compute observation kernels/collisions and coset ambiguity, counterexamples to universal monotonicity, and safe refusal. Information scores cannot grant correction authority. Test exact finite witnesses and preserve contradictory observations.

### QADA-507 — adaptive decoder
Extend v4 joint BP/OSD and temporal candidate pool to the packed model with bounded iterations and exact logical-coset verification. Compare scalar baseline, native joint decoder, geometry/history/adaptive policies using identical priors and observations, same-pool ablations and whole-code-family holdouts. Compare ideal, phenomenological readout and circuit-level noise only within matched models. Record logical failure, refusal/coverage, latency and memory; never count syndrome cancellation alone as recovery. QuTiP reference for bounded channels, no million dense simulations. Include biased, correlated, coherent and leakage tests with explicitly distinct evaluators; report negative results, no universal threshold.

### QADA-508 — inquisitor
HERESY-style mutation tests: phase sign, inverse order, endianness, trace-dual mapping, field/ring substitution, wrong stabilizer rank, logical residual, incomplete corpus, receipt tampering, non-CPTP channel, malformed QASM/QIR. Compare whole unitary up to a single global phase; controlled global phases cannot be discarded inside a branch. Preserve failed provider jobs, separate submission/compile/runtime/counts states and compiler artifacts. Remote hardware experiments optional, separately approved and budgeted; no secrets, automatic submissions or paid CI. Use independent SPARK/Lean proof only for actual checked scope.

### QADA-509 — optimization and release
Scalar Ada is mandatory baseline; investigate table, packed 64-bit XOR, bit-slicing, sparse syndrome reuse and optional SIMD with pinned OPT methodology. Qualify exact output/order/refusal/digest parity before timing. Exhaust full million corpus plus larger deterministic cases, tail sizes and invalid input, replay under fresh processes. Use matched alternating A/B trials, warm-up and separately reported setup/steady-state costs, p50/p95 and RSS, compiler flags, CPU/OS versions and raw receipts. Report elapsed-time reductions (15/30/50% exploratory targets only) and throughput ratios independently; no assumed advantage from four-state packing. Owner's reported 15% ternary improvement needs its own pinned workload receipt, not a four-state baseline. Preserve old releases, workflows, proof coverage, Python/Bun parity where applicable, and offline docs. No v5 tag or publication before owner approval.

## Permanent companions and release gates

- QADA-MINE-V: immutable source and license inventory, source-specific dossier before each PR.
- QADA-QTIP-001: isolated optional QuTiP research lane (uv, Python 3.13, resolved lock); no changes to core runtime dependencies. QTIP-001/002 owner runs preserved; QTIP-003 onward prospective.
- QADA-QIR-001: independent compiled gate semantics and remote execution receipts. Retrieve positive/negative matched counts and Rigetti readouts before interpreting hardware. Do not use bitstring ordering without documentation.
- QADA-OPT-V: correctness-gated benchmark ladder; preserve original and optimized evidence, rollback path, no automatic promotion.
- All existing regression suites and native builds remain mandatory; scoped proof is separate. CI must run offline or without paid remote APIs. No Docker, Node/npm or mandatory cloud/GPU. Keep scripts stdlib where practical; uv run, pinned Bun only where useful.
- Archive data must be inert, SHA-256-bound, append-only and independently reconstructed when possible. Full provenance requires original sources and lock; receipts are not authentication by themselves. No fabricated counts, source identities, proof or physical claims.

Release requires each mission reviewed, source-bound evidence accepted, exact-head CI and owner qualification, explicit unresolved research limitations, and independently verified logical outcomes. Not every research hypothesis needs to succeed; every claim needs its declared gate.

## QADA-500 implementation candidate

[Protocol](research/QADA500_PROTOCOL.md) · [Guide and FER commands](docs/QADA500_EXCAVATION.md). Static source inventory and independent exact/sampled packed FER reference implemented; owner donor-object qualification and missing original evidence remain pending. QADA-501 not implemented.

## QADA-501 implementation candidate

[Protocol](research/QADA501_PROTOCOL.md) · [Native algebra guide](docs/QADA501_FOURTH_STATE.md). Separate field, ring, phase-bearing packed Pauli and word kernels; independent exact and optional QuTiP comparisons. Owner qualification and scoped proof pending. QADA-502 remains prospective.

## QADA-502 implementation candidate

[Protocol](research/QADA502_PROTOCOL.md) · [Native oracle and quantum recovery guide](docs/QADA502_QUQUART_ORACLE.md). Fixed packed code, full native differential and numerical quantum recovery; qualification pending. QADA-503 remains prospective.

## QADA-503 implementation candidate

[Protocol](research/QADA503_PROTOCOL.md) · [Geometry engine guide](docs/QADA503_NEXUS_ENGINE.md). Native reversible lattice, atlas walk, full state parity and synthetic matched-marginal experiments; qualification pending. QADA-504 prospective.

## QADA-504 implementation candidate

[Protocol](research/QADA504_PROTOCOL.md) · [Switching engine guide](docs/QADA504_SWITCHING_ENGINE.md). Six bounded classical transport models with exact native/reference replay and independent receiver checks; qualification pending. QADA-505 prospective.

## QADA-505 implementation candidate

[Protocol](research/QADA505_PROTOCOL.md) · [Harmonic observer guide](docs/QADA505_HARMONIC_OBSERVER.md). Native PCM receiver, independent replay and offline viewer; qualification pending. QADA-506 prospective.

## QADA-506 implementation candidate

[Protocol](research/QADA506_PROTOCOL.md) · [Information engine guide](docs/QADA506_INFORMATION_ENGINE.md). Conditional observation fibres, exact coset census, ambiguity/refusal diagnostics, finite information counterexamples and harmonic witnesses. Qualification pending; QADA-507 prospective.

## QADA-507 implementation candidate

[Protocol](research/QADA507_PROTOCOL.md) · [Adaptive guide](docs/QADA507_ADAPTIVE_QUQUART.md). Native fixed-code exact joint and temporal likelihoods, bounded reference BP/OSD and same-pool controls. Candidate only; circuit-level and whole-code-family evaluation remain deferred, no decoder promotion.

## QADA-508 implementation candidate

[Protocol](research/QADA508_PROTOCOL.md) · [Inquisition guide](docs/QADA508_INQUISITION.md). Hostile transcript and receipt mutations, whole-unitary QASM/QIR witness, actual compiler optimization parity and frozen provider inventory. Qualification pending; QADA-509 prospective.

## QADA-509 implementation candidate

[Protocol](research/QADA509_PROTOCOL.md) · [Packed Revolution candidate guide](docs/QADA509_PACKED_REVOLUTION.md). Native scalar/packed batch parity, correctness-gated alternating A/B measurements and offline source archive. Release approval remains with owner; earlier negative outcomes and proof scopes preserved.
