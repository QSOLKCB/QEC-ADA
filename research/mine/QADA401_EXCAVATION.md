# QADA-MINE-002 — THE FIVE EXCAVATIONS

Pre-QADA-401 research dossier, not a decoder implementation or release.
QEC donor commit `27bbc798c4e38138ca5b0fff70b15c3271a1917d`, tree
`256aa5a6bc60105ff5bd634ba3ecc6c0947262d9`. QEC-ADA baseline
`cdc56d68a5ca981d751a8271c025d4c33c8b269a` (merged MINE-001).
Original MINE-001 catalogue, inventory, tool and receipt bytes unchanged.
The supplement adds MINE-017–031 (15 claims, 57 anchors in 10 files);
the combined catalogue has 31 claims and 84 anchors. Evidence is source
inspection plus independent bounded mathematical controls, never execution
of QEC. See [exact source anchors](QADA401_EXCAVATION.json).

## 1. Finite-field foundations

Source: QEC src/qec_qldpc_codes.py lines 46–142, 150–293, 304–427;
pass1-invariants-hardening/qldpc/{field,invariants,lift}.py.
The canonical GF2e uses polynomial coefficients encoded in integers,
XOR addition, carry-less multiplication mod x^2+x+1, x^3+x+1 or
x^4+x+1, and companion matrices C(a) whose columns are a times the basis
vectors. Independent checks cover 336 ordered element pairs across
GF(4), GF(8), GF(16), both addition and multiplication, and unique
inverse for each nonzero element.

**Do not port the generic transpose assertion.** C(a+b)=C(a)+C(b) and
C(ab)=C(a)C(b) do not imply that C(a)C(b)^T=C(ab).
GF(8) with polynomial x^3+x+1 gives BX=(1,2), BZ=(1,5);
1+2*5=0 in GF(8), but the expanded product is:

    1 1 0
    1 0 1
    1 0 1

even when both sectors share column circulants. The donor's actual
duplicated-column construction has the stronger cancellation property:
each repeated term cancels in characteristic two. Independently check
all 336 paired-block cancellations. This does not establish distance,
rank, or general CSS admission. For arbitrary fields use a compatible
dual-basis representation or require exact binary commutation after
expansion. Historical additive shifts give a sufficient lifting condition
for binary base matrices; do not assert necessity for a particular pair.

Canonical QuantumLDPCCode computes real-valued matrix_rank for moderate
sizes (350–351), and estimates k from row counts for larger sizes.
The binary rows 110,011,101 have real determinant 2, real rank 3, but
GF(2) rank 2 (four row-space elements). The older pass1 invariant
implementation uses exact sparse GF(2) rank; its rank test docstring
incorrectly calls the real rank 2. QADA-400 already admits exact GF(p)
rank, so retain it. Zero columns (odd leftover in donor builder),
redundancy, distance and field validation remain separate controls.
GF(2^e) is a code-construction research lane, not GF(3) BP arithmetic.
Do not expand QADA-401 into a new protograph generator; use admitted
frozen code fixtures first.

## 2. Canonical belief propagation

Source: canonical bp_decode at 674; flooding 1542–1655; layered
1822–2047; postprocess 2059–2090. It stores dense messages despite
adjacency lists. Flooding computes all check updates before variable
updates; layered uses current totals immediately; residual sorts by
descending previous residual then check index; hybrid splits even/odd.
Adaptive schedule restarts rather than transferring messages (1360–1488).

Binary min-sum: outgoing magnitude is minimum absolute incoming LLR
excluding target, sign is (-1)^syndrome times the other signs. Zero
sign is +1. For d>=2, first/second minima and total sign give exactly
the same ordinary min-sum outputs. Independent scalar vs two-minimum
control: 7,800 vectors/target combinations, degrees 2–5, LLR alphabet
{-2,-1,0,1,2}. Tied minima give equal magnitude; donor improved modes
assign alpha1/alpha2 by chosen index, so a deterministic tie rule matters
there. Do not claim equivalence for those modes from this control.

