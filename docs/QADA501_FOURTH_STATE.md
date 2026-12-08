<!-- SPDX-License-Identifier: MPL-2.0 -->
# QADA-501 — The Fourth State (v4.2.0 candidate)

New independent algebra in dec/qec_four_state.* and a dedicated project qada501.gpr. Existing v4 targets, QADA-500 FER and historical evidence remain unchanged.

The model IDs are gf4.v1, z4.v1 and pauli.v1; every operator is i^p X(a) Z(b), with composition left times right (right acts first). For packed Pauli, a is the X mask and b the Z mask (high bit first); these are not Hermitian Pauli Y labels. The phase is retained exactly. GF4 element order is 0,1,alpha,alpha+1. Trace-dual Z mask high bit Tr(b*alpha), low bit Tr(b). Cyclic Weyl is integer mod 4; X increments, Z is i^j. Two-bit GF4 symbols occupy consecutive lanes starting at LSB. Packed add is XOR; packed multiply implements binary polynomial reduction using bit planes; no measured acceleration claim.

```sh
gprbuild -p -P qada501.gpr -cargs:Ada -O2
./build/bin/qec_four_state_cli compose gf4.v1 0 1 0 gf4.v1 0 0 1
./build/bin/qec_four_state_cli word gf4.v1 12297829382473034410 12297829382473034410
uv run --no-project python -m unittest discover -s tests -p test_qada501.py -v
mkdir -p evidence/qada501
uv run --no-project python scripts/qada501_verify.py --native build/bin/qec_four_state_cli > evidence/qada501/algebra.json
~/QEC-QUQUART-LAB/.venv/bin/python scripts/qada501_verify.py --native build/bin/qec_four_state_cli --qutip > evidence/qada501/qutip.json
sha256sum evidence/qada501/*.json
```

The word example multiplies 32 alpha symbols by alpha, yielding all ones (alpha+1); sum is zero. Mixed-model compose is rejected. Native CLI prints canonical ordered rows for every phase-bearing operator action and composition, local arithmetic, trace, units, mapping and lane controls. Independent Python oracle uses polynomial long division and basis-state action composition rather than copying the native composition formula. Complex overlaps are exact Gaussian-integer numerators divided by 4; optional QuTiP constructs explicit 4x4 matrices and compares complex coefficients, including phase, not only absolute magnitudes. The native dump is compared in full and additional seeded 64-bit word pairs are checked separately. No QuTiP dependency in core or standard CI.

SPARK_Mode and pre/postconditions are scoped specifications; no discharged proof is claimed. With GNATprove installed, attempt `gnatprove -P qada501.gpr -u qec_four_state.adb --mode=prove`; retain actual diagnostics and scope, report NOT_RUN if unavailable. The CLI is not a proof target. No actual decoder, physical threshold or logical recovery claim; QADA-502 is separate.

## QADA-500 owner receipt (transcribed)

Owner reported tested head 386b9a786b8c90c4c4f260bad531fc42a3b7241c, tree 1ce4eb267ee6c8d481cdbdcbc7fcabec12b33314, 6/6 regressions, historical six-row census, 600,000 sampled frames plus million-frame run at p=.01 (998971 corrected, 798 refused, 231 logical failures; same seed, overlapping prefix). After fetching missing historical commits, strict audit returned 21 PASS revisions, 95 anchor occurrences, and owner created 21 local archival refs. Four owner manifest files verified locally. Original donor audit bytes not supplied in this turn; this is not a new raw receipt or independent donor execution. All old evidence preserved. Remaining original QuTiP source/lock and remote counts pending.
