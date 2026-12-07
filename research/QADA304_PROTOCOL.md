# QADA-304 — The Hidden State, protocol v1

Read the full replay-validated QADA-303 synthetic historical corpus from a
fresh ephemeral SQLite archive using its public provision/append/audit API.
Do not modify or migrate an owner's existing archive. Four generator labels
(period2, period3, iid, burst), 64 records each. For each archived clean
tape define its latent binary sequence as the historical clean symbols,
then derive one observed training tape by independent SHA-256 bytes below
32 (1/8 flip threshold). This is supervised synthetic latent-state training,
not unsupervised recovery of hidden physical states. Train only on these
256 paired historical records. No operator notes or earlier held-out labels
enter training. Bind the archive root, training digest and learned parameters.

Evaluate 192 tapes in ten whole groups: each known family has 16 clean
and 16 1/4-flip tapes from independent eval namespaces (128 total); two
entirely unseen families (period5 and two six-symbol blocks with opposite
bits) have 32 1/8-flip tapes each (64 total). No held-out labels enter
predict(). Distinct identities and generator/seed/noise groups, but known
families and observation values can overlap; no claim of full independent
family generalization for known-class groups. All tapes are 12 symbols.
The protocol and implementation are committed together, not independently
timestamped preregistration. No tuning after inspecting results.

Compare four class-conditional policies with equal class priors:
frequency (IID Bernoulli), exact historical observed-tape lookup (Laplace
class counts), first-order observed Markov, binary latent-state HMM.
All use the same noisy historical observations; HMM also uses the known
clean training symbols as supervised latent labels. This additional
supervision is an explicit modelling assumption. Add one to each initial,
transition and emission category. No EM or optimization. Exact lookup is
a separate in-memory index of the augmented historical training observations,
not a claim of QADA-303 SQLite speed or direct lookup of noisy tapes in its
clean archive. HMM forward marginal likelihood sums over hidden paths;
normalize positive class likelihoods across four labels. Exact arithmetic
uses Fraction, bounded 12 steps and two states; no float underflow.
For the exact comparator no matches or conflicting labels abstain;
all methods abstain on ties or top probability below 3/5. UNKNOWN is a
decision (including unseen families), not a fitted fifth hidden state or
calibrated probability of out-of-distribution membership. Report unseen
false classifications and abstention without claiming open-world detection.

Report all predictions/posteriors, group and aggregate confusion (known
labels plus UNKNOWN), classification coverage/correct counts, unknown
rejections and reason counts. Known-class multiclass Brier sum and natural
log loss sum use per-row nearest-even millionths, with 48-digit Decimal
log evaluation; unknown truth is excluded from these closed-set scores.
Zero known examples gives null scores. Ten equal-width top-confidence
bins record counts, confidence sums in millionths, unique-top correctness;
ties are counted incorrect, abstained known rows still included. No
performance or superiority gate; negative results preserved. Independent
short-path enumeration, count fixtures, abstention and tamper controls.
Exact source binding, prior source bytes, semantic replay and durable
no-overwrite receipt publication; historical environment descriptive.
No decoder/recovery/authorization, physical fault prediction, or native
proof claim. QADA-305 remains separately gated.
