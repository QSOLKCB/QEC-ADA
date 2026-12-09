# QADA-600 — THE MORIARTY EXCAVATION

Candidate v5.1.0. Attribution: Marc Brendecke (ORCID 0009-0009-4034-598X), Quantum Sphaera Companion, QAM interface and Market Deformation Geometry. Historical QEC: QSOL-IMC. No donor source copied. See [catalogue](../fixtures/qada600_sources.json) for exact selected commit/tree/blob anchors.

## Archaeological findings

- QEC v137.0.0: continuous system state, quantized symbols, governed action, temporal memory, replay identity. Conceptual branch ledger and compositional identity are historical inspiration, not a native decoder proof.
- QEC v74.3.0: 8³ floating-intensity Rubik view and sparse Sierpiński interpretation. The node docstring says 20 but four corners plus ten distinct listed points gives 14; five classification labels cannot be represented by one two-bit symbol.
- QEC v147.3.2 (PR #401): 3³, 5³, 8³ event embeddings and aggregated occupancy. Neutral-atom x is restricted to 1..3, bounding reachable cells by 75; collisions are possible. Do not silently promote historical projections to bijective storage.
- QADA-400 provides typed decoder admission and separates FOUND from logical success. QADA-504 is a bounded transport lab, not a general dispatcher. QADA-507 remains experimental. QADA-509 is the packed baseline to protect.
- Marc's QAM handoff offers read-only EXPORT/SCRUB with continue/guard/reject, SHA-512, declared relationships and residuals. Reported 47 tests not executed here. The handoff explicitly requires coordination before software reuse. No central framework.
- Companion's cryptographic diagnostics include recurrence, spectral and Markov controls. The divisor rule is post hoc and needs fresh data; correlated noise is a false-alarm control. Cyclic categorical coincidence and summed indicator spectral power are a Fourier pair (discrete Wiener–Khinchin); they are not automatically independent evidence. Global coincidence, column coincidence and cyclic lag counts must not be conflated.
- Wortsuche uses exact verification after modular search; Dixon formal definitions warrant a separate convention/refinement audit. No donor Lean build or proof transferred.
- Market Deformation Geometry v0.6 distinguishes structure from magnitude. Its README says H1–H6 remain untested; instrument measurement and sampling floors are not validation of those hypotheses. Transfer the experimental question, not the conclusion.
- Marc's QEC fork and upstream share the pinned commit/tree in the catalogue; do not count as independent corroboration.

## Architecture

External frameworks -> optional deterministic whole-request switch -> typed admission -> existing decoder -> native receipt and independent evaluator. Immutable observation snapshots can be projected independently into 8³ measurement, 5³ interaction and 3³ classification views. The five-stage observer may propose a future request; no direct native mutation. Stable replay binds explicit state, ordering, versions and evidence. The complete optional path can be removed without changing direct decoder semantics.

| View | Cells | GF(4) words | Payload bytes | Padding bits | Phase-free Pauli bytes |
|---|---:|---:|---:|---:|---:|
| Sierpiński | 27 | 1 | 8 | 10 | 16 |
| Neutral atom | 125 | 4 | 32 | 6 | 64 |
| Rubik | 512 | 16 | 128 | 0 | 256 |
| Total | 664 | 21 | 168 | 16 | 336 |

Payload utilization 1328/1344; not total allocation, benchmark or compression claim. A dense 3³ address space does not imply a 27-node Sierpiński fractal. Distinguish masks, valid zero, missing values, real-valued measurements and phase-bearing data. Arbitrary 512-symbol states cannot be reconstructed from 125 or 27 symbols without restrictions.

## Independent example (discovery calculation)

The pinned 420-symbol donor stream was read as data via GitHub. Independently evaluated arithmetic (no donor executable): global 0.313569724, unweighted column means at 7/14/21 = 0.733736885, 0.732512315, 0.738847118. Multiples of a candidate period may have stronger peaks. No ground-truth recovery or new statistical claim.

## Offline owner checks

```sh
uv run --no-project python -m unittest discover -s tests -p test_qada600.py -v
uv run --no-project python scripts/qada600_audit.py \
  --checkout qec-v137="$HOME/QEC" --checkout qec-v147="$HOME/QEC" \
  --checkout qec-v74="$HOME/QEC" --checkout ada-v5="$PWD" \
  --checkout companion="$HOME/QuantumSphere-Unfold" \
  --checkout qam="$HOME/qam-framework-interface" \
  --checkout deformation="$HOME/market-deformation-geometry"
```

No checkout changes required; the pinned Git objects must already exist. Exit 0 only for complete selected-anchor PASS; 1 mismatch/error; 2 missing evidence. The example is calculated only if its pinned blob passes. No network or donor code execution. Fork equivalence is API-observed, not included in the local selected-anchor gate. Full inventory, dependency closure, software licensing, donor tests, native regression and proof remain separate gates. No claims of overhead reduction or decoder improvement.
