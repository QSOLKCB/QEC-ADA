# QADA-608 — THE SECOND INQUISITION (v5.9.0 candidate)

Cross-layer qualification only. Every predecessor implementation and receipt remains unchanged. The laboratory attacks admission, source binding, advisory authority, observation loss and delivery assumptions.

| Lane | Scope |
|---|---|
| Native parity | 256 direct + 3 routes × 256 × observer off/on |
| Admission | Malformed requests, wire/history/plan/receipt limits; zero-call controls |
| Authority | Rehashed altered supervisor receipts and forged source |
| Negative witnesses | AUTO capacity regression, late receipt replay cost, logical/geometric/spectral aliases |
| Finite obligations | 256 digit reconstructions, 768 route erasures |
| Formal | Optional abstract Lean theorems; refinement not established |

AUTO is not always better: at tick zero, first request explicitly B with TTL2, second A with TTL1. Both explicit requests can finish. AUTO assigns the first to A, and the second expires. This is a transport negative, not a mathematical failure for the common delivered request. The supervisor still requires independent operator review.

A malformed later historical receipt is rejected, but replay has already invoked historical native requests. Record this resource limitation; do not count it as zero-call admission. The fixed QADA-607 wire preflight is tested separately. No durable HOLD outside the supplied window.

## Owner qualification

```sh
gprbuild -p -P qada502.gpr -cargs:Ada -O2 -gnata
export QADA608_NATIVE="$PWD/build/bin/qec_ququart_oracle_cli"
OUT=$(mktemp -d)
uv run --no-project python -m unittest discover -s tests -p test_qada608.py -v
uv run --no-project python -O -m unittest discover -s tests -p test_qada608.py -v
uv run --no-project python -m scripts.qada608_inquisition --native "$QADA608_NATIVE" --output "$OUT/inquisition.json"
uv run --no-project python -O -m scripts.qada608_inquisition --native "$QADA608_NATIVE" --verify "$OUT/inquisition.json" && echo "PASS: Exact adversarial replay"
uv run --no-project python -m scripts.qada608_proof --output "$OUT/proof.json"
git rev-parse HEAD
git rev-parse 'HEAD^{tree}'
sha256sum "$QADA608_NATIVE" "$OUT/"*.json
```

The proof runner prints NOT_RUN if Lean is not on PATH; it does not install or download a toolchain. If an installed Lean command fails, report FAIL. Abstract proof does not establish implementation refinement. Native gate is mandatory in the experiment, not skipped via environment variable. See [contract](../research/QADA608_PROTOCOL.md).

Preserved owner evidence: [QADA-607 transcript](../fixtures/qada607_owner_qualification.json), [QADA-606 transcript](../fixtures/qada606_owner_qualification.json), [QADA-605 negative/insufficient counts](../fixtures/qada605_owner_outcomes.json). No new performance or production claim.
