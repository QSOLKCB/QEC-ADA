<!-- SPDX-License-Identifier: MPL-2.0 -->
<p align="center">
  <img src="assets/qec-ada-banner.svg" alt="QEC-ADA v4.0.0 — The Adaptive Quantum Decoder, Generation IV · QSOL-IMC" width="1200">
</p>

# QEC-ADA

**Independent quantum error-correction research in Ada/SPARK and Python.**

[![Release v4.0.0](https://img.shields.io/badge/release-v4.0.0-087F8C)](https://github.com/QSOLKCB/QEC-ADA/releases/tag/v4.0.0)
[![License MPL-2.0](https://img.shields.io/badge/license-MPL--2.0-blue)](LICENSE)
[![Ada 2022](https://img.shields.io/badge/Ada-2022-213E63)](qec_ada.gpr)
[![Python stdlib](https://img.shields.io/badge/Python-stdlib-306998)](GETTING_STARTED.md)
[![Bun 1.4.5](https://img.shields.io/badge/Bun-1.4.5-F3D5AE)](docs/QADA_OPT001_TOOLCHAIN.md)

[![Correctness](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/validate.yml/badge.svg?branch=main)](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/validate.yml)
[![Spacetime](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/qada403.yml/badge.svg?branch=main)](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/qada403.yml)
[![Geometry](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/qada404.yml/badge.svg?branch=main)](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/qada404.yml)
[![Persistence](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/qada405.yml/badge.svg?branch=main)](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/qada405.yml)
[![Adaptive](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/qada406.yml/badge.svg?branch=main)](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/qada406.yml)
[![OPT-001](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/qada-opt001.yml/badge.svg?branch=main)](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/qada-opt001.yml)
[![OPT-002](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/qada-opt002.yml/badge.svg?branch=main)](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/qada-opt002.yml)
[![Scoped SPARK proof](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/proof.yml/badge.svg)](https://github.com/QSOLKCB/QEC-ADA/actions/workflows/proof.yml)

[**Getting started**](GETTING_STARTED.md) · [**v4.0.0 release notes**](https://github.com/QSOLKCB/QEC-ADA/releases/tag/v4.0.0) · [**Documentation**](docs/README.md) · [**Generation IV roadmap**](ROADMAP-V4.md) · [**Generation V roadmap (proposed)**](ROADMAP-V5.md) · [**Research catalogue**](research/mine/README.md)

The seven execution badges track main. The separate SPARK badge tracks the
latest applicable proof workflow (relevant PRs or manual dispatch), not
a proof of every main commit. Immutable release evidence is recorded below.

## The adaptive quantum decoder

QEC-ADA independently implements selected deterministic finite-field kernels
and bounded quantum decoding research from [QSOLKCB/QEC](https://github.com/QSOLKCB/QEC).
It is not a fork or complete source port. Generation IV combines native Ada
joint-message arithmetic with Python graph preparation, candidate search,
logical classification and replay. Bun is optional orchestration, required
for full matched Python/Bun qualification. Core execution is local-first:
no Node.js, npm, Docker, CDN, cloud service or GPU is required.

**Observe · Propagate · Correlate · Remember · Infer · Eliminate · Independently verify.**

[v4.0.0 — THE ADAPTIVE QUANTUM DECODER](https://github.com/QSOLKCB/QEC-ADA/releases/tag/v4.0.0)
was published 8 December 2026 (Adelaide), completing seven Generation IV
missions, two knowledge excavations and two optimization companions.

| Released qualification | Evidence |
| --- | ---: |
| Final physical histories | 60,361 (60,073 exhaustive + 288 sampled) |
| Exact adaptive observation-target matches | 260/260, including refusal controls |
| Native history-cost probe | 115/115 |
| Historical source blobs protected by OPT-002 | 263/263 |
| Final post-merge execution workflows | 7/7 |
| Original scientific result vs accelerated replay | Exact digest match |

## Quick start

Install Ada 2022-capable GNAT, GPRbuild and Python. Full qualification also
requires Linux, GNU time and Bun 1.4.5. GNATprove is a separate proof tool.

```bash
git clone https://github.com/QSOLKCB/QEC-ADA.git
cd QEC-ADA
git switch --detach v4.0.0
gprbuild -p -P qec_ada.gpr -cargs:Ada -O2 -gnata
./build/bin/qec_ada gf3 add 1 2
./build/bin/qec_ada selftest qutrit
```

For complete builds, API examples, regression suites, historical
experiments, qualification receipts, A/B benchmarks, offline GUI, donor
audits and proof commands, follow [GETTING_STARTED.md](GETTING_STARTED.md).

## Four generations

| Generation | Published release | Research scope |
| --- | --- | --- |
| I | [v1.0.0 — The Verified Quantum Kernel](https://github.com/QSOLKCB/QEC-ADA/releases/tag/v1.0.0) | [Exact algebra, bounded GF(3) qutrit/toric decoders, configurable codes, scoped proof and performance](ROADMAP.md) |
| II | [v2.0.0 — The Self-Correcting Machine](https://github.com/QSOLKCB/QEC-ADA/releases/tag/v2.0.0) | [Classical computational recovery, Dixon algebra, tomography, routing, codec and journal](ROADMAP-V2.md) |
| III | [v3.0.0 — The Persistence Engine](https://github.com/QSOLKCB/QEC-ADA/releases/tag/v3.0.0) | [Recurrence, compensator, Dirac bridge, archive, HMM, continuous refinement and guarded recovery](ROADMAP-V3.md) |
| IV | [v4.0.0 — The Adaptive Quantum Decoder](https://github.com/QSOLKCB/QEC-ADA/releases/tag/v4.0.0) | [Native BP, joint/spacetime decoding, geometry, persistence and invariant-driven routing](ROADMAP-V4.md) |

Classical computation faults in Generations II–III and quantum Pauli-error
models in Generation IV are distinct experimental domains.

### Generation IV missions

| Mission | Guide | Scope |
| --- | --- | --- |
| [QADA-400](https://github.com/QSOLKCB/QEC-ADA/pull/38) | [Decoder Interface](docs/QADA400_DECODER_INTERFACE.md) | Immutable syndrome-only contracts; exact small-code and radius-one oracles. |
| [QADA-401](https://github.com/QSOLKCB/QEC-ADA/pull/41) | [Belief Propagation Engine](docs/QADA401_BELIEF_PROPAGATION.md) | Native sparse GF(2)/GF(3) CSS min-sum, trace parity and bounded reuse. |
| [QADA-402](https://github.com/QSOLKCB/QEC-ADA/pull/42) | [Joint Decoder](docs/QADA402_JOINT_DECODER.md) | Joint Pauli costs, mixed commuting stabilizers, affine search and coset refusal. |
| [QADA-403](https://github.com/QSOLKCB/QEC-ADA/pull/44) | [Spacetime Decoder](docs/QADA403_SPACETIME_DECODER.md) | Data/readout histories and perfect initial/terminal syndrome boundaries. |
| [QADA-404](https://github.com/QSOLKCB/QEC-ADA/pull/45) | [Correlation Engine](docs/QADA404_CORRELATION_ENGINE.md) | Disjoint-pair synthetic geometry, same-pool ablations and family holdouts. |
| [QADA-405](https://github.com/QSOLKCB/QEC-ADA/pull/46) | [Persistent Decoder](docs/QADA405_PERSISTENT_DECODER.md) | Sealed historical archive and guarded experimental ranking. |
| [QADA-406](https://github.com/QSOLKCB/QEC-ADA/pull/47) | [Adaptive Quantum Decoder](docs/QADA406_ADAPTIVE_DECODER.md) | Exact zero-history route and separate conservative consensus. |

### Research and optimization companions

| Companion | Contribution |
| --- | --- |
| [MINE-001 · Knowledge Excavation](research/mine/README.md) ([#39](https://github.com/QSOLKCB/QEC-ADA/pull/39)) | Static source-pinned QEC catalogue, anchors, limits and independent qualification gates. |
| [MINE-002 · Five Excavations](research/mine/QADA401_EXCAVATION.md) ([#40](https://github.com/QSOLKCB/QEC-ADA/pull/40)) | Finite fields, BP, joint inference, OSD and dependency-complete reuse. |
| [OPT-001 · Toolchain Revolution](docs/QADA_OPT001_TOOLCHAIN.md) ([#43](https://github.com/QSOLKCB/QEC-ADA/pull/43)) | Mechanically derived bounded Ada batch workers; Python/Bun full output parity. |
| [OPT-002 · Qualification Acceleration](docs/QADA_OPT002_QUALIFICATION.md) ([#48](https://github.com/QSOLKCB/QEC-ADA/pull/48)) | Independent request-local materialization, immutable archive indexes and full original/optimized equivalence. |

## Decoder architecture


```text
Code + measured syndrome history + allowed geometry / prior
    |
    +-- validate model, dimensions, commutation and graph
    |
    +-- adaptive_exact
    |     all observations zero -> exact zero-history correction
    |     otherwise -> native joint BP -> bounded temporal candidate pool
    |                  -> geometry ranking -> logical-coset refusal
    |
    +-- adaptive_consensus (experimental; archive required)
          geometry + temporal OSD + guarded history
          -> retain equivalent admitted geometry correction or refuse

Separate qualification:
    physical histories -> independent evaluator -> logical outcomes
    native traces <-> scalar reference -> source-bound receipt and replay
```

The interface uses X-then-Z coordinates over GF(2)/GF(3). Additive
correction must cancel the measured syndrome. FOUND means syndrome-consistent
admission, not guaranteed logical success; the independent evaluator checks
the residual against the stabilizer row space. Refusal carries no
correction. Planted fault truth never enters the decoder.

The synthetic geometry cost is six per nonidentity data event, three
per scalar readout event, minus five for identical nonzero states on a
declared disjoint pair in the same round. Every nonzero history has positive
cost. All-zero observations admit the unique minimum zero history, permitting
an exact shortcut. Invisible logical errors can still produce zero
observations; zero syndrome does not establish zero physical error.

## What the evidence establishes

### Logical outcomes

Final 288 deterministic larger-model histories, reported separately from
the 60,073 uniform exhaustive tiny-code controls. These are descriptive
cohort counts, not physical hardware error-rate estimates.

| Policy | Success | Logical failure | Unresolved |
| --- | ---: | ---: | ---: |
| Terminal only | 127 | 28 | 133 |
| Spacetime OSD | 142 | 42 | 104 |
| Independent pool | 139 | 29 | 120 |
| Geometry | 148 | 31 | 109 |
| Scrambled geometry | 143 | 43 | 102 |
| Global frequency | 154 | 25 | 109 |
| Conditional history | 150 | 26 | 112 |
| Guarded history | 148 | 25 | 115 |
| Shuffled history | 131 | 21 | 136 |
| **Adaptive exact** | **148** | **31** | **109** |
| Adaptive consensus | 139 | 23 | 126 |

Geometry recovered nine more histories than independent scoring and had
twelve fewer logical failures than scrambled scoring. Conditional history
did not beat global frequency in successful recovery count. Consensus
refused eight baseline logical failures and nine baseline successes.
Experimental promotion remains deferred; QADA-104/304/307 negative findings
are preserved.

### Measured and derived performance

| Experiment | Baseline → optimized | Observation |
| --- | --- | --- |
| QADA-406 one-shot decoder, sum of model medians | 952.389 → 838.266 ms | 11.98% lower elapsed time; 1.136×, owner Ryzen 9 5950X |
| OPT-001 designated batch | 96 → 6 launches | 93.75% fewer launches, not an elapsed-time ratio |
| OPT-002 seven-policy reconstruction lane | 118,552 → 16,936 calls | 101,616 eliminated; 85.71% fewer in this lane |
| OPT-002 complete analysis | 28.395 → 23.798 s | 16.19% lower elapsed time |
| OPT-002 search/verification | 8.537 → 4.270 s | 49.98% lower elapsed time |

QADA-406 uses three alternating paired trials, eight targets per model
including one all-zero observation; the aggregate is a sum of eight
medians, not a separate trial. OPT-002 is one matched CI A/B pair
([execution](https://github.com/QSOLKCB/QEC-ADA/actions/runs/47935171223)).
Final owner main-bound receipt: 35.17 s creation, 31.91 s replay (67.08 s
combined); reported peak RSS 171,336 / 171,512 KiB. These are bounded
workload observations, not universal speedup or isolated kernel-memory
claims.

### Proof and release identity

The scoped SPARK history-cost proof passed on the QADA-406 prospective
merge tree. Its Ada scalar units and proof configuration remained unchanged
through v4.0.0. The native probe checks 97 pair, 13 single-site and five
readout cases. [Proof run](https://github.com/QSOLKCB/QEC-ADA/actions/runs/47928065618).
This does not prove the whole hybrid decoder, Python refinement, BP
convergence or correct quantum logical recovery.

All seven final execution workflows passed:
[correctness](https://github.com/QSOLKCB/QEC-ADA/actions/runs/47936732229),
[adaptive](https://github.com/QSOLKCB/QEC-ADA/actions/runs/47936732219) and
[OPT-002](https://github.com/QSOLKCB/QEC-ADA/actions/runs/47936732134).

| Immutable v4.0.0 evidence | Identity |
| --- | --- |
| [Commit](https://github.com/QSOLKCB/QEC-ADA/commit/ff1762f147826b9e37841fadb5018742cb462758) | `ff1762f147826b9e37841fadb5018742cb462758` |
| Tree | `5feebe9f99f67b1ed170e721f01ce84c3e7f9cca` |
| Owner final receipt SHA-256 | `1913f9eb7d8b2e2d0e30506781317b66cb9f352618f992f2fe76543df4fcc708` |
| Scientific result SHA-256 | `21a5796682ca4029936824ed3cfc6277efdb76e710731c547e91dba33a69b3d1` |
| Training archive SHA-256 | `84efb5f3f099ec2fae9388affe37b5d0351f900dadaa04c765d794e9e1e2b28c` |

Owner-reported receipts bind the release commit, runtime, binaries and
source identities, not arbitrary later main commits. New documentation
does not move the tag. Fresh receipts bind their own revision; verify
historical receipts at their original revision.

## Repository map

| Location | Role |
| --- | --- |
| [src/](src/) | Native Ada command-line programs |
| [codes/](codes/), [decode/](decode/README.md) | Preserved native kernels and historical decoder inventory |
| [dec/](dec/) | Generation IV contracts, native factors, history search, adaptive API and independent evaluator |
| [routing/](routing/), [spectral/](spectral/) | Classical routing and graph observatories |
| [invariants/](invariants/), [spark/](spark/), [formal/](formal/) | Contracts, scoped proof targets and theorem traceability |
| [scripts/](scripts/), [tests/](tests/) | Offline tools, experiments, receipts and regression suites |
| [fixtures/](fixtures/), [research/](research/) | Frozen protocols, reference identities and research findings |
| [docs/](docs/README.md), [cli/](cli/README.md) | Technical guides and historical reference documentation |
| [gui/](gui/) | Offline HTML/CSS/JavaScript document browser and GF(3) demonstration |
| [assets/](assets/) | Local documentation artwork |

Open `gui/index.html` locally or run
`uv run --no-project python scripts/qecada.py gui`. The GUI does not
execute Ada or prove programs. Historical guides retain their original
framing; see the [original README at the immutable tag](https://github.com/QSOLKCB/QEC-ADA/blob/v4.0.0/README.md)
for previous front-page context.

## Research discipline and related projects

QEC-ADA distinguishes source inspection, execution, independent equivalence,
formal proof and physical evidence. Negative experiments, logical failures,
ambiguity and explicit refusals remain first-class research outcomes.
No circuit-level fault tolerance, hardware threshold, universal decoding
advantage or full historical QEC parity is claimed.

- [QEC](https://github.com/QSOLKCB/QEC): primary research donor at
  `27bbc798c4e38138ca5b0fff70b15c3271a1917d`. The [reference mirror](docs/reference/qec/)
  preserves original bytes; [manifest](fixtures/qec_reference_manifest.json) records
  103 files and documented exclusions.
- [INVARIANT v1.0.0](https://github.com/QSOLKCB/INVARIANT/releases/tag/v1.0.0):
  semantic identity, finite falsification and exact work elimination.
  Its Lean theorems are not transferred to unrelated code.
- [OPT](https://github.com/QSOLKCB/OPT): invariant-driven optimization patterns
  and matched performance evidence.

[AGENTS.md](AGENTS.md) records source preservation, evidence and review policy.

## License and attribution

Copyright 2026 QSOL-IMC / Trent Slade and contributors.
[MPL-2.0](LICENSE); retain [NOTICE](NOTICE), donor attribution and
[third-party license boundaries](THIRD_PARTY_LICENSES/).

**QSOL-IMC — Correctness outranks speed.**
