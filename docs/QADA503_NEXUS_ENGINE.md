<!-- SPDX-License-Identifier: MPL-2.0 -->
# QADA-503 — THE NEXUS ENGINE (v4.4.0 candidate)

Implements the pinned NEXUS reversible lattice in native Ada with the QADA-501 Z4 type. Based on NEXUS docs/LATTICE.md, docs/ATLAS.md and src/ve/graph.rs at 24c7b5bb8b158d84e08b10ccc8fdd16b6889b7e4 (MPL-2.0); exact blob anchors in the audit script. Native generated graph tables independently checked against Python coordinate derivation. The reversible Z3 x Z4 atlas walk is a separate classical label operation. The pinned Rust tree has no Lean source files; neither Rust execution nor Lean/SPARK proof is asserted. No GPU dependency, no native physical ququart claim.

```sh
gprbuild -p -P qada503.gpr -cargs:Ada -O2
gprbuild -p -P qada502.gpr -cargs:Ada -O2
./build/bin/qec_nexus_503_cli graph
./build/bin/qec_nexus_503_cli trace 2 4 7 0 1
uv run --no-project python -m unittest discover -s tests -p test_qada503.py -v
mkdir -p evidence/qada503
uv run --no-project python scripts/qada503_verify.py --native build/bin/qec_nexus_503_cli --decoder build/bin/qec_ququart_oracle_cli --donor "$HOME/NEXUS" > evidence/qada503/nexus.json
git rev-parse HEAD > evidence/qada503/commit.txt
git rev-parse 'HEAD^{tree}' > evidence/qada503/tree.txt
(cd evidence/qada503 && sha256sum nexus.json commit.txt tree.txt > SHA256SUMS && sha256sum -c SHA256SUMS)
```

Donor optional; if supplied only local pinned Git object reads occur. Trace arguments: cells, rounds, seed, flattened slot, delta (zero means unperturbed). Output initial, all forward, all reverse states; exact restoration of perturbed initial state expected. Run limits 64 cells / 1024 rounds. Report includes full structured and shuffled error/decision records. The matched control preserves local symbol distributions within each round, not the joint distribution; results are descriptive synthetic observations, not iid FER, decoder performance, or quantum noise. QADA-502 decoder does not receive geometry or planted truth; evaluator uses residual membership. Do not interpret refusal as successful correction.

## Predecessor owner receipt

Owner reported PR #53 merged, native tested head 656696ed8cd7db09f881d80d843b27faad77b72f and tree e6e62d16a1fb8f0d10cf914b4d69d13a8c5c0be6. Exact 1,048,576 pattern census SHA-256 55a1b2792b225294e363c31f5447b8cea45eacc1492ce9a3a080c1fa0aefba0b; 76 admitted and 180 refused syndromes, 3/3 regression tests, six invalid controls. QuTiP 5.3.1 / NumPy 2.5.5: 161 correctable channels, 5776 KL pairs, KL and syndrome basis residual 0.0, minimum entanglement fidelity 1.0, max trace residual 5.773159728050814e-15. Negative logical pattern 3072 accepted with fidelity 0; refusal pattern 2049 erased with fidelity 0. All four evidence files owner checksum-verified. Nonblocking SciPy integer diagonal dtype FutureWarning retained; predecessor sources unchanged. This is an owner transcript, not independent raw artifact verification. No formal proof or donor execution.
