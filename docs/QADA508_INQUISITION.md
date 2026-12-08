# QADA-508 — THE INQUISITION (v4.9.0 candidate)

Hostile verification of the Generation V evidence boundary. See [protocol](../research/QADA508_PROTOCOL.md). No previous implementation changes, no donor execution or remote quantum jobs.

```sh
uv run --no-project python -m unittest discover -s tests -p test_qada508.py -v
uv run --no-project python scripts/qada508_build.py
mkdir -p evidence/qada508
uv run --no-project python scripts/qada508_verify.py --build O0=build/qada508/O0 --build O2=build/qada508/O2 --donor "$HOME/HERESY-SOFA" > evidence/qada508/inquisition.json
uv run --no-project python scripts/qada508_verify.py --build O0=build/qada508/O0 --build O2=build/qada508/O2 --donor "$HOME/HERESY-SOFA" --verify evidence/qada508/inquisition.json
cp build/qada508/build.json evidence/qada508/
for level in O0 O2; do
    mkdir -p "evidence/qada508/$level"
    cp "build/qada508/$level/"*.log "evidence/qada508/$level/"
done
git rev-parse HEAD > evidence/qada508/commit.txt
git rev-parse 'HEAD^{tree}' > evidence/qada508/tree.txt
(cd evidence/qada508 && sha256sum inquisition.json build.json commit.txt tree.txt O0/*.log O2/*.log > SHA256SUMS && sha256sum -c SHA256SUMS)
```

The compiler script forces builds of QADA-501–507 at two optimization levels and retains separate executable hashes and logs; build outputs are local, not committed. The verifier independently checks selected complete native transcripts and bounded cross-layer witnesses. A surviving mutation fails qualification. The QIR reader is intentionally a strict subset reader for the archived witness, not LLVM compilation or general QASM validation. Provider job state is transcribed, not freshly fetched; do not infer successful compilation or physical correctness. The archived QIR has no proven job binding. GNATprove/Lean remain NOT_RUN; no whole-code-family/circuit-noise gap closure from QADA-507.

## QADA-507 owner qualification (transcribed)

PR #58 merged at 2addbe33546e5f8a7223b338c85e828721b984e5. Owner-tested 5df5c54ef7b224a8d4d7e8595a7eb00490328743, tree 9b2c68b1512399ff36425606efd046c055c7b5af. 9,728 mass rows, 512 MAP rows, 24 admission controls, nine malformed requests, 512 pools, complete replay, four owner-verified evidence checksums. Adaptive digest 8cde37232fa51c07accc43797172a6f46af398e3f4753471fe8a2d7787d935bd. Held-out NEXUS scalar 379 corrected/456 refused/189 logical failures; learned history 402/310/312; BP/OSD 390/250/384; guarded 379/456/189. Temporal scalar 13/7/4, temporal 17/0/7, guard 12/10/2. QuTiP 5.3.1 NumPy 2.5.5, 85 cyclic/coherent plus ten leakage cases, minimum fidelity scalar and symmetric MAP 1.0, biased MAP 0.0. Negative results retained, not promoted. Raw owner receipts not supplied; transcript only. Owner transcript did not include a regression-suite rerun, so no owner test count asserted.

Seven independently compiled one-change source mutants are executed in temporary directories. The baseline files are never changed. A mutant must compile and then be rejected by a specified runtime witness; merely failing compilation does not count. The verifier also checks the local build manifest against actual executable and log hashes.
