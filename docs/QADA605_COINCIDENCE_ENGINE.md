# QADA-605 — THE COINCIDENCE ENGINE (v5.6.0 candidate)

Acknowledgement: Marc Brendecke's Friedman/Kasiski and Markov-null research prompted this independent laboratory. See [protocol](../research/QADA605_PROTOCOL.md) for immutable donor pins, precise score definitions, and limits. No donor implementation or data copied.

The engine compares exact categorical coincidence and matching trigram distances. Missing slots stay missing, not zero; the full syndrome or one explicitly selected base-4 digit lane can be analyzed. Two detectors separately report candidate peaks, harmonic families, ambiguity, insufficient evidence and two scan-wide null ranks. Neither detector can authorize a correction. The smaller geometric projections are not used as authoritative temporal data.

The null experiment compares IID uniform/biased, persistent Markov, regime shift, periodic and masked periodic generators; matched-marginal shuffled controls use the identical mask. Whole generator configurations are held out, not random rows from one stream. The fixed 19-draw fitted Markov test is exploratory and not a calibrated universal significance test.

## Owner qualification

```sh
gprbuild -p -P qada502.gpr -cargs:Ada -O2 -gnata
export QADA605_NATIVE="$PWD/build/bin/qec_ququart_oracle_cli"
OUT=$(mktemp -d)
QADA605_OBSERVED="$OUT/observed.json" uv run --no-project python -m unittest discover -s tests -p test_qada605.py -v
QADA605_OBSERVED="$OUT/observed-opt.json" uv run --no-project python -O -m unittest discover -s tests -p test_qada605.py -v
cmp "$OUT/observed.json" "$OUT/observed-opt.json"
uv run --no-project python -m scripts.qada605_experiment --output "$OUT/experiment.json"
uv run --no-project python -O -m scripts.qada605_experiment --verify "$OUT/experiment.json"
uv run --no-project python -c 'import json,sys; print(json.dumps(json.load(open(sys.argv[1]))["counts"],indent=2))' "$OUT/experiment.json"
git rev-parse HEAD
git rev-parse 'HEAD^{tree}'
sha256sum "$QADA605_NATIVE" "$OUT/"*.json
```

No native environment variable means the source-integration test explicitly skips. Experiment output requires a new file; replay does not overwrite it.

## API

```python
from dec import coincidence as c
stream = (3,0,1,2,0,1,0)*24
report = c.diagnose(stream, 4)
c.verify(stream, 4, c.canonical(report))
# For existing QADA-604 Source tuple and trusted Native:
# report = c.observe(sources, native)  # full 8-bit syndrome
# report = c.observe(sources, native, lane=0)  # explicit two-bit digit
```

Period multiples can have stronger scores than the fundamental. Report candidate sets, not unjustified unique periods. The synthetic comparison is not a decoder performance experiment. Source replay may execute the existing decoder but cannot change its request or receipt. No network, proof or physical noise claim.
