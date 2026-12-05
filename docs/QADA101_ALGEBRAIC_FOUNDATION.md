# QADA-101 — The Algebraic Foundation

Additive native Ada mathematical executable. The production local gate
kernel is the **same source unit** analyzed by the new SPARK target.
Existing qutrit decoders, Phase 1I and historical mirror are unchanged.

## Scope and convention

- GF(3) rank by exact row elimination (nonzero scalar self-inverse);
  membership by rank of the augmented row matrix. Width at most 96,
  input rows at most 96, including empty spans.
- Circuit bounds: rectangular periods 1–4, species 1–6, at most 64
  gates, signed shifts −4…4, distinct species. All gates admitted
  before changing any vector; each layer pairs disjoint sites. Private gate
  values are constructed via Make_SUM or Make_SWAP; unused default slots
  are explicitly uninitialized and rejected before mutation in either direction.
- Cell-major lexicographic order, species within cell; X coordinates
  then Z, global phase omitted. SUM control at target+displacement,
  X target += w·X control, Z control -= w·Z target. SWAP both
  coordinates. Inverse reverses order and uses inverse weight for SUM.
- Native CLI outputs full action **columns** as lines of trits;
  first n X basis columns, then n Z basis columns. Row-space and
  rank arguments are compact trit rows, width explicit. Invalid input emits
  a specific diagnostic on stderr, with nonzero exit and empty stdout.

## Reproduce

```sh
gprbuild -p -P qec_ada.gpr
./build/bin/qec_algebra rank 3 120 210
./build/bin/qec_algebra contains 3 210 120
./build/bin/qec_algebra circuit 3 2 2 forward sum 0 1 1 -1 2
uv run --no-project python -m unittest discover -s tests -p test_qada101.py -v
gnatprove -P spark/qec_gate.gpr -u qec_gate_step.adb --mode=all --level=2 --report=all --checks-as-errors=on --warnings=error --output=oneline -f
```

Tests compare native full forward/inverse matrices to independently
expanded Laurent fixture actions on periods 1×1, 3×2 and 2×3,
check both inverse products and X^T Z = I, reject wrong weight,
displacement, order and missing SWAP, enumerate exact two-row GF(3)
spans and check toric rank/commutation. All six fixtures include the
17-gate general-algorithm case (four input ancillas). These are
finite basis-action comparisons, not a general decoupling proof.
QADA-102 will implement the native toric construction and sparse decoder.

## Source and proof boundaries

Fixture copied byte-for-byte from QEC v177.2 commit
`27bbc798c4e38138ca5b0fff70b15c3271a1917d`, Git blob
`9a2ed76f9810d000495da496ac2fa64374e5399e`,
`tests/fixtures/research/qutrit-css-decoupling-v1.json`.
The maintained [source manifest](../fixtures/qada101_sources.json) records
both imported files, source paths, source and upstream revisions, Git blob
identities, authorship and license status. CI validates the manifest against
pinned admission policy and compares both files to independent Git objects
and checked-out bytes using `scripts/verify_qada101_sources.py --donor .donor-qec`.
The credentialless donor checkout is pinned to that exact commit. The donor is He, Wang, Song and Gu, *Toric codes all the way down*,
arXiv:2610.40592v1; css-decoupling revision
`a48048c1097f4d1b37a55eca9a1796a823f0c124`, MIT (Mingxin He).
Preserve the MIT notice and QEC MPL-2.0 attribution; no donor code executes.

The new proof target covers local SUM/SWAP postconditions, inverse-weight
arithmetic, flow and run-time safety of **qec_gate_step** only. Matrix
elimination, finite-lattice indexing, inverse composition, symplectic
preservation and row-space membership are executed conformance tests,
not yet formally proved. No proof is claimed until GNATprove actually
discharges all obligations. The old 28-check isolated arithmetic
proof remains independent. No performance, general theorem, decoder
promotion, physical hardware, or threshold claim.

Status: implementation candidate; exact-head native and formal CI required.
