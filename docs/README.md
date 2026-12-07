# QEC-ADA documentation index

This directory separates **current implementation guidance** from **archived
QEC reference material**. The original QEC documents have not been rewritten.

| Start here | Purpose |
| --- | --- |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Native design, execution and proof boundaries |
| [PORTING.md](PORTING.md) | Historical QEC-to-Ada migration sequence |
| [Generation I roadmap](../ROADMAP.md) | Completed v1.0.0 milestones and scope |
| [Generation II roadmap](../ROADMAP-V2.md) | Released resilience research, QADA-200–206 and Lean/SPARK |
| [Generation III roadmap](../ROADMAP-V3.md) | Active persistence research |
| [Generation IV roadmap](../ROADMAP-V4.md) | Active quantum decoder research |
| [QADA-300 Persistence Lab](QADA300_PERSISTENCE_LAB.md) | Bounded recurrence and exact null models |
| [QADA-301 Compensator](QADA301_COMPENSATOR.md) | Exact GF(3) symmetry sectors and observation partitions |
| [QADA-302 Dirac Bridge](QADA302_DIRAC_BRIDGE.md) | Finite-field compressed square and coupling controls |
| [QADA-303 Rainbow Archive](QADA303_RAINBOW_ARCHIVE.md) | Bounded SQLite diagnostic history, exact lookup and replay |
| [QADA-304 Hidden State](QADA304_HIDDEN_STATE.md) | Exact rational supervised HMM and grouped diagnostic evaluation |
| [QADA-305 Newton Engine](QADA305_NEWTON_ENGINE.md) | Bounded continuous refinement and grid comparison |
| [QADA-306 Adaptive Kernel](QADA306_ADAPTIVE_KERNEL.md) | Matched diagnostic ordering and native full-result gate |
| [QADA-307 Persistence Engine](QADA307_RELEASE_AUDIT.md) | Held-out qualification and owner release gate |
| [QADA-400 Decoder Interface](QADA400_DECODER_INTERFACE.md) | Syndrome-only contracts, exact bounded oracle and native adapters |
| [QADA-401 Belief Propagation](QADA401_BELIEF_PROPAGATION.md) | Sparse GF(2)/GF(3) flooding, full-state reference parity and experimental reuse |
| [PHASE1A_DECODER_ROUTING.md](PHASE1A_DECODER_ROUTING.md) | Fixed qutrit decoder, OPT reuse and classical deterministic routing |
| [PHASE1B_CONFIGURABLE.md](PHASE1B_CONFIGURABLE.md) | Configurable GF(3) stabilizer validation, OPT binding and tests |
| [PHASE1C_TANNER_SPECTRAL.md](PHASE1C_TANNER_SPECTRAL.md) | Native Tanner/SPECTRAL observations, sonification and Strowger replay |
| [PHASE1D_SPARSE_SPECTRAL.md](PHASE1D_SPARSE_SPECTRAL.md) | SCC-aware recurrent-block spectral modes, IPR and edge energy |
| [PHASE1E_SCALED_SPECTRAL_BP.md](PHASE1E_SCALED_SPECTRAL_BP.md) | Scaled sparse observatory, classical BP failures and retained negative result |
| [PHASE1F_GRAPH_BLOCKED_QEC_BP.md](PHASE1F_GRAPH_BLOCKED_QEC_BP.md) | Topology-blocked uncertainty and actual pinned QEC BP comparison |
| [PHASE1G_QEC_CSS_FAMILY.md](PHASE1G_QEC_CSS_FAMILY.md) | Source-pinned CSS/QLDPC Tanner admission and family-blocked BP |
| [PHASE1H_EXTERNAL_CSS.md](PHASE1H_EXTERNAL_CSS.md) | Independently published CSS source matrices, licensing, publisher holdout and executed evidence |
| [PHASE1I_CSS_PAULI_LOGICAL.md](PHASE1I_CSS_PAULI_LOGICAL.md) | Syndrome-only Pauli CSS decoding, stabilizer coset/logical outcomes and source-bound replay |
| [GUI.md](GUI.md) | Universal offline browser UI and its limits |
| [REFERENCE.md](REFERENCE.md) | Donor source, exact-copy policy and omissions |
| [reference/qec/](reference/qec/) | Verbatim QEC documentation and labs |
| [../research/](../research/) | New research proposals |
| [../codes/](../codes/) | GF(3) finite-field source |
| [Decoder capability index](../decode/README.md) | Current native/experimental decoders, domains and outstanding work |
| [../invariants/](../invariants/) | SPARK-oriented invariant contracts |
| [../fixtures/](../fixtures/) | Manifest and reference vectors |

## CLI discovery

~~~sh
uv run --no-project python scripts/qecada.py docs list --json
uv run --no-project python scripts/qecada.py docs search decoder
uv run --no-project python scripts/qecada.py docs show architecture/INVARIANTS.md
~~~

The CLI returns paths relative to `docs/reference/qec`, so tooling can use
them as stable IDs independently of working directory. No network required.

## Current scope

Generation I is released as [v1.0.0 — The Verified Quantum Kernel](https://github.com/QSOLKCB/QEC-ADA/releases/tag/v1.0.0).
The released native kernels and research lanes have separately documented
execution, proof and experimental limits; the correlated decoder remains
experimental. The archived QEC material is reference context, not a claim
of complete native parity. Generation II is released as v2.0.0. Generation III begins with QADA-300.
See the [decoder capability index](../decode/README.md) and
[active roadmap](../ROADMAP-V3.md). The resilience programme does not
establish new general quantum decoding capabilities.


- [QADA-102 — Native toric engine](QADA102_TORIC_ENGINE.md)

- [QADA-103 — Production proof discipline](QADA103_PROOF_DISCIPLINE.md)

- [QADA-104 — Correlated decoder](QADA104_CORRELATED_DECODER.md)

- [QADA-105 — Trusted evidence kernel](QADA105_TRUSTED_EVIDENCE.md)

- [QADA-106 — Performance observatory](QADA106_PERFORMANCE_OBSERVATORY.md)

- [QADA-402 — The Joint Decoder](QADA402_JOINT_DECODER.md)

- [QADA-403 — The Spacetime Decoder](QADA403_SPACETIME_DECODER.md)

- [QADA-404 — The Correlation Engine](QADA404_CORRELATION_ENGINE.md)

- [QADA-405 — The Persistent Decoder](QADA405_PERSISTENT_DECODER.md)

- [QADA-406 — The Adaptive Quantum Decoder](QADA406_ADAPTIVE_DECODER.md)

- [QADA-OPT-002 — Qualification Acceleration](QADA_OPT002_QUALIFICATION.md)
