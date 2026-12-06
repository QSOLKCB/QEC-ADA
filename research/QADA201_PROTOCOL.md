# QADA-201 preregistered bounded fault experiment

Protocol v1 is frozen in fixtures/qada201_protocol.json before candidate
execution. The laboratory runs actual native bounded operations, then
injects faults at their result boundaries in isolated copies. It is not a
fault injector inside every instruction of the native kernels.

Eight frames per trial, 100 per fault class, 1,200 held-out trials.
Each input is 16 trits derived from SHA-256 under a distinct seed.
The separate exhaustive domain varies the first two trits over all nine
pairs and holds the other fourteen at zero, changes each of 22 result
positions by either nonzero GF(3) delta, for 396 single-fault cases.
Fault class and mutation location are evaluator-only. All policies see
the same input and observed results; no oracle fault location is supplied.

Policies: fixed lane-order exact comparison; diagnostic-only observation
(no admission); diagnostic-ranked exact comparison. A weak per-lane
checksum compares the expected and observed sum modulo three. Paired
opposite changes cancel it; full comparison still detects them.
Diagnostic ranking uses the eight binary weak-residual flags per lane.
Prespecified statistics: frequency, index of coincidence, repeated
nonzero-symbol gap divisibility at lags 2–4 (Kasiski-style), maximum
lagged coincidence at 2–4 (Friedman-style), deviation of run count,
same-state transition concentration (Markov-style), exact period-2/4
integer Fourier power. These are finite diagnostic analogues, not a
port or equivalence claim about Marc's tools. Exact conditional
permutation p-values are descriptive; frequency and IC are constant
under this null. Spectral sensitivity also conditions on transition
count. Bonferroni over 35 tests per trial; eight symbols severely
limit resolution. No inference across trials is claimed. The rank is a
heuristic even when nothing is significant. No diagnostic can authorize
recovery or accept a result.

Primary endpoint: sum of lane comparisons through first exact mismatch
on matched held-out corrupted initial outputs. Improvement requires
strict reduction and identical final acceptance with no incorrect
acceptance. Full verification of all output bytes remains mandatory
regardless of diagnostic ordering. Report localization accuracy,
missed weak checks, false alarms, refusal and recovery separately,
plus actual observational timing and overhead; no speed threshold.
The sample is synthetic and deterministic, not an independent random
sample of hardware faults; report descriptive per-class counts and
paired differences, not population confidence guarantees.

A retry is an independent clean native evaluation from an immutable
input checkpoint; persistent faults and damaged checkpoints are explicit
negative controls. At most one recovery attempt. The independent Python
oracle computes all expected values from original inputs, not planted
fault metadata or native output. It checks the entire candidate before
a native SPARK transition gate permits publication. This trusted oracle
and checkpoint model is an explicit boundary; common-mode compromise,
wrong inputs, arbitrary internal corruption, physical quantum logical
recovery, durable storage and security authorization are outside scope.
No QADA-105 ledger mutation, donor execution or production decoder change.
