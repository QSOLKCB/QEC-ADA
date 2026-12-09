# QADA-607 — THE SUPERVISOR (v5.8.0 candidate)

A bounded advisory controller outside the decoder. Historical observation sources must pass QADA-604 replay. The supervisor derives a transport-state trace and retains both QADA-605 and QADA-606 diagnostics as one evidence family. Recurrence never grants correction or routing authority.

| State | Rule |
|---|---|
| CLEAR | No active transport review |
| WATCH | One nonempty transport-failure batch |
| REVIEW | Two transport-failure batches; two clean nonempty batches clear |
| HOLD | Native failure in supplied history; no proposal |

Empty batches do not change state. Mathematical refusal counts as transport-clean, not successful logical recovery. HOLD applies within the supplied window only; no durable global latch or trust claim.

Only REVIEW can propose changing an independently supplied, strictly later plan's explicit A/B routes to AUTO. The plan's mathematical requests and timing fields are unchanged. The operator must separately review and submit the plan; the supervisor never submits it. AUTO is not guaranteed to improve outcomes. No automatic retry or synthesized syndrome.

## Owner qualification

```sh
gprbuild -p -P qada502.gpr -cargs:Ada -O2 -gnata
export QADA607_NATIVE="$PWD/build/bin/qec_ququart_oracle_cli"
OUT=$(mktemp -d)
QADA607_EVIDENCE="$OUT/normal.json" uv run --no-project python -m unittest discover -s tests -p test_qada607.py -v
QADA607_EVIDENCE="$OUT/optimized.json" uv run --no-project python -O -m unittest discover -s tests -p test_qada607.py -v
cmp "$OUT/normal.json" "$OUT/optimized.json" && echo "PASS: Exact supervisor replay"
git rev-parse HEAD
git rev-parse 'HEAD^{tree}'
sha256sum "$QADA607_NATIVE" "$OUT/"*.json
```

## API

```python
from dec import supervisor as s
# sources: immutable QADA-604 Source tuple; native: trusted QADA-601 Native
# future: canonical independently supplied later QADA-602 plan, or None
record = s.supervise(sources, native, future)
s.verify(sources, native, future, s.glass.canonical(record))
export = s.export(sources, native, future, s.glass.canonical(record))
```

The export is plain versioned data, not a QAM software integration. It retains obligations, no executable plan and no correction authority.

CLI:
```sh
SHA=$(sha256sum "$QADA607_NATIVE" | cut -d' ' -f1)
uv run --no-project python -m dec.supervisor --native "$QADA607_NATIVE" --native-sha256 "$SHA" --source plan.json wire.json receipt.json --future future.json > supervisor.json
uv run --no-project python -m dec.supervisor --native "$QADA607_NATIVE" --native-sha256 "$SHA" --source plan.json wire.json receipt.json --future future.json --verify supervisor.json
```

Repeat --source for up to eight ordered batches; omit --future for advice only. --export supervisor.json produces a verified read-only summary. Source replay may run old admitted requests, never the proposed future batch. See [contract](../research/QADA607_PROTOCOL.md). QADA-606 owner evidence recorded in [fixture](../fixtures/qada606_owner_qualification.json); previous negative/insufficient outcomes untouched. No physical noise, speedup or proof claim.
