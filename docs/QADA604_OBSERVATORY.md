# QADA-604 — THE OBSERVATORY (v5.5.0 candidate)

Optional five-stage observation over completed QADA-602 receipts. The decoder and switchboard remain independently usable and unchanged. The initial observation is a bounded, exact logical-time categorical sequence, not continuous physics.

| Stage | Implementation |
|---|---|
| System observation | Delivered syndrome, transport/execution/decoder statuses and source identity |
| Symbolic quantization | Four base-4 digits per delivered slot; separate occupancy; lazy 8³/5³/3³ views |
| Governed control | NO_ACTION, advisory flags only |
| Temporal memory | Up to eight explicit increasing-epoch batches, cumulative counts |
| Stable replay identity | Source-bound step hashes and complete fresh replay |

The 8³ grid is a temporal/representation address space, not physical error sites. Each planned slot gets eight cells, four for the delivered syndrome (least significant digit first) and four absent. Undelivered rows are entirely absent. A native failure after exact delivery still has an observed syndrome. Zero is valid, missing is not zero. The full original sequence lives in the source and observation rows; independent smaller views are lossy sample maps, not validated diagnostic classifiers.

## Owner qualification

```sh
gprbuild -p -f -P qada603.gpr -cargs:Ada -O2 -gnata -gnatwe
export QADA603_NATIVE="$PWD/build/bin/qec_lattice_603_cli"
uv run --no-project python -m unittest discover -s tests -p test_qada603.py -v
gprbuild -p -P qada502.gpr -cargs:Ada -O2 -gnata
export QADA604_NATIVE="$PWD/build/bin/qec_ququart_oracle_cli"
OUT=$(mktemp -d)
QADA604_EVIDENCE="$OUT/normal.json" uv run --no-project python -m unittest discover -s tests -p test_qada604.py -v
QADA604_EVIDENCE="$OUT/optimized.json" uv run --no-project python -O -m unittest discover -s tests -p test_qada604.py -v
cmp "$OUT/normal.json" "$OUT/optimized.json" && echo "PASS: Exact observatory replay"
git rev-parse HEAD
git rev-parse 'HEAD^{tree}'
sha256sum "$QADA604_NATIVE" "$QADA603_NATIVE" "$OUT/"*.json
```

Without the native environment variable the native test skips explicitly. The strict lattice rebuild corrects QADA-603's array aggregate, redundant context clause and output bounds warnings without suppressing diagnostics.

## API

```python
from dec import observatory as o
# plan, wire and native are the existing QADA-602 inputs.
source, record = o.run(plan, wire, native, (3, 5, 8))
source_off, none = o.run(plan, wire, native)  # no observation
# Historical verification deliberately re-executes the unchanged switch.
history = o.observe((source,), native, (8,))
o.verify((source,), native, (8,), o.glass.canonical(history))
```

For an existing plan/wire/switch receipt use:
```sh
SHA=$(sha256sum "$QADA604_NATIVE" | cut -d' ' -f1)
uv run --no-project python -m dec.observatory --native "$QADA604_NATIVE" --native-sha256 "$SHA" --source plan.json wire.json receipt.json --views 3 5 8 > observation.json
uv run --no-project python -m dec.observatory --native "$QADA604_NATIVE" --native-sha256 "$SHA" --source plan.json wire.json receipt.json --views 3 5 8 --verify observation.json
```

Repeat --source for up to eight strictly increasing epochs. Omit --views to observe without geometry. Direct native execution remains unchanged; live observation does not re-run the decoder. Retain original source bytes separately. Explicit external replay does run the decoder, and can fail on transient differences. No physical locality, performance or recovery authority claim. [Contract](../research/QADA604_PROTOCOL.md).
