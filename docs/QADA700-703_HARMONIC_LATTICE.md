<!-- SPDX-License-Identifier: MPL-2.0 -->
# Generation VII · The Harmonic Lattice

These four opt-in missions compare two ideal grid codes on identical displacement tapes.
Generation VI continues to decode its own packed ququart model. No ququart conversion,
outer code, waveform control, state preparation circuit or hardware result is implied.
The QADA-610 publication workflow checks out its original dossier commit
`339bfd5e49d320ec4d4fdab0accc5fcdab7ed695` because it enforces an exact publication
inventory. The QADA-703 workflow builds and tests the triggering revision.

## Reproduce locally

Use Python 3.11+, GNAT with Ada 2022 and GPRbuild. No Python packages are required.
From the repository root run

~~~sh
set -eu
gprbuild -p -P qada701.gpr -cargs:Ada -O2 -gnata -gnatwe
export QADA701_NATIVE="$PWD/build/bin/qec_e8_cli"
uv run --offline --no-project python -m unittest discover -s tests -p test_qada700_703.py -v
uv run --offline --no-project python -O -m unittest discover -s tests -p test_qada700_703.py -v
out=$(mktemp -d)
uv run --offline --no-project python -m scripts.qada703_lab --seed 703 --trials 20000 --native "$QADA701_NATIVE" > "$out/paired.json"
uv run --offline --no-project python -O -m scripts.qada703_lab --seed 703 --trials 20000 --native "$QADA701_NATIVE" --verify "$out/paired.json"
git rev-parse HEAD 'HEAD^{tree}'
sha256sum "$QADA701_NATIVE" "$out/paired.json"
echo "$out"
~~~

Without the environment variable the native-specific tests skip. Omitting
`--native` uses the Python reference and records a null executable digest.
A different binary or source revision can change the receipt even for identical
outcomes. Replay with the same inputs and build. Generation uses floating-point
math and Python's seeded Random, so compare tape digests before comparing
across runtimes. All geometry after quantization uses integer arithmetic.

## QADA-700 · The Exceptional Geometry

[dec/e8.py](../dec/e8.py) represents one lattice unit with S = 4096 ticks.
E8 is the union of D8 (integer vectors of even sum) and its all-half shift.
The basis combines the all-half vector with a D7 basis on the final seven axes.
Each row belongs to E8. Its determinant has absolute value one in lattice
units, matching the union's covolume (two cosets of an index-two sublattice).
The integral Gram matrix with even diagonal verifies evenness and, with that
volume, Euclidean self-duality.

An integer nonzero vector needs at least two unit entries or one entry of
magnitude two. A half-integral vector has eight coordinates of magnitude at
least one half. The minimum squared length is therefore two. The shortest
shell contains 112 signed pairs and 128 half-sign patterns. Tests enumerate
the entire ball independently and check all 57,600 ordered root reflections.

## QADA-701 · The Eighth Dimension

[Native interface](../dec/qec_e8.ads) and [implementation](../dec/qec_e8.adb).
Each input line has eight decimal integers separated by single spaces,
each within ±1,000,000,000 ticks. Lines are at most 127 characters.
Each output line contains squared distance in ticks² and eight point
coordinates, separated by whitespace. Discard the entire batch on nonzero exit.

~~~sh
printf '%s\n' '2048 2048 0 0 0 0 0 0' | build/bin/qec_e8_cli
~~~

The midpoint above returns squared distance 8388608 and the origin.
Within each coset round to the nearest coordinate with lower ties. For odd
parity change the coordinate with largest absolute rounding error. The extra
cost is S² − 2S|error|. Prefer the earliest decrease or the latest increase
on equal cost. Compare both candidates by (cost, lexicographic point).
This tie policy commutes with lattice translation. Each final coordinate
differs by at most S ticks, so the squared sum fits a signed 32-bit integer.
The independent Python oracle minimizes over prefix parity states. Tests
also enumerate even coordinate choices directly and probe both sides of
every shortest-vector bisector.

## QADA-702 · The Quantum Crystal

