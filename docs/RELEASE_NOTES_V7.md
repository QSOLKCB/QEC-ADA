<!-- SPDX-License-Identifier: MPL-2.0 -->
# QEC-ADA v7.0.0 candidate · The Harmonic Lattice

Generation VII connects an ideal four-mode lattice code, a causal controller
and an existing ququart decoder. It gives researchers an offline way to ask
when reducing a displacement actually preserves logical information.

## What changed

* QADA-700–703 introduced integer E8 geometry, native nearest-point
  search, a four-qubit GKP tableau and paired square/E8 simulations.
* QADA-704–706 added signed harmonic observation, delayed bounded
  cancellation and an experimental E8 steering policy.
* QADA-707 connects five inner blocks to two packed ququart words. A joint
  Pauli frame is available only when both words have an admitted solution.
* QADA-708 checks every paired syndrome and every error of a single packed
  word, with independent logical classification and explicit counterexamples.
* QADA-709 adds a fresh-build qualification command and a reproducible ZIP
  containing the report, ordered results, manifest and complete source.

## What the experiment found

Across nine separate-stream conditions with 256 frames each, E8 recovered
1,426 joint blocks with control off, 1,896 with direct cancellation and
1,893 with steering. Those totals describe a fixed mixture of repeated
controls. They do not estimate a device error rate. Matched tones benefited
from cancellation. A late reference caused harm. Steering offered no
aggregate gain over direct cancellation on these E8 streams.

The outer code corrects every one-site Pauli class. A disturbance repeated
on all five sites can produce a logical flip with no measured syndrome.
The candidate preserves that failure and makes it reproducible.

## Compatibility and status

All previous code paths, protocols, fixtures and workflows remain intact.
The added paths use Ada 2022 and Python 3.11+ standard library. No service,
package installation at runtime or network connection is needed. Source
qualification additionally needs Git history, GNAT and GPRbuild.

This candidate models classical displacements, ideal measurement and
phase-free logical frames. It makes no finite-energy, hardware, acoustic
shielding, proof or production claim. Owner qualification, tag and release
remain separate. See the Generation VII runbook in the source archive at
`docs/QADA709_HARMONIC_LATTICE.md`.
