# QADA-203 — THE HILBERT NETWORK (implementation candidate)

## Source and clock conventions

Pinned QADA-200 reference: Marc Brendecke, QuantumSphere-Unfold
778501890cd10d768f021b47d0d9f9559d78c3df. Source-inspected
notes/research/v4_10_0_r32_r33/llm/Pruefung_Dixon_Ablage.md
(blob cf0c7e263bb7ba1f2973c2ffcf5ff09b472acb37), formal/QSFormal/QAM.lean
(blob cc8edd1e50b2828956e9844191c984a1c8588514) and Route.lean
(blob b4197f0244c0c9e16cdc986d0fe23b298c323a9f).
The note identifies H0(k)=k+1, Hmask(k)=2^k, back, reserved tag
zero, inactive mask zero and carrier C_n=2^n. QAM.shift/back supply
the inhabited-tag round trip. The primary source scheduler/update
order is not established; this is a finite QEC-ADA mapping, not
Marc's implementation or a spatial Hilbert curve.

Levels 0..6 contain 1,2,4,8,16,32,64 channels, with selector cardinality
2^(carrier). Seven indexed stages, six increments. The carrier at HS(6)
uses Dixon's 32a+8b+c address. Tags 1..64 are the shifted channel
namespace, not the eight QAM object sorts. Tag zero is inactive, and
Back is defined only for inhabited tags. Singleton masks use 64-bit
modular arithmetic, including bit 63; zero/multi-bit masks have no
singleton inverse. No carry/wrap to a new carrier level, and no
materialization of 2^64 masks. Prefix at level L is floor(i/2^(6-L)).

## Proposed topology and admission

The independent reference network is the six-dimensional binary cube:
a directed link exists when exactly one enabled address bit differs.
The complex partner (bit 5) is one dimension, not a claim that every
algebraic product is an edge. All edges have explicit integer cost
axis+1 and directed capacity 1 or 2. A node mask and directed guard
both must permit a hop. The route algorithms are flat ascending-bit,
first-free (actual Strowger First_Free across two banks), BFS and
Dijkstra with deterministic ascending node ties. Flat and first-free
greedy progress strictly reduces Hamming distance; they can fail even
when detours exist. BFS minimizes hops, Dijkstra minimizes weighted
cost. UNREACHABLE is structural disabled-axis disconnection; BLOCKED
means no feasible path under current masks/guards/usage; GREEDY_BLOCKED
is a policy failure, not a proof of disconnection.

Discovery never reserves. A separate admission checks candidate status,
endpoints, simple path, every link, current guard/capacity and recomputed
cost before committing a private reservation. It rejects invalid trit
payloads, duplicate/stale IDs and registry exhaustion. Active payloads
are exact 64-character trit strings, IDs monotonically increasing on
accepted reservations within a session, at most 16 concurrent. No
reconfiguration while occupied; release is exact ID, once only, and
returns the original bytes, even if a guard has since closed. Capacity
and slot release are in-memory operations, not crash-atomic storage or
QADA-105 authorization. Directed capacity is counted separately in each
direction. No actual transport or external side effects.

Coverage partitions all 4096 ordered endpoint pairs into missing
(structural nonlinks), guarded, saturated, available. Separately count
used capacity and active payloads, and reconcile each edge against the
active reservation ledger: leakage is usage exceeding ledger debt,
debt is ledger demand exceeding usage. Zero registers are local finite
accounting, not global OP5 closure. Route.lean's composition law is a
separate assumption; reachability alone never asserts mathematical
QAdmTransport or QClEq. No zero-divisor admission rule yet.

## Evaluation and observability

Protocol fixture committed before implementation at
8bf262c721102aa737ae82daf22ceebf80ab4514. All 127 level/address pairs,
448 leaf prefixes, invalid singleton controls; 4096 source/destination
pairs per algorithm on full cube, plus guard, disconnected, masked and
zero-mask scenarios. Heap-based Python reference and closed-form full
cube distances check full canonical native route bytes. Four cyclic
benchmark orders for identical full-topology request tapes; costs/hops,
explored nodes and process ns (including startup/I/O) are separate.
No universal speed claim.

A held-out 1024-payload cohort in groups of four, plus explicit
saturation, stale candidate, forged path, invalid payload, duplicate,
full-registry and release-after-guard-close controls. Compare state and
payload outputs with an independent Python ledger; full per-edge usage
snapshots between groups. No wrong acceptance/rejection on tested
tapes, no capacity leakage/debt allowed. Receipt binds source/tree,
binary, source files and approved plus historical QADA-202 blobs.
Independent semantic replay reconstructs the entire command/output
transcript digest. Timing is separate, not authenticated; publication
uses the existing no-overwrite multi-file staging helper.

INV-TOMO: independently calculate GF(3) observation ranks over a
cyclic channel permutation T, with rows B, BT, ... at horizons
1,2,4,8,16,32,64. Scalar, coordinate, combined and quadratic readouts
remain distinct. A nonzero constant-norm periodic perturbation is
invisible to scalar sum but visible to a coordinate stream; native
combined/quadratic signatures compared on all 64 frames. This is a
proposed diagnostic dynamics model, not network traffic or donor
physics. An exact rational C5 control crosses 1/256 at n=20 while
strictly positive; signed permutation preserves norm without recovery.
No signature authorizes admission or repair. Future topology-informed
localization and weighted cost optimization remain QADA-204/205.

## LEAN-SPARK-001

QAM.back_shift/shift_back correspondence is bounded tag arithmetic;
Route.path_admissible depends on donor model composition, not proven by
this graph. Scoped executing SPARK contracts cover carrier bounds,
Shift, Back, May_Use, Acquire and Give_Back. Full graph search,
reservation orchestration and abstract Lean refinement are not proved
by this target. Original Lean registry remains immutable. No donor
execution or source redistribution.

## Reproduce

```sh
gprbuild -p -P qec_ada.gpr qec_hilbert_cli.adb -cargs:Ada -O2
uv run --no-project python -m unittest discover -s tests -p test_qada203.py -v
out="$(mktemp -d)"
uv run --no-project python scripts/qada203_network.py create "$out/receipt.json" --observations "$out/observations.json"
uv run --no-project python scripts/qada203_network.py verify "$out/receipt.json"
gnatprove -P spark/qec_hilbert.gpr -u qec_hilbert_primitives.adb --mode=all --level=2 --report=all --checks-as-errors=on --warnings=error --output=oneline -f
```

Candidate until executed CI and owner review. No new release claim.
