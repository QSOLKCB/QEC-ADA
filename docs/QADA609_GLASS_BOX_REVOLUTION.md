# QADA-609 — THE GLASS BOX REVOLUTION (v6.0.0 candidate)

The optional guarded entry point composes the existing native decoder, Switchboard, Observatory, diagnostics and Supervisor without changing predecessor sources or receipt formats. Before historical replay, it checks all receipt bytes against a reconstructed expected shape and mathematical reference. A claimed native failure still requires real replay. The guard withholds route proposals that remove an existing simulated reservation; it never executes a future plan.

The historical QADA-608 negative findings remain reproducible and archived, including the 2→1 AUTO counterexample and three historical invocations before rejection of a malformed later receipt. The guard addresses these only on the new entry point. Observation aliases and window-local HOLD remain limitations. The owner reported Lean FAIL; cause unknown until the original proof JSON is inspected. The proof remains unqualified.

## Owner qualification

```sh
gprbuild -p -P qada502.gpr -cargs:Ada -O2 -gnata
export QADA609_NATIVE="$PWD/build/bin/qec_ququart_oracle_cli"
OUT=$(mktemp -d)
uv run --no-project python -m unittest discover -s tests -p test_qada609.py -v
uv run --no-project python -O -m unittest discover -s tests -p test_qada609.py -v
uv run --no-project python -m scripts.qada609_release --native "$QADA609_NATIVE" --output "$OUT"
uv run --no-project python -O -m scripts.qada609_release --native "$QADA609_NATIVE" --output "$OUT" --verify
git rev-parse HEAD
git rev-parse 'HEAD^{tree}'
sha256sum "$QADA609_NATIVE" "$OUT/"*.json "$OUT/"*.zip
```

The source archive is not a binary release. Timing is measured only after semantic correctness; summaries replay from retained samples. Divide p50_twice_ns by two for median nanoseconds. No speedup threshold or claim of physical performance. The direct CLI remains independently available.

## Guarded API

```python
from dec import revolution as v6
# sources: existing immutable QADA-604 triples, native: trusted Native.
# future: explicit later canonical QADA-602 plan, or None.
record = v6.supervise(sources, native, future)
v6.verify(sources, native, future, v6.g.canonical(record))
```

See [protocol](../research/QADA609_PROTOCOL.md) and [owner QADA-608 receipt](../fixtures/qada608_owner_qualification.json). All existing workflows, owner qualification and explicit release approval remain separate gates. No production promotion, QAM dependency, proof discharge or automatic release.
