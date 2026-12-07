# QADA-305 — The Newton Engine, protocol v2

**Refinement hypothesis: EXPERIMENTAL.** The bounded refinement may reduce
continuous parameter error or work relative to the grid; no superiority
or recovery authority is qualified. Receipt schema v2 records this status.

Independent bounded continuous model, not a GF(3) decoder or a donor
implementation. Sample y[t] = a exp(-d t) cos(f t) + noise, t=0..15,
known amplitude a in {0,1}, known phase zero, angular frequency f in
[0.4,2.4] radians/sample and damping d in [0,0.32] per sample.
No extrapolation to unknown amplitude/phase, irregular sampling, quantum
syndromes or physical faults. Six lanes, six deterministic cases each:
clean, bounded noise +/-0.04, strong noise +/-0.25, domain boundary
(+/-0.01 noise), zero amplitude (+/-0.02 noise), off-model superposition
(extra 0.65 cos(2.1t) and +/-0.04 noise). SHA-256 case bytes fix
parameters and noise; 12-place samples. Zero-amplitude and off-model
lanes have no identifiable single-component evaluator truth.

Discrete selector uses only observed samples and declared amplitude:
coarse grid f step 0.4, d step 0.08, inclusive bounds, lexicographic
(loss,f,d) tie ordering. Select a frequency interval +/-0.2 around
the winning f clipped to domain; retain the winning damping as start.
Both methods use the same interval and complete damping domain. Direct
solver entry points validate the samples, ordered in-domain band and
initial estimate, and run in the fixed Decimal context. Grid
baseline enumerates f step 0.05, d step 0.02 with inclusive endpoints.
Gauss-Newton uses analytic Jacobian (-t a exp(-dt) sin(ft),
-t a exp(-dt) cos(ft)), solves the two-by-two normal equations,
clips proposed steps to bounds and backtracks powers of 1/2 up to 12
trials. Accept strict computed objective decrease only (not a certified
decrease in the exact real objective when the difference is within
evaluation error). Objective is mean
squared residual. Singular if either diagonal is nonpositive or
determinant <= 1e-18 times diagonal product. Stop at projected
gradient infinity norm <= 1e-8 (half-MSE convention), otherwise
24 iterations max; steps <=1e-12 are not accepted. Retain SINGULAR,
STALLED, ITERATION_LIMIT, CONVERGED and GRID_MINIMUM; nonconvergence
abstains, retains last finite estimate. No accepted divergent/uphill
step. A grid minimum is not certified global truth. A wrong-basin
proxy is absolute frequency error >0.2 rad/sample; separately record
truth outside selected interval, even if an optimizer converges.
Off-model results may appear confident; no model rejection claim.

Fixed Decimal 40-digit nearest-even arithmetic, fixed series and
rotation recurrence; independent objective uses direct reduced-angle
cosine series and Decimal.exp at 60 digits. Require agreement <=1e-28
at each returned estimate before serialization. This is conformance,
not the derivation of either error bound. Independent generator
uses direct expression; tests compare waveform/Jacobian and grid to
stdlib libm oracle and check finite differences. Serialize decimal
quantities at 12 places, retain all cases and accepted steps, counts,
status, error sums and separate per-lane results. Errors include
abstained estimates; null errors and error sums for nonidentifiable lanes.
Count every normal-equation loss evaluation, every production objective
call and the independent endpoint evaluation; report production/reference
subcounts and their total. Shared coarse selection counts remain separate.
Timing
uses perf_counter_ns separately for shared selection, grid and
Gauss-Newton (includes independent endpoint checks); one fixed-order
local observation, cached series factors, not a controlled speedup
claim. Historical timings and environment are descriptive, replay
recomputes semantic result but does not authenticate timing. Source
binding and cooperative lock follow QADA-304; no overwrite. Publication
requires a Linux procfs descriptor link and an owner-controlled directory
without group/world write permission. It keeps the file descriptor open,
links the written inode, syncs the directory and checks requested path and
source before success. Path replacement after linking is reported as
publication under the opened directory, not rollback. Same-UID and
privileged writers are outside the integrity threat model; no claim of
immutability after return. Protocol
and implementation committed together, not independent preregistration.

