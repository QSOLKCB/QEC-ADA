# QADA-400 — THE DECODER INTERFACE

Generation IV starts in a separate [dec/](../dec/) directory. The old
decode/ directory and existing native kernels remain unchanged.
[Protocol](../research/QADA400_PROTOCOL.md).

The common Python API admits immutable ordered stabilizer definitions,
validates finite-field dimensions and commutation, and binds results to
model identity, policy and measured syndrome. Pauli coordinates are X
then Z; additive correction has negative syndrome. FOUND certifies
syndrome consistency, not logical success. Refusal carries no correction.

~~~python
from dec.models import fixed
from dec import PreparedDecoder

model = fixed()
decoder = PreparedDecoder(model, "radius_one")
result = decoder.decode((0, 0, 0, 0))
print(result.record())
~~~

Use exact_small only on GF(2) <=7 sites or GF(3) <=5 sites. The oracle
minimizes joint Pauli weight and rejects inequivalent minimum-weight
ties; it is not maximum-likelihood logical-coset decoding. Separate
evaluator truth classifies stabilizer equivalence, logical failure and
unresolved. The frozen Phase 1I and QADA-104 binary comparators remain
experimental; no prior promotion decision changes.

Native lookup uses the unchanged fixed, configurable and toric kernels
through the new batch CLI. The GF(2) native classifier remains a separate
residual evaluator. Native build is not a new formal proof.

~~~sh
gprbuild -p -f -P qec_ada.gpr qec_decoder_cli.adb qec_binary_cli.adb -cargs:Ada -O2 -gnata
uv run --no-project python -m unittest discover -s tests -p test_qada400.py -v
OUT="$(mktemp -d /tmp/qada400.XXXXXX)"
uv run --no-project python scripts/qada400_qualify.py create "$OUT/receipt.json"
uv run --no-project python scripts/qada400_qualify.py verify "$OUT/receipt.json"
~~~

Receipt contains ordered-model and transcript hashes, per-cohort
logical/unresolved/coverage counts, paired outcome transitions, native
checks, binary hashes, source and descriptive timing/memory evidence.
No population inference from deterministic samples, no physical error
threshold or end-to-end performance promotion. New scalable native
BP, higher-weight candidate search beyond the small oracle, repeated
syndromes and persistence comparators are later milestones.
