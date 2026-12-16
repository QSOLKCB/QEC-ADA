<!-- SPDX-License-Identifier: MPL-2.0 -->
# QEC-ADA · The Harmonic Lattice

**Independent quantum error-correction research in Ada/SPARK and Python.**

[![Target v7.0.0](https://img.shields.io/badge/target-v7.0.0%20candidate-087F8C)](docs/RELEASE_NOTES_V7.md)
[![License MPL-2.0](https://img.shields.io/badge/license-MPL--2.0-blue)](LICENSE)
[![Ada 2022](https://img.shields.io/badge/Ada-2022-213E63)](qada502.gpr)
[![Python stdlib](https://img.shields.io/badge/Python-stdlib-306998)](GETTING_STARTED.md)
[![Lean 4.36.0](https://img.shields.io/badge/Lean-4.36.0-5463a8)](lean-toolchain)

[![Correctness](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/validate.yml/badge.svg?branch=main)](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/validate.yml)
[![Glass Box](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/qada601.yml/badge.svg?branch=main)](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/qada601.yml)
[![Switchboard](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/qada602.yml/badge.svg?branch=main)](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/qada602.yml)
[![Triple Lattice](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/qada603.yml/badge.svg?branch=main)](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/qada603.yml)
[![Observatory](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/qada604.yml/badge.svg?branch=main)](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/qada604.yml)
[![Coincidence](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/qada605.yml/badge.svg?branch=main)](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/qada605.yml)
[![Spectral](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/qada606.yml/badge.svg?branch=main)](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/qada606.yml)
[![Supervisor](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/qada607.yml/badge.svg?branch=main)](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/qada607.yml)
[![Inquisition](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/qada608.yml/badge.svg?branch=main)](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/qada608.yml)
[![Nested qualification](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/qada709.yml/badge.svg?branch=main)](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/qada709.yml)
[![Geometric Shield](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/qada706.yml/badge.svg?branch=main)](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/qada706.yml)
[![Harmonic Lattice](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/qada703.yml/badge.svg?branch=main)](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/qada703.yml)

Historical source-bound replay at the pre-dossier and dossier revisions

[![VI dossier (frozen)](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/qada610.yml/badge.svg?branch=main)](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/qada610.yml)
[![V Inquisition (frozen)](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/qada508.yml/badge.svg?branch=main)](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/qada508.yml)
[![V candidate (frozen)](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/qada509.yml/badge.svg?branch=main)](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/qada509.yml)
[![VI candidate (frozen)](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/qada609.yml/badge.svg?branch=main)](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/qada609.yml)

[Getting started](GETTING_STARTED.md) · [Generation VI dossier](docs/QADA610_REVOLUTION_DOSSIER.md) · [Generation VI notes](docs/RELEASE_NOTES_V6.md) · [Limitations and negative evidence](docs/QADA610_LIMITATIONS.md) · [Roadmap VI](ROADMAP-V6.md) · [Historical documentation](docs/README.md)

## Generation VII · v7.0.0 research candidate

[Qualification and reproduction guide](docs/QADA709_HARMONIC_LATTICE.md) · [Candidate release notes](docs/RELEASE_NOTES_V7.md) · [Fixed protocol](research/QADA709_PROTOCOL.md)

**QADA-707–709** connect five four-mode GKP blocks to two packed ququart words. The native decoder accepts only the measured syndromes. Independent checks cover all 65,536 joint syndrome pairs and every pattern of a single outer word. An identical logical error on all five sites can still pass every outer check.

The fixed experiment reports corrected, unresolved and logical outcomes separately. Direct cancellation helped on matched tones. The shield gave mixed results and stays experimental. The dossier command builds the source archive, qualification records and report locally. Owner qualification and release are separate steps.

[The Harmonic Lattice · QADA-700–703](docs/QADA700-703_HARMONIC_LATTICE.md) adds an opt-in E8 geometry, native nearest-point decoder, four-mode GKP tableau and paired displacement laboratory. The Generation VI ququart decoder remains independent. QADA-610 replays the original dossier at `339bfd5`.

[The Harmonic Observer, Counterwave and Geometric Shield · QADA-704–706](docs/QADA704-706_GEOMETRIC_SHIELD.md) compare three control policies on the same noisy observations. The counterwave helped on matched tones. A delayed or unrelated sensor made performance worse, and steering towards E8 boundaries had mixed results. Both controllers remain opt-in simulations.

## Generation VI · The Glass Box Revolution

<p align="center">
  <img src="assets/qec-ada-v6-banner.svg" alt="QEC-ADA — The Glass Box Revolution, Generation VI, QSOL-IMC" width="1200">
</p>


**Switch the requests. Preserve the mathematics. Expose the evidence. Isolate the execution.**

Generation VI builds an optional observation and governance architecture around the unchanged native packed-ququart radius-one decoder. It independently reimplements selected mathematical and engineering ideas from [QSOLKCB/QEC](https://github.com/QSOLKCB/QEC), not a complete mechanical port. The native decoder remains directly usable without the Switchboard, Observatory, Supervisor, external frameworks, network, GPU, Node/npm or Docker.

The qualified research target is v6.0.0; publication and production promotion are not authorized by a test receipt. The owner-qualified pre-dossier commit is [0273f5e](https://github.com/QSOLKCB/QEC-ADA/blob/0273f5ee7888bb2606ea4a93611ab99214401191/docs/QADA609_GLASS_BOX_REVOLUTION.md), tree `e5e7d60cc74327985936f3c379884fb1062c1e51`. PR #70 passed all 26 observed CI workflows on its head; the owner validated the matching merged tree and separately executed Lean 4.36.0. The dossier refresh is a distinct source revision and requires its own qualification.

```mermaid
flowchart LR
    O[Operator] --> S[Switchboard]
    S --> G[Typed Glass Box]
    D[Direct native path] --> G
    G --> N[Native Ada decoder]
    N --> E[Immutable receipt]
    E --> V[Observatory]
    V --> L[Triple Lattice]
    V --> C[Coincidence / spectral evidence]
    C --> U[Supervisor]
    V --> U
    U --> R[Reservation guard]
    R -. Review only .-> O
```

The decoder accepts an ideal measured 8-bit syndrome for the fixed packed [[5,1,3]]_4 model and a fixed radius-one policy. FOUND means a syndrome-consistent representative, not logical success. Refusal carries no correction; offline physical-truth evaluation is separate. Routing and observation cannot change mathematical authority. The guarded v6 entry point preflights history and withholds proposals losing existing simulated reservations; it never executes a future plan.

## Quick start

```sh
git clone https://github.com/QSOLKCB/QEC-ADA.git
cd QEC-ADA
git rev-parse HEAD HEAD^{tree}
gprbuild -p -P qada502.gpr -cargs:Ada -O2 -gnata
./build/bin/qec_ququart_oracle_cli decode packed-ququart.v1 0
gprbuild -p -f -P qada603.gpr -cargs:Ada -O2 -gnata -gnatwe
./build/bin/qec_lattice_603_cli transform 3 2 0 0000000000000000 0000000000000000
```

The first command prints `0 0`; the second native CLI prints two zero words. Use Python 3.11+ (prefer `uv run --no-project python`), GNAT with Ada 2022 support and GPRbuild. Lean is optional for direct execution; use the pinned toolchain for scoped proof. [Full commands and replay guide](GETTING_STARTED.md).

## Ten missions

| Mission | Guide | Scope |
|---|---|---|
| QADA-600 | [MORIARTY EXCAVATION](docs/QADA600_MORIARTY_EXCAVATION.md) | Historical architecture, provenance and rights |
| QADA-601 | [GLASS BOX](docs/QADA601_GLASS_BOX.md) | Typed syndrome-only native admission |
| QADA-602 | [SWITCHBOARD](docs/QADA602_SWITCHBOARD.md) | Whole-request deterministic routing |
| QADA-603 | [TRIPLE LATTICE](docs/QADA603_TRIPLE_LATTICE.md) | Packed geometry, masks, 48 symmetries |
| QADA-604 | [OBSERVATORY](docs/QADA604_OBSERVATORY.md) | Five-stage read-only observation |
| QADA-605 | [COINCIDENCE ENGINE](docs/QADA605_COINCIDENCE_ENGINE.md) | Friedman/Kasiski and matched nulls |
| QADA-606 | [SPECTRAL INVARIANT](docs/QADA606_SPECTRAL_INVARIANT.md) | Exact shared lag representation |
| QADA-607 | [SUPERVISOR](docs/QADA607_SUPERVISOR.md) | Bounded advisory governance |
| QADA-608 | [SECOND INQUISITION](docs/QADA608_SECOND_INQUISITION.md) | Adversarial witnesses and scoped proof |
| QADA-609 | [GLASS BOX REVOLUTION](docs/QADA609_GLASS_BOX_REVOLUTION.md) | Guarded proposal and reproducible candidate |
| QADA-610 | [REVOLUTION DOSSIER](docs/QADA610_REVOLUTION_DOSSIER.md) | Publication, owner evidence and source identity |

## Evidence at a glance

| Qualified scope | Result |
|---|---:|
| Fixed syndrome domain | 256; 76 FOUND / 180 refusals |
| QADA-608 clean native decisions per run | 1,792 |
| Cube addresses and symmetries | 664 / 48 |
| Combined GF(4) word-aligned payload + occupancy | 256 bytes |
| QADA-605 frozen synthetic streams | 60 |
| QADA-606 independent Fourier bins | 18,240 |
| QADA-607 finite prefix comparisons | 15,625 |
| Scoped Lean theorems | 3, owner execution PASS |

Lattice storage excludes metadata and process allocation. The 3³ and 5³ views are lossy observations, not physical layouts or complete encodings of the 8³ source.

### Performance — matched owner experiment

| Mode | Median (ms) | p95 (ms) |
|---|---:|---:|
| Direct native | 80.172 | 81.879 |
| Glass Box | 136.701 | 138.309 |
| Routed, observer off | 139.884 | 140.483 |
| Routed, all views | 138.780 | 146.200 |
| Separate lag calculation | 3.445 | 3.459 |
| Shared lag invariant | 0.652 | 0.697 |

The lag workload showed **5.286× throughput and 81.08% less elapsed time** for the selected matched output (owner-reported full-precision ratio; table rounded). Six alternating rounds, one warmup per mode. Routes use 64 ordered syndromes; lag uses a separate 168-slot masked categorical sequence. Host wall time, including subprocesses where applicable; not native kernel acceleration. The separate lag baseline computes additional unused fields. The apparent -0.79% observer overhead is timing variation, not an acceleration or zero-cost claim.

### Formal evidence and limitations

The same theorem source first failed at Elan initialization (no default toolchain), then passed with Lean 4.36.0. Both receipts are preserved under [fixtures/qada610](fixtures/qada610/). The proof covers abstract protected-field preservation, base-4 roundtrip and conditional route erasure; implementation refinement to Ada/Python remains **NOT_ESTABLISHED**. No physical threshold, circuit-level recovery, durable HOLD or production adaptive promotion is claimed.

The original AUTO 2→1 delivery counterexample and three-call malformed-receipt replay limitation are preserved; the new guard only addresses those on its optional path. Friedman correctly identified 16/16 planted periods; Kasiski 15/16, with one missed, one false alarm and four insufficient null cases. These are small synthetic cohorts, not universal accuracy or calibrated statistical guarantees. See the [complete limitations register](docs/QADA610_LIMITATIONS.md).

## Six generations

| Generation | Research programme |
|---|---|
| I | [The Verified Quantum Kernel](ROADMAP.md) |
| II | [The Self-Correcting Machine](ROADMAP-V2.md) |
| III | [The Persistence Engine](ROADMAP-V3.md) |
| IV | [The Adaptive Quantum Decoder](ROADMAP-V4.md) |
| V | [The Packed Revolution](ROADMAP-V5.md) · [Guide](docs/QADA509_PACKED_REVOLUTION.md) |
| VI | [The Glass Box Revolution](ROADMAP-V6.md) |

Earlier released guidance and all old blobs remain accessible at the [pre-dossier README](https://github.com/QSOLKCB/QEC-ADA/blob/0273f5ee7888bb2606ea4a93611ab99214401191/README.md) and [pre-dossier getting-started guide](https://github.com/QSOLKCB/QEC-ADA/blob/0273f5ee7888bb2606ea4a93611ab99214401191/GETTING_STARTED.md). The historical reference mirror is unchanged.

## Attribution and licence

QSOL-IMC / Trent Slade and contributors; MPL-2.0 for QEC-ADA, with historical sources and third-party rights recorded in [NOTICE](NOTICE) and [THIRD_PARTY_LICENSES](THIRD_PARTY_LICENSES/).

Special thanks to **Marc Brendecke** ([@Moriarty1982](https://github.com/Moriarty1982), ORCID 0009-0009-4034-598X) for inspiring the recurrence, matched Markov null, categorical spectral identity and optional evidence interoperability investigations. The source dossier pins [QuantumSphere-Unfold](https://github.com/Moriarty1982/QuantumSphere-Unfold) and the QAM handoff; no donor source copied or executed in Generation VI, no claimed QAM compatibility or transferred proof. See [QADA-600](docs/QADA600_MORIARTY_EXCAVATION.md).

**Mathematical integrity · architectural independence · computational efficiency · reproducible evidence.**