QADA-304 predictions and exact historical matches remain hints only.
This continuous lane uses a new discrete grid candidate selector,
not HMM predictions of continuous parameters. Integration and native
promotion are deferred to QADA-306. No recovery authority.

## Analytic absolute evaluation error budget (real-valued model)

Treat the finite input Decimal values as exact real numbers. For |f|<=2.4
and 0<=d<=0.32 the alternating Taylor remainders after k=35 are at most
(2.4)^72/72! < 4e-77, (2.4)^73/73! < 2e-78 and (0.32)^36/36! < 5e-60
for cosine, sine and decay respectively. The terms decrease from k=1
onward (the first ratio may exceed one). All term magnitudes and absolute
partial sums are below 12 by exp(2.4)<12; intermediates in term arithmetic
other than exact integer denominators are below 100. A 40-significant-digit
nearest-even arithmetic operation at these magnitudes has absolute error
<=1e-37 (including tiny/subnormal results). Exact ratios after k=1 are
<=1 in magnitude. The computed ratio has error <=2e-37; allowing for the
multiplication by a term of magnitude <=12 plus rounding gives a local
term error <=1e-35. Thus term error <=k*1e-35 by induction (initial terms
exact); 35 additions and the accumulated term errors contribute less than
2e-32 to each factor, including truncation. These are deliberately loose
bounds. No assumption of relative accuracy near cancellation is needed.

The exact complex state has modulus <=1. If the maximum component error
is E at the previous step, propagation through the exact decay/rotation
has component amplification at most 2. Replacing the three factors with
errors <=2e-32, using computed components <=2, and at most five rounded
operations per component contributes less than 1e-30 additional error.
By induction E_t <= (2^t-1)*1e-30 (t<=16), so all computed components
remain <=2. For sample values t<=15, E_t<3.28e-26; analytic derivative
errors including multiplication by t<=15 are <5e-25. For |y|<=4 the
residual-square perturbation is <=11*E_t; accumulation and division
rounding (magnitudes <1000, absolute per-op rounding <=1e-36) keep mean
squared objective error <1e-24. Hence 1e-24 bounds each production
waveform, Jacobian component and objective evaluation over the domain.

The reference reduces t*f (<=36) using the supplied pi decimal
(absolute error <1e-72; pi digits can independently be bounded via
Machin's identity and alternating arctangent series). At most six
periods are removed. With 60-digit arithmetic, including reduction
and subtraction, the resulting angle differs from an equivalent exact
angle by <1e-55 (cosine is periodic and 1-Lipschitz; either side of the
reduction boundary is valid). Its magnitude is <=22/7, so the cosine
remainder (22/7)^90/90! <4e-94. Absolute term/partial sum magnitudes
are <24 (exp(22/7)<24); intermediates <1000 except exact denominators.
Per-operation absolute rounding <=1e-56; the term ratio after k=1 is
<=1. Allow <=1e-54 local term error, giving term error <=k*1e-54 and
sum error <2e-51. Decimal.exp is correctly rounded (nearest-even); the
nonpositive argument -t*d has absolute rounding <=1e-56 and exp is
1-Lipschitz there. Combining the factor errors, angle reduction,
multiplication, residual-square and accumulation gives mean squared
reference objective error <1e-49. The independent objective tolerance
1e-28 is an additional empirical consistency check, not the error budget.
12-place serialization adds <=5e-13 absolute rounding; the serialized
objective bound is 5.001e-13. Bounds address evaluation of the model at
represented parameters only, not normal-equation conditioning, the
accuracy of estimated parameters, true descent, or a global optimum.
