# QADA-OPT-002 — Qualification Acceleration

[Frozen protocol](../research/QADA_OPT002_PROTOCOL.md). This is a
qualification-only optimization before v4.0.0 publication; no change
to the public decoder, historical receipts, native binaries, proof
targets, candidate universe, fault cohorts or policy authority.

The owner interrupted an additional merged-main receipt during a
repeated archive feature calculation. That is evidence of an
opportunity, not a measured dominant bottleneck.

## Exact materialization

For each admitted observation, the original seven-policy lane
(three geometry and four persistence policies) reconstructs the same
canonical pool seven times on the candidate side and seven times on
the independent evaluator side. The optimized lane validates the
whole pool, reconstructs each candidate once per side, and separately
materializes its costs for the three geometry maps and its class label.
The candidate uses the frozen cumulative reconstruction and discount
formula; the evaluator uses the independent physical simulator and
explicit pair-block formula. No candidate-side cost, correction,
feature or coset cache is used as evaluator truth.

The archive is immutable. Two separately constructed feature-to-count
indexes use exact three-integer tuple keys and preserve row multiplicity.
Shuffled counts are the same cyclic rotation as the original policy.
Only exact correction tuples and, independently, exact field difference
tuples are memoized within one observation and code. No approximate
key, global cache, history pruning, skipped native trace verification,
or changed logical classifier.

Original adaptive calls (including the original repeated pool
construction within them), actual one-shot native timing controls,
exact tiny census, batch C/D/reference byte parity, independent logical
outcomes, full transcript digest, and source/provenance checks remain.
The seven-policy loop inventory is reduced from 7N to N per side;
this is not a claim of a sevenfold whole-qualification speedup.

## Run

Bun 1.4.5, GNAT/GPRbuild and the same three executables as QADA-406.
No new packages and no native rebuild needed if the previously validated
binaries have been retained unchanged.

~~~sh
uv run --no-project python -m unittest discover -s tests -p test_qada_opt002.py -v
OUT="$(mktemp -d "$HOME/QEC-ADA-OPT002-validation-XXXXXX")"
uv run --no-project python scripts/qada_opt002.py create "$OUT/receipt.json"
uv run --no-project python scripts/qada_opt002.py verify "$OUT/receipt.json"
(cd "$OUT" && sha256sum receipt.json > SHA256SUMS && sha256sum -c SHA256SUMS)
~~~

The new receipt schema is qada-opt002-v1, with the complete QADA-406
result object and same semantic result digest for identical runtime
and binaries. Use the new command for both creation and verification.
The original qada406_qualify.py remains the independent executable
reference. Progress reports go to stderr, not canonical receipt bytes.
A Ctrl+C reports interruption and exits 130; no successful receipt is
claimed. Existing receipts are not overwritten.

## Matched A/B

~~~sh
uv run --no-project python scripts/qada_opt002.py compare --repeat 1 > "$OUT/comparison.json"
~~~

Compare executes the actual frozen QADA-406 analyze() and the optimized
analyze() in the same committed checkout, same toolchain and binaries.
Require complete canonical result bytes (including transcript digests,
work counters, refusals, logical outcomes, archive and runtime identities)
to match. Optional repeats 1..3 alternate execution order.
Report elapsed analyze time and summed search timings separately;
source snapshot overhead is excluded from these A/B timings.
The receipt create/verify command still performs the historical source
checks. Timings are descriptive, not independently authenticated.
The dedicated CI runs the full comparison and new receipt replay; the
legacy workflows remain intact. The extra qualification job deliberately
adds comparative verification rather than reducing total CI workload.

Expected results: COMPLETE_RESULT_BYTES_MATCH in comparison, identical
result SHA-256 in accelerated receipt, successful replay and
MATCHED_ADAPTIVE_RELEASE_CANDIDATE_PASS in result.correctness.
No mandatory speed threshold or automatic promotion. Keep the measured
negative result if the accelerated path is slower. Do not publish a
release until the owner reviews the final evidence and scoped proof.
