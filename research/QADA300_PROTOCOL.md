# QADA-300 — bounded persistence laboratory, protocol v1

This independently designed pilot extends the eight-frame QADA-201 research
without modifying its source, fixtures, or evidence. Input is exactly 12
binary residual flags, not quantum measurement or a reconstructed GF(81)
state. Period menu 2–6. The 1,200 fixed synthetic tapes have 200 per lane:
IID fair bits; correlated first-order Markov (flip probability 1/8, fair
initial bit); one-hot periodic pulses (period 2–6, cyclic phase); single
three-frame burst; constant zero/one; and one-hot period 7 outside the menu.
SHA-256 domain-separated bytes define tapes; no fitting, training or tuning
on the cohort. This is a prospective pilot protocol committed with the code,
not an independently timestamped preregistration. These synthetic tapes
are not actual QADA-201 native result-boundary faults.

Kasiski-style: count equal nonoverlapping trigrams at distances divisible
by each period, divided by all equal nonoverlapping pairs (zero if none).
Friedman-style: pooled same-symbol pairs within residue classes divided by
all within-class pairs. Folded energy: sum of squared phase sums divided
by phase counts, less the squared total divided by 12; a rational
between-phase energy statistic, not a continuous periodogram. Scores use
exact rational arithmetic. Each method retains every maximizer including
ties; no automatic fundamental-period selection. Fixed composition and
Markov nulls enumerate all 4096 binary strings. The first conditions on
number of ones; the second conditions on the initial symbol and all four
directed transition counts. Within each conditioning class the relevant
IID or homogeneous first-order Markov model assigns equal probability.
For each method the statistic is the maximum over all five periods.
Tail counts include ties. A family flag is any method with tail probability
at most 1/60 (Bonferroni across three methods at family alpha 0.05).
Report both nulls separately, never select the smaller p-value as a joint test.
Degenerate constant/all-tied cases are retained; period candidates are
observations, not evidence of a unique generator.

Report flags per lane, flagged period coverage and singleton correctness
for in-menu periodic tapes, and total candidate ambiguity. No superiority
claim or threshold for promotion; compare null calibration descriptively
and preserve false flags and misses. Non-null lanes need not represent
periodic processes; period 7 is out of range. Cohort results are conditional
on the specified generator and deterministic sample, not population estimates.
No diagnostic authority, no decoder, native Ada, formal proof, donor code
execution, persistence database or continuous refinement in this milestone.
Receipt schema v2 (unchanged v1 experiment) binds the exact Git commit/tree,
committed source bytes, protocol, release baseline, input identity, workload
and full results. A clean match of the listed source files is required, not
of unrelated working-tree paths. The executing module is checked against its
compiled source at load, and identities are checked before and after
computation and immediately before linking. This assumes an ordinary trusted
local checkout and interpreter, not protection from hostile concurrent
processes or transient changes restored between checks.
Semantic replay requires the recorded checkout and identical canonical
results. Historical environment metadata is descriptive, not independently
authenticated; test and proof status do not claim execution by the receipt.
Independent brute-force tests check small hand fixtures and selected null
counts. Owner qualification and CI remain separate evidence. Publication
uses a synchronized temporary file, no-overwrite link and parent-directory
fsync; directory-sync failure after linking explicitly reports publication
with unconfirmed durability, and temporary cleanup failure is a warning.
Use a local filesystem supporting hard links and directory fsync.
