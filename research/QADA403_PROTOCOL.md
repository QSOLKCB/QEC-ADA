# QADA-403 — THE SPACETIME DECODER (Phase 1J)

Public frozen research protocol, not blinded. Baseline e51330c00b4814f33461e4c26c6f8213da9415fd
tree 6abf971e8f0df9abadd1d393b268e36cc51f942f. Owner QADA-OPT-001 receipt 8d8b916e819b5741fb75685bc2b83bbe80074ac362a960fff54331b130b384e7.
MINE-006/007/009/014 distinguish iteration histories from measurement
rounds; MINE-025/026/029 require joint Pauli priors and logical evaluation.
No donor spacetime implementation was established by the excavation.

Ideal initial state has syndrome zero. For t=1..T, data increments e_t
arrive before noisy measurement y_t=S(sum e)+eta_t over GF(p).
A perfect terminal measurement b=S(sum e) follows y_T with no further
data fault. Detector events d_t=y_t-y_(t-1), y_0=0, and d_(T+1)=b-y_T.
Hence d_t=S(e_t)+eta_t-eta_(t-1); final d_(T+1)=-eta_T.
Phenomenological data/readout noise only; no circuit faults or online
recovery; no perfect-boundary-free claim. Correction is negative total
inferred data increment. Measurement fault coordinates never become Pauli
correction coordinates.

One joint Pauli variable per data site/round, one scalar readout variable
per check/round; embed scalar z in a p^2-state factor with x spectator
penalty 16 (cost <=19), reject nonzero spectator in selected histories.
Fixed six-round native joint factor engine reused unchanged; normalized
costs cap63, data nonidentity cost6, readout nonzero cost3. Costs are
synthetic integer penalties, not calibrated physical likelihoods.
Bound T 1..3, graph <=128 variables/checks, <=2048 edges. Reject over-cap.
Spacetime BP offers each round hard state. Spacetime OSD additionally
offers all matching zero/one-event histories and reliability-ordered
GF(p) affine candidates (QADA-402 four free coordinates, order <=2),
excluding spectator coordinates. Score actual data/readout fault cost.
Equal best-cost searched histories in different cumulative stabilizer
cosets refuse; same coset can be canonicalized. Bound search can miss
better or tied histories. Verify reconstructed noisy and terminal
observations independently; no planted history at decoder input.

Tiny codes n=2, single ZZ check, binary/ternary T=2: enumerate all
4^4*2^2=1024 and 9^4*3^2=59049 fault histories, all observed keys.
Independent brute history oracle ranks by declared costs and cumulative
coset using explicit stabilizer span; not used by candidate. Larger
codes 48 deterministic cases each: index modulo 4 selects no faults,
one data fault, one readout fault, or mixed two data + two readout
faults; seed SHA-256 qada403-frozen-v1. Separate inconsistent terminal
control: tiny or toric with redundant rows as applicable; only assert
refusal when terminal is independently outside syndrome image. Also
test readout-only, cancelling data increments, GF(3) sign, ambiguous
temporal aliases, malformed histories and bounds. Fixed cohorts no
population inference. Compare last noisy-only QADA-402, perfect terminal
only QADA-402, spacetime BP and OSD, exact tiny oracle. Noisy-only
correction scored against true terminal: wrong syndrome unresolved,
not silently admitted. Record paired logical outcomes, cost/ambiguity
agreement, all refusals, missed global ambiguity, work and descriptive
time. Full native reference byte parity via Python batch C and Bun D
on matched bounded groups; original one-shot controls in tests.
No optimization or decoder promotion, no threshold/hardware/formal
proof claim. No automatic merge/tag/release.
