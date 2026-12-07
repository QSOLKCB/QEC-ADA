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

Use a fresh output path; creation refuses overwrite. Verification recomputes
the entire canonical receipt including source hashes and 1,200 diagnostic
tapes. Record git HEAD and HEAD^{tree} separately. No performance, proof or
experimental superiority claim is made before actual qualification.
The existing full unittest discovery includes the new tests; no workflow
or native source changes are needed in this first milestone.
