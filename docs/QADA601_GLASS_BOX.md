# QADA-601 — THE GLASS BOX (v5.2.0 candidate)

The protected engine remains the existing native QADA-502 oracle. Optional Python-standard-library boundary: typed immutable request → unchanged native CLI → independent exact decision and syndrome check → canonical evidence. Separate offline logical evaluator receives truth only after decoding. No QAM, switch, geometry, supervisor or network. QADA-509 packed arithmetic is not modified or wrapped inside loops.

## Qualification

```sh
gprbuild -p -P qada502.gpr -cargs:Ada -O2 -gnata
export QADA601_NATIVE="$PWD/build/bin/qec_ququart_oracle_cli"
uv run --no-project python -m unittest discover -s tests -p test_qada601.py -v
uv run --no-project python -O -m unittest discover -s tests -p test_qada601.py -v
```

Without QADA601_NATIVE the native test is explicitly skipped, not passed. No proof or performance claim.

## Direct and boundary requests

```sh
"$QADA601_NATIVE" decode packed-ququart.v1 0
SHA=$(sha256sum "$QADA601_NATIVE" | cut -d' ' -f1)
OUT=$(mktemp -d)
uv run --no-project python -m dec.glass_box --native "$QADA601_NATIVE" --native-sha256 "$SHA" --request 0 > "$OUT/request.json"
uv run --no-project python -m dec.glass_box --native "$QADA601_NATIVE" --native-sha256 "$SHA" < "$OUT/request.json" > "$OUT/receipt.json"
uv run --no-project python -m dec.glass_box --native "$QADA601_NATIVE" --native-sha256 "$SHA" --verify "$OUT/receipt.json" < "$OUT/request.json"
```

For request zero native stdout is 0 0 followed by LF. The boundary retains correction zero as a valid symbol; a refusal has null correction. A zero-syndrome logical error can still exist; logical outcome is never inferred from native FOUND. The receipt is a separate versioned envelope and does not replace any historical receipt. A different binary digest changes receipt identity, even for an identical mathematical result.

The request generator does not invoke the native binary. The configured path and expected digest are operator inputs, not framework-controlled request fields. Scope and caveats: [protocol](../research/QADA601_PROTOCOL.md). The current boundary launches one trusted native process per request; no measured overhead claim, and direct native use avoids it. Batch routing is QADA-602.
