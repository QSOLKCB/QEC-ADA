<!-- SPDX-License-Identifier: MPL-2.0 -->
# QADA-502 — THE QUQUART ORACLE (v4.3.0 candidate)

Independent fixed packed [[5,1,3]]_4 code. Source: QEC v170.1.0 commit 32fdf9c88f4ac1b873c8acc4d3d54c50f87d6e0a, codes.py blob c0f8ca7f371f77878e40114699e3e1670af65656, oracle.py blob 7886ab31d0c702e435f6964ade38e8392a32a912; QADA-500 audited discovery inventory. Standard five-qubit checks XZZXI, IXZZX, XIXZZ, ZXIXZ on each of two lanes. No donor code copied or executed; historical per-pattern comparison here is to an independently derived fixed code oracle and frozen QADA-500 classifications, not a direct executing donor comparison. Donor import closure/approval remains deferred.

Native decoder receives only eight syndrome bits (lane0 low nibble; lane1 high nibble). 76 admitted syndromes including zero; 180 explicit refusals. Pattern layout: lane0 bits 0..9 (X then Z, site zero LSB), lane1 bits 10..19. Lane0 is high basis bit, lane1 low. Native local construction uses QADA-501 Pauli_Op; phase discarded only for syndrome equivalence. Decode FOUND is not logical success. Separate evaluator checks residual membership. Census output: implicit pattern index 0..2^20-1, five bytes per pattern: syndrome, three little-endian correction bytes (FFFFFF only for refusal), classification 0 corrected / 1 refused / 2 logical failure. Independent Python compares every row, frozen QADA-500 outcome and exact FER fractions. No native speed claim.

```sh
gprbuild -p -P qada502.gpr -cargs:Ada -O2
./build/bin/qec_ququart_oracle_cli decode packed-ququart.v1 0
uv run --no-project python -m unittest discover -s tests -p test_qada502.py -v
mkdir -p evidence/qada502
uv run --no-project python scripts/qada502_verify.py --native build/bin/qec_ququart_oracle_cli > evidence/qada502/exact.json
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 ~/QEC-QUQUART-LAB/.venv/bin/python scripts/qada502_quantum.py --native build/bin/qec_ququart_oracle_cli --backend qutip > evidence/qada502/qutip.json
git rev-parse HEAD > evidence/qada502/commit.txt
git rev-parse 'HEAD^{tree}' > evidence/qada502/tree.txt
(cd evidence/qada502 && sha256sum exact.json qutip.json commit.txt tree.txt > SHA256SUMS && sha256sum -c SHA256SUMS)
```

Quantum lane: explicit 1024x4 isometry from stabilizer projection of zero, logical X/Z checks; full orthonormal syndrome basis, 76 error-space isometries and Knill–Laflamme Gram comparison, 75 packed Pauli and 75 cyclic Weyl single-site channels, five coherent cyclic Hamiltonian rotations and five dimension-four damping channels plus identity. For each channel calculate conditional logical Kraus matrices from actual syndrome projectors using the native table (no planted truth in decoder). Refused branches are mapped to an orthogonal erasure flag; trace preservation includes their mass. Entanglement fidelity is squared overlap with maximally entangled logical reference, evaluated via Kraus traces, not postselected fidelity. Accepted output is encoded back into code space by construction. Weight-two refusal and accepted logical-failure negative controls must have zero entanglement fidelity within 1e-10 tolerance. Sparse operators, no dense superoperator. CI uses SciPy; optional QuTiP constructs tensor operators through Qobj, retaining independent numerical matrix operations. No physical noise, hardware or threshold claim. SPARK proof NOT_RUN.

QADA-501 owner transcript: tested abd25557d7c67d181ef9b2118abea0046b592861, tree fb027c7f97ce621c5fc26357565600d5c2f2f279; 13,673 native rows, 131 word pairs, ten refusals, 768 QuTiP overlaps with zero max trace residual, four evidence hashes owner-verified; native dump SHA-256 0985c72403ff53771a7eae5affcfbdf223c5c36905465859f854f811471b884c. Raw owner files not supplied here. Formal proof remains NOT_RUN.