Negative controls: donor degree-one convention returns zero, although
H=[1], s=1 forces bit 1; positive prior then yields hard0. A correct
constraint update must force the singleton (or use a documented finite
saturation with final exact check). Total tanh product / (excluded
factor+epsilon) loses nonzero extrinsic products when the excluded
factor is zero; direct product or prefix/suffix avoids this. Degree-zero
check with nonzero target is inconsistent. Clip/damp order is part of
the operator; rounding, max iteration and refusal must be explicit.

**Proposed GF(3) path (independent design, not donor BP parity):**
for parity check sum a_j*x_j=s mod p, let incoming costs V_j(x)
be normalized relative costs. Compute raw outgoing cost at x as
min over assignments of the other neighbors satisfying sum a_j*u_j
=s-a_i*x of sum V_j(u_j). Min-plus convolution over residues gives
a bounded dynamic program, normalized by subtracting minimum, with
unreachable residues represented explicitly. For a nonempty excluded
set of 1–3 neighbors, all 19 normalized three-cost vectors with entries
0..2 and all nonzero coefficients 1,2: 56,354 input combinations, all
three residues compared to brute force (169,062 residue comparisons).
Singleton empty-exclusion is a hard constraint, not a fabricated finite
cost. This is a local arithmetic witness, not an integrated decoder.

Proposed baseline: integer normalized min-sum, sparse edge indexing,
fixed flooding schedule, deterministic lowest-symbol tie, explicit
bounded iteration and saturated costs with wide intermediate sums.
Apply to CSS X/Z sectors independently for first milestone; for general
mixed stabilizers either refuse explicitly or declare separate bounded
Pauli-factor path, not silent split CSS. GF(3) measured syndrome is
HX*z followed by -HZ*x; return additive negative estimate as QADA-400.
Freeze field, graph, allowed priors, rounding and saturation before
implementation; GF(3) factor normalization is not signed ternary
projection. No OSD, decimation, repeated measurement or adaptive
promotion in the initial native core.

## 3. Joint decoding

Source: JointSPDecoder 442–567, depolarizing_channel 588–610,
Pauli-frame composition 617–648. The class claims joint X/Z sum-product
but actual decode calls separate component BP with marginal 2p/3 for
both, HZ detects X, HX detects Z. Both syndromes are checked, but no
iterative cross-component exchange occurs. Keep it as a split
conventional comparator, not a qualified joint decoder.

Independent witness p=1/10: true P(Y)=1/30; independent marginal
product P(X-component=1)P(Z-component=1)=1/225. The joint depolarizing
prior is four Pauli costs/probabilities, not two independent marginals.
QADA-402 can investigate explicit Pauli-factor updates over four
binary or nine ternary Pauli states and bounded candidate search.
A qutrit depolarizing extension would use eight nonidentity states
with declared probability p/8; it is a proposed model, not donor
implementation. Planted errors remain evaluator-only.

## 4. Invariant-driven computation elimination

Sources: bp_dynamics sign/CRC precomputation; bp_freeze_detection;
idempotence_class_detector and runtime_skip_safety_validator.
The latter are advisory-only. Reuse of an observable diagnostic is
not reuse of a complete coupled message update.

Concrete candidate: if a pure deterministic update F has identical
complete input/context at two calls, the output is equal. Cache key
must include model/edge identity, field, target syndrome, ordered
incoming extrinsic values, prior as used, operator/version, schedule
boundary, rounding/cap/normalization and old outgoing value if damped.
Compare full tuples, not hash or signs alone. A raw input of 4 with
half damping gives 2 from old=0, but 3 from old=2. Equal signs (1,2)
and (1,3) have unequal outgoing min-sum. No global dark absorption.
Observe complete round state (including ordering/residual metadata
when relevant); repeated exact state under unchanged transition implies
a cycle, not necessarily a fixed point. The bounded map 0→1→0 is an
independent witness. Keep fixed-point and cycle diagnostics separate
from syndrome consistency, logical outcome and time/iteration budgets.

