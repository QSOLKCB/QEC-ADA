# QADA-204 preregistered experiment

The finite family extends QADA-202's signed binomials by two independently
selected control elements. This is an exploratory algebraic family, not
a classification of the Dixon zero divisors. The directional witness
(1+e9)(e2-e11)=0 while the reverse product is nonzero was found before
the protocol freeze. Include both parenthesizations with e4, nonzero
cancellation and disjoint support nonzero products.

For scheduling, actual feasibility is explicitly independent: exclusive
resource equality, four-job concurrency bound, valid directed Hilbert
route and capacity. Each batch has eight jobs with fixed endpoints,
algebra label, resource, service duration and payload; all arrive at
tick zero. Release completed jobs before admitting new ones. Select
among feasible candidates with stable input-order tie break. Policies:
first-free (greedy then Dijkstra fallback); shortest (Dijkstra, lowest
weighted path cost); ordinary load balance (lowest current edge load
sum, then cost); mask-only (fewest overlapping support pairs with
active jobs, then load and cost); annihilation-guided (fewest nonzero
ordered products with active jobs in both directions, then load and
cost). Only ordering differs for the last three. Annihilation never
waives independent feasibility. IDs assigned in admission order; exact
original payload must be returned on release. Record per-job start/end,
route, cost, search work, failures, max active and peak edge usage.
Fairness: maximum latency and Jain index of reciprocal completion
latencies; report exact rational Jain value. Report all results,
including zero candidate advantage. No policy promotion without the
primary criterion. No actual network traffic.

Temporal reconstruction is separate: same cyclic shift model as
QADA-203, no arbitrary fault dynamics. Determine exact minimum sampled
integer horizon, solve full-rank GF(3) systems independently and verify
all supplied observations. Use native quadratic signature readouts on
the 64 basis and 128 newly seeded state tapes. Short horizon produces
an explicit nonzero nullspace witness. A corrupted observation may be
inconsistent or alias a different state; neither successful solve nor
zero syndrome authorizes correction. Keep historical experiments intact.
