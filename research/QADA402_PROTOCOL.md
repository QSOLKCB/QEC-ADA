# QADA-402 — THE JOINT DECODER

Public deterministic protocol frozen before implementation, not blinded.
Baseline 20b25b176c8f718eeb37116198ccf5b8511138b4, tree 343df3a7ba4dd12a7ba4a022eef4fb34f2288252. Owner QADA-401 receipt and result
recorded in fixture. Read MINE-004/005/025/026/029/031 and the five
excavations; source-pinned QEC OSD is a conceptual comparator, not copied.

Joint min-sum factor messages over p^2 Pauli states, index p*x+z.
One variable per physical site, check contribution (-row_Z*x+row_X*z)
mod p; target -measured syndrome. Handles CSS and mixed commuting rows.
Prior is declared integer cost on correction symbols, 0..31, min zero;
frozen cohort uses 0 for identity, 6 for every nonidentity. This is a
quantized joint-support cost, not calibrated likelihood. Normalize and
saturate each message to 63. Fixed six flooding rounds plus initial
state, no early stop; retain all feasible hard decisions. Native prefix/
suffix residue convolution; independent Python excluded-edge reference.
Compare complete trace and independently check work. No adaptive reuse.

Search: collect feasible joint BP hard proposals, independently admitted
radius-one candidate, and reliability-ordered affine solutions. Final BP
beliefs give marginal coordinate gaps between best and next cost (ties
zero); sort by gap then coordinate index. GF(p) elimination pivots on
least reliable independent columns, nonpivot hard assignments, plus all
order 1/2 nonzero additive changes among first four free coordinates.
Inconsistent equations refuse. Deduplicate exact vectors; compare
original joint prior total (not posterior confidence), then canonical
lexicographic representative inside one stabilizer coset. Equal minimum
cost among inequivalent searched cosets => AMBIGUOUS, no correction.
No global optimum or degeneracy-weighted ML claim for bounded search.
Joint BP alone uses same ambiguity gate over feasible hard proposals.
Radius-one fallback participates in search; never bypass observed tie.
Independent exact weighted small oracle enumerates all Pauli vectors;
compare but do not silently substitute. Exact ties refuse across cosets.

Eight inherited QADA-401 CSS models plus fixed5 mixed code. Four small
models (css4, steane7, css3-4, fixed5): all syndrome vectors, all planted
errors (uniform census, not physical noise). Five large: identity,
16 single-site errors selected from ordered radius-one inventory using
evenly spaced indices floor(i*L/16), L excludes identity; 32 SHA-256
seeded higher-weight errors support 2..4 and one inconsistent target.
Same inputs all policies, no truth supplied to decoder. Split baseline
uses frozen native QADA-401 with 12 rounds and original 0/6 component
prior; mixed code refused. Record matched logical success/failure/
unresolved, coverage, paired transitions and work; retain toric22 and
Steane negative findings. Compare native/reference complete traces and
candidate feasibility, exact small cost/ambiguity agreement separately.
No promotion criterion based solely on coverage or timing. Report
descriptive timings incl subprocess/trace I/O; no threshold, hardware,
global proof or universal speed claim. No merge/tag/release.