[dec/gkp.py](../dec/gkp.py) uses ordered pairs (q0,p0,…,q3,p3), with
ω(a,b) = Σ(aq bp − ap bq). Let x be displacement in units of √(2π)
with [q,p] = i, and y = √2 x. Both E8 and the square lattice L = ℤ⁸
are invariant under paired quarter turns. The symplectic dual of √2 L
is L/√2 in x. In y the stabilizer is 2L and the dual is L.

Integral symplectic elimination builds four ordered pairs Xᵢ,Zᵢ spanning
L with ω(Xᵢ,Zⱼ) = δᵢⱼ and vanishing like-pair products. The matrix of
these vectors as columns encodes square-grid displacements into E8.
The determinant and all pairings are checked exactly. The quotient L/2L
has 256 phase-free Pauli classes on a 16-dimensional codespace.
The low-to-high label bits are X0,Z0,…,X3,Z3. The signed tableau
for computational word k fixes 2Xᵢ with eigenvalue +1 and Zᵢ with
eigenvalue (−1) raised to bit i of k. The representation describes
ideal grid states algebraically. No finite-energy wavefunction is sampled.

~~~python
from dec import gkp
state = gkp.ket("e8", 5)
error = gkp.logical("e8", 1)
m = gkp.syndrome("e8", error)
correction, = gkp.recover("e8", [m])
print(m, gkp.classify("e8", gkp.add(error, correction)))
~~~

This prints a zero syndrome and logical class 1. Recovery sees only the
eight modular Darboux coordinates in half ticks (modulo 8192), equivalent
to stabilizer phases up to permutation and sign. It lifts a representative
r, rejects nonintegral tick lifts, and returns nearest(r) − r. A native
disagreement aborts the batch. Only the evaluator accesses the actual
displacement and scores its corrected class. An unresolved syndrome yields
None and aborts lab publication. A logical success requires membership in
2L, checked independently in physical coordinates.

## QADA-703 · The Resonant Field

[Laboratory](../scripts/qada703_lab.py) · [Pinned regression fixture](../fixtures/qada700-703.json) · [Tests](../tests/test_qada700_703.py)

Each family uses the same eight Gaussian innovations per frame. The standard
deviation in x is 0.125. The two tone arms add a sinusoid of period 32 frames,
seeded initial phase and peak norm 0.6, either on q0 or equally along all
eight axes. Spatial noise mixes an independent common Gaussian with each
innovation for pairwise correlation 0.75. Temporal noise is stationary AR(1)
with coefficient 0.9 and innovations scaled by √(1−0.9²). Both correlated
families preserve marginal variance. The sampler rounds y to the nearest
tick with ties to even. A trial is one four-qubit block with ideal syndrome
readout and fresh recovery. Only the noise process carries memory.

Observed block failures for seed 703, 20,000 frames per row, using native
E8 with Python parity and a square nearest-grid comparator

| Family | Square | E8 | Both failed |
|---|---:|---:|---:|
| Independent Gaussian | 734 | 112 | 72 |
| Axis tone | 11,921 | 7,230 | 7,175 |
| Diagonal tone | 7,001 | 7,750 | 5,522 |
| Spatial correlation | 420 | 2,210 | 417 |
| Temporal correlation | 769 | 126 | 82 |

The diagonal direction aligns with an E8 shortest vector. Concentrating
noise along it exposed a weakness even though the guaranteed Euclidean
radius is larger. These are descriptive outcomes for this orientation and
decoder. Correlated frames cannot be counted as independent replicates.
The two codes have equal mode and qubit counts. Energy, squeezing, loss,
measurement overhead and actuator costs are unmodelled. The earlier
exploratory counterwave experiment used a different sampler and is outside
this protocol.

Each receipt retains the parameters, ordered Pauli bytes, paired failure
counts, source hashes, binary identity, tape hashes and ordered trace hashes.
The trace hashes cover each quantized displacement, measurement, correction
and label. Verification regenerates everything and compares bytes. The
64-frame fixture is a regression pin, separate from the independent
mathematical tests. No proof discharge or physical threshold is claimed.

## Background

B. Royer, S. Singh and S. M. Girvin, [Encoding Qubits in Multimode Grid States](https://arxiv.org/abs/2201.12337),
PRX Quantum 3, 010335 (2022). The implementation and tests here use an
explicit integer coordinate convention and independently derived basis.
