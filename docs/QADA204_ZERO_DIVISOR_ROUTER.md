# QADA-204 — THE ZERO-DIVISOR ROUTER (candidate)

A bounded engineering experiment, not a physical routing law. See
[preregistered protocol](../research/QADA204_PROTOCOL.md) and
[machine-readable protocol](../fixtures/qada204_protocol.json), committed at
0f733c78601a6fab1c419f002a2db94b14656d70 before native implementation.

The 64 nonzero elements comprise 62 signed binomials with square-one
basis direction and two controls. All 4096 ordered products are computed
in native signed Dixon arithmetic and compared to the independent
recursive oracle. The inventory records directed annihilation and mask
disjointness separately; nonzero product and asymmetry witnesses are
explicit. In particular x=1+e9, y=e2-e11, z=e4 give xy=0, yx!=0 and
(xy)z=0 but x(yz)!=0. These are not transport or scheduling theorems.

## Scheduling contract

Eight jobs per batch, 128 batches, fixed 64-trit payloads, independent
exclusive bank per job, at most four concurrent jobs, directed capacity
two on the existing Hilbert cube. All arrive at tick zero; service
duration is 1..4 ticks. Every third batch closes 0->1 and 2->3. The
new SHA-256 seed qada204-holdout-v1 fixes endpoints, algebra labels,
exclusive banks and durations from the first five hash bytes modulo
their respective bounds. Every fourth batch replaces the first four
jobs with shared endpoints 0->1, alternating directional annihilator
labels, banks 0,0,1,2 and service duration four. Payloads are generated
independently of those overrides. This deliberately includes adverse
correlations, not a representative hardware distribution.

Five policies compare on identical tapes: first-free with Dijkstra
fallback, shortest cost, ordinary load balance, mask-guided and
annihilation-guided. The final three rank by (algebra/mask penalty,
current directed path load, cost); ordinary load balance has zero
penalty. Shortest ranks by cost; first-free by input order. All
ties retain input order. No policy changes the underlying feasibility
contract. Every reservation rechecks bank exclusivity, concurrency,
path and current link capacity and calls the existing Hilbert API;
release must reproduce the original bytes. The independent Python
ledger compares every job result and batch summary. It measures
same-bank conflicts separately from algebra and mask predicates;
path capacity conflicts remain dynamic and independently checked.
Actual admission failures after preflight are errors, not silently
discarded. Blocked proposals count unsuccessful route searches.

Report completion, wait and completion latency in logical ticks,
maximum latency, Jain fairness on reciprocal latency, route cost,
search count, explored nodes, peak concurrent jobs/edge use, and
ledger debt/leakage. Five cyclic orders use matched batch process
timings (startup and I/O included); those observations are not
authenticated by replay. No promotion unless annihilation improves
total latency over ordinary load balancing, does not worsen maximum
latency, completes all jobs without invalid reservation and remains
within twice the baseline median measured process time. Negative
results remain valid. This is not a global schedule optimum or a
claim about real traffic.

## Temporal observability

The independent GF(3) elimination scans every integer horizon 1..64
for QADA-203's cyclic channel permutation. A full-rank selected row
system is inverted once. Native quadratic readouts are then checked
on 64 basis states, 128 new deterministic states and a nonzero
short-horizon kernel witness. The reconstruction verifies **all**
observations, not merely the selected independent rows. A changed
redundant observation is refused. This detects that particular
inconsistency, not arbitrary corrupt observation streams: consistent
aliases can still exist. This is exact initial-state reconstruction
under known linear dynamics, not automatic correction, not a native
solver and not evidence of physical self-stabilization.

## Verification and reproducibility

The scoped SPARK target verifies the executing eligibility conjunction;
the native Hilbert scalar and capacity primitives remain under their
existing proof targets. Complete graph, scheduling, ledger and
reconstruction correctness is tested against independent bounded
oracles, not proved as a general theorem. No QAM composition axiom
is inferred from graph connectivity. No donor code or proof execution.
QADA-202/203 and INV-TOMO historical evidence remain unchanged.

```sh
gprbuild -p -P qec_ada.gpr qec_zero_router_cli.adb -cargs:Ada -O2
uv run --no-project python -m unittest discover -s tests -p test_qada204.py -v
out="$(mktemp -d)"
uv run --no-project python scripts/qada204_router.py create "$out/receipt.json" --observations "$out/observations.json"
uv run --no-project python scripts/qada204_router.py verify "$out/receipt.json"
gnatprove -P spark/qec_zero_router.gpr -u qec_zero_router_gate.adb --mode=all --level=2 --report=all --checks-as-errors=on --warnings=error --output=oneline -f
```

Candidate until CI and review. The new scheduling heuristic is isolated
from production and never grants correction or trust authority.
