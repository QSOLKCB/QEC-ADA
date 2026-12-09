# QADA-602 — THE SWITCHBOARD (v5.3.0 candidate)

Two bounded logical paths route complete canonical requests to the same protected decoder. The switch does not interpret syndromes or select corrections. It validates exact delivery against a sealed local plan before invoking the unchanged Glass Box. The original QADA-601 receipt is nested byte-for-byte under its own canonical serialization; route metadata lives in a separate envelope.

```text
                   A (1 logical tick)
request / plan  ->                     -> continuity -> QADA-601 -> receipt
                   B (2 logical ticks)
direct native execution ---------------------------------------> unchanged
```

Reservations use earliest finish, A before B on ties. Explicit route choices are A/B, or AUTO. There is no actual parallel decoding, no framework service, no network, no persistent queue, no donor execution. A closed batch is at most 64 requests. Logical deadlines are simulated ticks, not measured latency. Native failures are separate from transport failure and mathematical refusal. No automatic correction or production promotion.

## Owner qualification

```sh
gprbuild -p -P qada502.gpr -cargs:Ada -O2 -gnata
export QADA602_NATIVE="$PWD/build/bin/qec_ququart_oracle_cli"
OUT=$(mktemp -d)
QADA602_EVIDENCE="$OUT/normal.json" uv run --no-project python -m unittest discover -s tests -p test_qada602.py -v
QADA602_EVIDENCE="$OUT/optimized.json" uv run --no-project python -O -m unittest discover -s tests -p test_qada602.py -v
cmp "$OUT/normal.json" "$OUT/optimized.json"
git rev-parse HEAD
git rev-parse 'HEAD^{tree}'
sha256sum "$QADA602_NATIVE" "$OUT/"*.json
```

## Local example

```sh
SHA=$(sha256sum "$QADA602_NATIVE" | cut -d' ' -f1)
uv run --no-project python -c 'from dec import glass_box as g; from routing import switchboard as s; import sys; sys.stdout.buffer.write(g.canonical({"schema":s.PLAN_SCHEMA,"epoch":602,"requests":[{"id":1,"tick":0,"ttl":2,"route":"A","request":g.request(0).record()},{"id":2,"tick":0,"ttl":2,"route":"B","request":g.request(0).record()}]}))' > "$OUT/plan.json"
uv run --no-project python -m routing.switchboard --emit-wire < "$OUT/plan.json" > "$OUT/wire.json"
uv run --no-project python -m routing.switchboard --native "$QADA602_NATIVE" --native-sha256 "$SHA" --wire "$OUT/wire.json" < "$OUT/plan.json" > "$OUT/receipt.json"
uv run --no-project python -m routing.switchboard --native "$QADA602_NATIVE" --native-sha256 "$SHA" --wire "$OUT/wire.json" --verify "$OUT/receipt.json" < "$OUT/plan.json"
```

Both rows must retain identical nested receipts for syndrome zero. The route and request ID differ only in the outer evidence. Omit --wire for clean local simulation. For a controlled fault experiment use the Python simulate(plan_bytes, {id: "duplicate"}) interface; actual intake compares received bytes, never the injection labels.

See [frozen protocol](../research/QADA602_PROTOCOL.md) for bounds, precedence, trust assumptions and qualification. Without QADA602_NATIVE the native test skips explicitly. Direct QADA-601 and native CLI remain available with no switch installed. The switch is intentionally a minimal Python dispatcher; a native bulk worker and measured overhead comparison are deferred until a justified workload. No claim of native speedup.
