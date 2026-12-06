# QADA-202 — The Dixon Engine (implementation candidate)

Native exact bounded signed integer coefficients in C ⊗ H ⊗ O, index
32a+8b+c. Factorwise multiplication is bilinear; parentheses are explicit.
Quaternion orientation i*j=k, octonion pair convention (p,q)(r,s) =
(pr-conj(s)q, sp+q conj(r)). Native oriented Fano lines are independently
checked against recursive Cayley-Dickson basis products, not generated at
runtime from the oracle. This is the integer lattice inside the real
64-dimensional tensor product, not arbitrary real computation or the
sixth Cayley-Dickson doubling. Each input/output coefficient is in
[-1000000,1000000]; wide exact intermediates use a conservative
4096*10^12 bound, range-check on final conversion, no saturation.
Intermediate operations such as scaled projection can also reject
out-of-domain intermediate values. No associativity assumption.

The bit mask is an independent unsigned 64-bit selector, not a compressed
coefficient vector. Partner swaps complex halves; conjugation and rotation
are signed maps. The full factorwise conjugation is distinct from complex
conjugation. Sigma is the signed octonion basis permutation from the
mathematical convention in Ladungen. Scaled sector projections act by
(1+lL)(1+rR), with u=i⊗1⊗e7, L/R left/right multiplication by u.
Their physical interpretations are not claimed. The scaled real trace
of each full 64-channel projector is checked; no rank theorem inferred
solely from trace.

## Evidence inventory

4096 basis products, 262144 pairs of explicitly parenthesized basis
triple products, all 64 addresses and single-bit masks, 320 signed
basis transformations, 256 scaled projector basis outputs, 512
octonion triality triples, signed permutation controls and 1024
deterministic mixed products. The finite annihilator family consists
of nonzero (1 +/- e_i) with e_i²=1, all ordered pair products compared;
left/right results recorded separately. No complete zero-divisor
classification or resource compatibility claim.

INV-TOMO-001: five-trit positional syndrome, five-trit index-mod-five
bucket baseline, ordinary scalar sum. Separate integer sum, weighted
sum, squared norm and trace/trace-square in an explicitly arbitrary
8×8 row-major view (not an intrinsic Dixon trace). The experiment
includes a trace-preserving symmetric perturbation and a nonsymmetric
nilpotent invisible to trace moments. No real positivity assumed in
GF(3). Full 128 single and 8064 paired perturbations, collision
histogram and single-error inverse premise, and 1200 newly seeded
four-frame prospective trials including ineffective mutations and
deliberate weight-three kernel witnesses. This experiment is
reference-aided detection only: no recovery authority, no claim of
reduced recomputation or end-to-end speedup. Counts through higher
weight faults and equal-width baseline comparisons are retained.
Further temporal, observability and full recovery studies remain
QADA-203–206. Original QADA-201 evidence unchanged.

Protocol committed at 8ec891aaa7ccfaec218c4bc6f019c61774922ea8 before
candidate execution. Actual receipts retain source/tree, file and binary
hashes, full prospective input/output tapes, all comparison digests,
collision counts and directed annihilator pairs. Replay reconstructs
them using native execution and independent oracle, not rehash alone.
Separate elapsed batch/oracle observations include startup/I/O and are
not balanced performance measurements or authenticated by replay. Runtime
Python/platform identity is in that linked observational record; CI retains
native toolchain versions and unit-test output with the receipt, and the
separate proof artifact contains the executing proof report and source
identity. The deterministic receipt certifies native/oracle conformance,
not the separately executed unit tests or SPARK proof. A false primary
criterion remains valid negative research evidence, not qualification of
the proposed diagnostic improvement. For paired outputs, stage both before
publication, link the receipt last and roll back owned links on ordinary
publication failure; this is not a crash-atomic multi-path transaction.

## LEAN-SPARK-001

Reference: Marc Brendecke, pinned QADA-200 snapshot, Dixon.lean
(channel and triality statements), Ladungen.lean (signed permutation),
Sektoren.lean (scaled projector statements), Lesarten.lean (signed
complex transforms). The sealed original theorem registry is untouched.
See [refinement scope](../formal/QADA202_REFINEMENT.md). The executing
SPARK scalar primitives have a strict separate proof target. Neither
the full multiply/projector loops nor general Lean refinement are
proved by that target. No donor code copied or executed.

## Reproduce

```sh
gprbuild -p -P qec_ada.gpr qec_dixon_cli.adb -cargs:Ada -O2
uv run --no-project python -m unittest discover -s tests -p test_qada202.py -v
out="$(mktemp -d)"
uv run --no-project python scripts/qada202_experiment.py create "$out/receipt.json" --observations "$out/observations.json"
uv run --no-project python scripts/qada202_experiment.py verify "$out/receipt.json"
gnatprove -P spark/qec_dixon.gpr -u qec_dixon_primitives.adb --mode=all --level=2 --report=all --checks-as-errors=on --warnings=error --output=oneline -f
```

Candidate only until executed CI and owner review. No quantum hardware
claim, physical particle model, general algebra proof or decoder promotion.
