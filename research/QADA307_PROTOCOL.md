# QADA-307 — The Persistence Engine, frozen qualification protocol v1

Candidate release v3.0.0. This protocol is committed before the qualification
implementation and any qualification execution. It is a public deterministic
synthetic holdout design, not a blinded trial or independently timestamped
preregistration. No policy tuning against its results. QADA-306 owner evidence
selects raw residual ranking as the sole work-reduction candidate; all eight
frozen policies remain comparators. Prior source blobs are pinned in
fixtures/qada307_protocol.json. No edits to QADA-300–306 implementations.

1200 fresh input identities, 100 per existing QADA-206 fault class. A new
SHA-256 namespace determines all 36-trit inputs and side observations.
Use the complete independent QADA-206 oracle and full native scalar/OPT
transcripts in original sequence (including stale previous output). Ten
side-channel/history groups, index modulo ten, ten per class/group:
clean (mapped family), recurring (historical period2 observation),
correlated (binary Markov flips threshold 32), unseen (period5),
ambiguous (exact historical observation plus conflicting operator note),
stale (archive bound to another project), corrupt (record digest damage),
poisoned (replayed historical forgery refused; inject misleading untrusted
hint at the policy boundary), missing (nonexistent archive), noisy
(mapped side tape with threshold 64 flip noise). Unseen refers to the
side-channel generator, not an unseen physical fault. For stale/corrupt/
missing, history policy receives UNKNOWN after actual admission failure;
other policies use clean audited training only. Residual measurement:
first six synthetic residual trits, with first trit changed by +1 mod3
when index divisible by four, and all six changed by +1 mod3 in noisy
group. No evaluator labels enter policy APIs. No policy can alter the
existing eligibility gate. Every attempt independently recomputed from
full candidate delta and reference, native differential in bounded batches.

Report actual initial output mismatches, three weak-signature detections/
misses/false flags, initial validation failures, retries, recovered and
refused cases, full payload/route/disposition parity, candidate checks,
fallbacks and incorrect accepts. Require exactly 800 accepted/400 refused
per policy and zero incorrect accepts; any disagreement blocks receipt.
Record every candidate attempt and corresponding decision; fixed catalogue
and eligible-only fallback unchanged. Separate archive controls include
forced hash alias with distinct full bytes and independently anchored root,
rejected forged replay, stale/missing/corrupt refusal, conflicting notes.
All databases ephemeral and outside the trust ledger.

Four alternating policy passes on identical ordered cases; exact semantic
parity across passes. Report per-pass timings and shared oracle/native/
archive preparation costs, storage, process RSS; first pass is not a
guaranteed OS-cache cold run. Amortized arithmetic cost estimates for 1,
10, 100 repeats use observed preparation/oracle/native costs explicitly;
not measured end-to-end repeated deployments. Work uncertainty: paired
fault-class cluster bootstrap (512 draws, fixed SHA namespace, 12 classes
sampled with replacement); report 2.5/97.5 percentile bounds on check-count
reduction, using integer counts and exact rational arithmetic. Descriptive
bounded synthetic uncertainty, not population inference. Candidate work
gate: raw strictly fewer total checks than fixed, positive lower bootstrap
bound, identical acceptance. Timing superiority is not automatically
promoted even when work gate passes. Existing full reference is already
computed: downstream candidate savings are not upstream verifier savings.

Release scope: preserve negative findings, experimental inference and
continuous results; no production authority, decoder or hardware claim.
Owner approval, exact-tree correctness CI, separate scoped GNATprove
evidence and local receipt verification are required before tagging.
Source/binary binding and semantic replay use QADA-306 discipline;
historical timings are descriptive. Generation IV stays deferred.
