# QADA-304 — THE HIDDEN STATE

A bounded supervised synthetic binary hidden-state experiment using the
audited QADA-303 historical corpus. See [protocol](../research/QADA304_PROTOCOL.md).
Four policies, 256 historical training records, 192 evaluation tapes
(128 known-family, 64 unseen-family). A separate four-fold leave-one-generator-
out comparison refits on three families and scores the excluded family's
32 tapes as UNKNOWN, giving 128 additional fold evaluations per policy.
The original known-family results are not family-disjoint. HMM uses exact rational forward
likelihoods, not a physical fault model. Unknown is an abstention decision,
not a calibrated unseen-state probability. No recovery authority.

From a committed checkout:

~~~sh
uv run --no-project python -m unittest discover -s tests -p test_qada304.py -v
OUT="$(mktemp -d /tmp/qada304.XXXXXX)"
uv run --no-project python scripts/qada304_hidden_state.py create "$OUT/receipt.json"
uv run --no-project python scripts/qada304_hidden_state.py verify "$OUT/receipt.json"
sha256sum "$OUT/receipt.json"
~~~

The experiment builds a fresh ephemeral archive at the current source
binding; it never overwrites existing evidence. Compare group-level
confusion, coverage and unseen rejection, and known-only calibration,
log loss and Brier scores. Schema v2 retains every posterior and outcome,
including fold-specific training identities, models and rejection results.
The family-blocked lane measures rejection of excluded families, not
classification of a label missing from training.
Divide the loss sums by the known count and one million for per-tape means.
No timing, accuracy improvement or formal proof claim before qualification.
Publication holds the QADA-303 cooperative source lock; ordinary external
Git/editor changes are not intercepted. Replay requires the exact recorded
revision. The QADA-303 test-only connection cleanup changes its source
binding; historical databases/receipts remain tied to their original commit.
