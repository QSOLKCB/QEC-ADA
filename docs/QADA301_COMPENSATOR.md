# QADA-301 — THE COMPENSATOR

Independent exact GF(3) symmetry decomposition, inspired by Marc Brendecke's
H388/H389. [Protocol](../research/QADA301_PROTOCOL.md) and
[source inventory](../fixtures/qada301_sources.json) describe source identity
and distinctions. Four models (left swap, kernel sign, right swap, oblique
control) on six trits; exhaust all 729 vectors per model. The experiment
compares observation fibers, exact rank and operation counts, retains aliases
and a nonorthogonality witness. No decoder or repair authority.

From a committed Git checkout, on a filesystem supporting hard links and
directory fsync:

~~~sh
uv run --no-project python scripts/qada301_compensator.py inspect 012012
uv run --no-project python -m unittest discover -s tests -p test_qada301.py -v
OUT="$(mktemp -d /tmp/qada301.XXXXXX)"
uv run --no-project python scripts/qada301_compensator.py create "$OUT/receipt.json"
uv run --no-project python scripts/qada301_compensator.py verify "$OUT/receipt.json"
sha256sum "$OUT/receipt.json"
~~~

The receipt records commit/tree, input/result hashes, source inventory,
environment and scoped test/proof status. Replay recomputes all results on
the recorded checkout; recorded environment is not authenticated. Source
drift and overwrites refuse. Manifest bytes are read from the pinned Git blob
and digest-checked. Creation, linking, cleanup and synchronization use the
same opened directory descriptor (POSIX); if the directory is renamed, the
receipt remains in that original directory, not its pathname replacement.
A post-link directory sync failure explicitly means publication occurred but
durability is unconfirmed; cleanup warnings
do not invalidate durable publication. No claimed performance improvement,
formal proof, physical Dirac operator or donor implementation parity.