A second candidate is the layered invariant total=prior+sum(c2v).
Incremental total += new-old is exact only in declared arithmetic
without overflow or nonlinear clipping of intermediate total; compare
full recomputation at every check boundary. Stable two-minimum exclusion
and residue convolution are arithmetic candidates, not proven native
speedups. Require identical normalized messages, hard candidates,
dispositions and stop iteration for full recompute vs reuse under the
same schedule. Count dependency comparisons, cache hits/misses,
invalidations, skipped work, trace overhead, preparation and memory.
Keep a fully unskipped path. Do not turn on a cache because an advisory
receipt says safe_to_skip.

The supplied preprint *Invariant Structure in Deterministic Decoder
Transformation Pipelines*, DOI 10.22541/au.177402835.57989995/v1,
is a separate mathematical motivation; the clip/damp/dark/ternary
pipeline is not automatically equivalent to GF(3) message passing.

## 5. Independent qualification

Source: simulate_frame_error_rate 2293–2356. Its docstring defines
failure by non-stabilizer residual; actual code checks only residual
syndrome. An undetected nontrivial logical therefore does not count
as failure in that metric. QADA-400 dec/evaluator.py correctly keeps
three outcomes; preserve it, plus the exact small-code oracle and
all frozen native radius-one and binary comparators. For a two-site
code with stabilizer ZI, residual IZ has zero syndrome but is outside
the stabilizer span. Never report donor residual-syndrome rate as
logical FER. For refusal, no correction payload; classify as unresolved,
not success by default. Report logical failure, unresolved and
success over all frames plus coverage; conditional rates labelled.

Donor v166 replay/optimization/benchmark modules supply contracts
and declared transcript metadata, not executing evidence. Before
QADA-401 freeze separate protocol, code matrices, priors/noise, seeds,
iteration caps, schedule, tie/rounding rules and independent comparison
criteria. Required reference path is plain Python stdlib, native path
Ada under dec/, separate evaluator never passes truth to decoder.
Compare actual intermediate messages and final outputs, not just hash
agreement; retain bytes or canonical reproducible transcripts, exact
source/toolchain and binary hashes. Include all exact small-code
syndromes, contradictory redundant checks, zero/degree-one, ties,
overflow, cycles, stabilizer and logical aliases, malformed inputs.
Use larger admitted sparse CSS families with graph/code-level holdouts;
no optimization tuning on held-out outcomes. Measure actual edge
updates, residue combinations, comparisons, iterations, prepare and
steady-state timings, process RSS and trace costs; matched alternating
runs. No universal proof or physical error threshold. Formal proof
of arithmetic contracts is separate from whole-decoder behavior.

### Readiness disposition

All five excavation lanes reviewed; source provenance and exact
small arithmetic controls are independently auditable. QADA-401
implementation, native compilation, actual message-trace parity,
integrated logical-outcome and timing experiments, formal proof and
performance promotion remain pending. QADA-402 joint priors and OSD,
QADA-403 repeated measurement, QADA-404 geometry, QADA-405 adaptive
persistence and QADA-406 promotion remain separate. Prior QADA-104/307
negative results retained. No donor code copied or executed.

## Reproduce

From QEC-ADA root, with the already pinned local QEC checkout:

~~~sh
uv run --no-project python scripts/qada_mine401.py dossier | python3 -m json.tool
uv run --no-project python scripts/qada_mine401.py controls
uv run --no-project python -m unittest discover -s tests -p test_qada_mine401.py -v
(
    set -euo pipefail
    set -o noclobber
    OUT="$(mktemp -d "$HOME/QEC-ADA-MINE-002-XXXXXX")"
    uv run --no-project python scripts/qada_mine401.py audit --donor ~/QEC > "$OUT/audit.json"
    uv run --no-project python scripts/qada_mine401.py verify --donor ~/QEC "$OUT/audit.json"
    cd "$OUT"
    sha256sum audit.json > SHA256SUMS
    sha256sum -c SHA256SUMS
    echo "$OUT"
)
~~~

The supplement audit preserves the original MINE-001 tool and data
and independently rechecks the complete inventory and combined anchors.
Receipt does not authenticate scientific prose or assert formal proof.
Run in an owner-controlled checkout with no concurrent mutation.
