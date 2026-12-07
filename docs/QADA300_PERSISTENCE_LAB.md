# QADA-300 — The Persistence Lab

This isolated Python-standard-library research candidate implements the
[protocol](../research/QADA300_PROTOCOL.md). It does not change QADA-201,
native Ada, the trust ledger or any decoder. Exact rational scores and two
finite conditional nulls preserve ties and use max-statistic tails across
candidate periods plus Bonferroni across methods. It does not implement
Marc's entire pipeline, HMM, Newton refinement, or a physical Dirac operator.

From the repository root:

~~~sh
uv run --no-project python scripts/qada300_persistence.py inspect 010101010101
uv run --no-project python scripts/qada300_persistence.py create /tmp/qada300.json
uv run --no-project python scripts/qada300_persistence.py verify /tmp/qada300.json
uv run --no-project python -m unittest discover -s tests -p test_qada300.py -v
~~~

Use a committed Git checkout and fresh output path on a local filesystem
supporting hard links and directory fsync. Creation refuses overwrite or
source drift. Schema v2 records exact commit/tree, source and input hashes,
workload, environment, test/proof status and complete 1,200-tape results.
Verification requires the recorded checkout, reconstructs the semantic
evidence and checks canonical bytes; it does not authenticate historical
environment metadata. Tests/proofs are not claimed by receipt creation.
A directory-sync error after linking means the destination exists but its
durability is unconfirmed; inspect and verify it rather than blindly retry.
A cleanup warning may leave a temporary name without invalidating a
durably published receipt. No performance, proof or superiority claim is
made. Existing full unittest discovery includes the new regression tests.
