# QADA-405 — THE PERSISTENT DECODER

v3.6.0 candidate. Public protocol frozen before implementation, not blinded.
Baseline a14769f1da497ecac8c66e8359acebafceadf46e, tree de5f64cd127b3ec95a9280c161f1deb4e4987e34. Owner QADA-404 receipt 73b4557409c97078d2ba2d7741ff0b317107e035b5e0be382c39946f5d7c6316.
Owner reports 12/12 tests and replay/checksums; numerical outcomes not supplied.
Keep QADA-304 family-blocked rejection and QADA-307 negative promotion results.
QEC MINE-001/008/009/015/027/028 and pinned INVARIANT INV-003/Hunter
are research guidance only, no imported donor execution or transferred proof.

Archive: 96 labelled synthetic historical observations, the 48 QADA-404
generator cases from each development toric2x2 code. Training labels
are the declared generator fault classes, never evaluation labels.
Store exact observation rows, code identity, sample ID, class and
observable feature; no correction or logical success label. Canonical
immutable JSON record and SHA-256 seal in the qualification receipt;
regenerate the whole training archive from frozen sources on replay.
No live archive writes or online learning. Hash alone is not trust.
Feature = three counts clipped at 2: terminal nonzero weight, first
noisy syndrome nonzero weight, final noisy-to-terminal mismatch count.
No model name or planted truth in the feature. This is deliberately
lossy and may alias. Distinct training sample identities; repeat
observation values allowed. Evaluation uses fresh seed qada405-eval-v1,
48 histories/model, same eight balanced class construction as QADA-404.
All chain, mixed and toric33 evaluation models excluded from training;
toric33 is size holdout, not independent family. Report exact same-code
observation overlaps in development; no claim of blinded external validation.

Candidate pool is exactly frozen QADA-404 pool. Classify each candidate
history into eight generator archetypes, else other (no matching template).
Clean = zero events; single = one data/no readout; adjacent_pair =
two same-state data events on one declared pair in same round, no
readout; nonmatched_pair = same-round same-state two sites outside map,
no readout; pair_readout = matched pair + one readout; separate_rounds =
two equal-state events on matched sites across rounds, no readout;
readout_only = zero data + one readout; pair_extra = matched pair +
one extra event in other round, no readout. Otherwise other.
Global comparator uses training counts across all features. Conditional
uses exact feature bucket if >=3 records, otherwise no learned penalty.
Shuffled negative control cyclically rotates the eight training labels
by one, retaining feature and sample multiplicity. Penalty is integer
floor(6*(max_count-class_count)/max_count), zero if no supported bucket;
other count zero. Add penalty to original geometry cost. Scores are
heuristic bounded costs, not calibrated probabilities. All policies
see identical pool and original geometry baseline; preserve base
UNRESOLVED/AMBIGUOUS regardless of learned score. New equal-best
inequivalent cumulative cosets refuse. Experimental conditional/global/
shuffled may change a uniquely admitted baseline coset; guarded_history
refuses if conditional changes that coset. Exact syndrome and independent
history/cost verification always required. No correction authority from
archive or confidence. Guard is conservative relative to baseline,
not proof that baseline is correct. No speed or accuracy promotion.

Compare terminal_only, spacetime_osd, pool_geometry, global_frequency,
conditional_history, shuffled_history, guarded_history. Report support/
abstention and class predictions, candidate and coset changes, paired
logical transitions, coverage and failures by family/fault class.
Use existing native Python/Bun batch reference parity for spatial and
temporal requests. Retain complete semantic transcript digest and
archive bytes, independent scoring/coset oracle; no threshold claim.
No hidden-state or recurrence claim from two-round histories. QADA-405
is an experimental frequency-based persistence lane, not a new HMM or
formal proof. No merge/tag/release or production promotion.
