# QADA-305 — The Newton Engine, protocol v1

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
Both methods use the same interval and complete damping domain. Grid
baseline enumerates f step 0.05, d step 0.02 with inclusive endpoints.
Gauss-Newton uses analytic Jacobian (-t a exp(-dt) sin(ft),
-t a exp(-dt) cos(ft)), solves the two-by-two normal equations,
clips proposed steps to bounds and backtracks powers of 1/2 up to 12
trials. Accept strict objective decrease only. Objective is mean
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
at each returned estimate before serialization. Independent generator
uses direct expression; tests compare waveform/Jacobian and grid to
stdlib libm oracle and check finite differences. Serialize decimal
quantities at 12 places, retain all cases and accepted steps, counts,
status, error sums and separate per-lane results. Errors include
abstained estimates; null errors for nonidentifiable lanes. Timing
uses perf_counter_ns separately for shared selection, grid and
Gauss-Newton (includes independent endpoint checks); one fixed-order
local observation, cached series factors, not a controlled speedup
claim. Historical timings and environment are descriptive, replay
recomputes semantic result but does not authenticate timing. Source
binding and cooperative lock follow QADA-304; no overwrite. Protocol
and implementation committed together, not independent preregistration.

QADA-304 predictions and exact historical matches remain hints only.
This continuous lane uses a new discrete grid candidate selector,
not HMM predictions of continuous parameters. Integration and native
promotion are deferred to QADA-306. No recovery authority.
