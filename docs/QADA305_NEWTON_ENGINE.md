# QADA-305 — THE NEWTON ENGINE

Bounded damped-cosine refinement with known amplitude and phase.
[Protocol](../research/QADA305_PROTOCOL.md). 36 synthetic cases,
six lanes, matched grid and safeguarded Gauss-Newton after common
discrete selection. Fixed Decimal arithmetic, independent objective,
monotone accepted steps, singular/limit/stall controls, frequency and
damping errors, wrong-basin proxy and separate timing observations.
Hypothesis status: EXPERIMENTAL. Analytic absolute evaluation error
bounds are documented separately from the empirical agreement test.
No discrete-field approximation or recovery authority.

~~~sh
uv run --no-project python -m unittest discover -s tests -p test_qada305.py -v
OUT="$(mktemp -d /tmp/qada305.XXXXXX)"
uv run --no-project python scripts/qada305_newton.py create "$OUT/receipt.json"
uv run --no-project python scripts/qada305_newton.py verify "$OUT/receipt.json"
sha256sum "$OUT/receipt.json"
uv run --no-project python scripts/qada305_newton.py summary
~~~

Create receipts in an owner-controlled directory (e.g. mktemp -d);
Linux procfs is required for inode-bound publication. Receipt creation
reports detected path drift after linking, rather than claiming success
at a replaced pathname. Counts include both production and independent
endpoint objective work, with separate subcounts.
Receipt verification repeats the deterministic semantic experiment,
not historical wall times. Do not compare performance without accounting
for shared candidate selection, cache order and independent checks.
The wrong-basin indicator is a declared frequency-error proxy, not a
proof of a local minimum. Convergence is not parameter correctness;
off-model and zero-amplitude controls retain no single-component truth.
This does not connect HMM probabilities to continuous parameters yet.
