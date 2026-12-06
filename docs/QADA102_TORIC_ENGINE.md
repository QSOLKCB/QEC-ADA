# QADA-102 — The Toric Engine

Native GF(3) radius-one decoder released in [v1.0.0 — The Verified Quantum Kernel](https://github.com/QSOLKCB/QEC-ADA/releases/tag/v1.0.0), separate from the earlier fixed and configurable decoders.
QADA-101 algebra is reused. Source pins and attribution remain in
[the QADA-101 manifest](../fixtures/qada101_sources.json); no new donor
code or data is imported.

## Mathematical contract

For periodic rectangular dimensions 2–6 on each axis, the native
constructor implements HX=[x-1,y-1] and HZ=[1-y^-1,x^-1-1] using
the pinned Laurent column convention. Cell-major order, lexicographic
(x,y), species 0 then 1. Both matrices retain all LX*LY rows including
one dependent row each; ranks must equal LX*LY-1 and HX HZ^T must vanish.
Logical dimension n-rank(HX)-rank(HZ)=2.

The constructor scatters each source column at cell (i,j) to row cell
(i+dx,j+dy), with periodic wrapping. The inverse Laurent terms in HZ
therefore use negative **row** offsets; the equivalent row-gather
implementation uses positive **column** offsets. Reversing those column
offsets changes HZ when either axis exceeds 2 and violates CSS commutation.
A directional negative control covers rectangular and square periods.

Full redundant syndrome (HX*z, -HZ*x), length n=2*LX*LY, not an
independent-generator coordinate or exponential integer key. The decoder
receives only syndrome and immutable prepared model. The private indefinite
Ada type requires initialization with Prepare or an existing prepared value;
a bare declaration is rejected at compile time. Positive and negative
compiler probes guard this boundary. Enumeration order:
identity, sites ascending, x then z in 0..2 skipping (0,0). Return the
additive inverse of the first representative only if all candidates with
that syndrome are stabilizer-equivalent. Non-equivalent collisions mark
the key AMBIGUOUS, including on the 2×2 control. Unrepresented syndromes
return NO_REPRESENTATIVE. FOUND is not a general recovery guarantee.

The table stores 1+8n active candidate records, with full syndrome
vectors and canonical-first/ambiguity flags; duplicates remain available
for one-site contribution lookup. Fixed capacity 577 candidates and
72 trits per slot. Lookup scans candidates, not 3^rank possible syndromes.
This is sparse in syndrome-space, not a linear-memory claim (keys grow
with n and the record reserves maximum capacity). OPT adds occupied-site
contributions; scalar independently recomputes all check/site products.
Preparation validates each contribution against scalar. No global cache.

Residual classification is separate: nonzero syndrome means
DETECTED_UNRESOLVED; otherwise exact X membership in HX and Z membership
in HZ distinguishes stabilizer-equivalent success from nontrivial logical
residual. Global Pauli phase omitted.

## Reproduce

```sh
gprbuild -p -P qec_ada.gpr
./build/bin/qec_toric_cli inspect 3 3
./build/bin/qec_toric_cli syndrome 3 3 opt 100000000000000000 000000000000000000
./build/bin/qec_toric_cli lookup 3 3 000000000000000000
./build/bin/qec_toric_cli classify 3 3 000000000000000000 000000000000000000
uv run --no-project python -m unittest discover -s tests -p test_qada102.py -v
```

Valid lookup outcomes use exit zero (including AMBIGUOUS and
NO_REPRESENTATIVE); only FOUND emits correction vectors. Malformed
commands fail with nonzero exit and nonempty stderr, no partial stdout.
Malformed command arity is rejected before model preparation; the missing
classify vector has a separate actionable-diagnostic regression.
Inspect reports full check matrices, ranks, candidate and distinct/ambiguous
key counts. Tests reuse the pinned data-only Laurent oracle, independently
classify collisions, exercise all 144 nonidentity single-site errors plus
identity on 3×3, all represented 2×2 keys, an inconsistent syndrome,
scalar/OPT comparisons, and stabilizer/logical/unresolved residuals.

Status: merged via PR #13 and released in v1.0.0. The release records
executed native and independent conformance evidence, including the 144
nonidentity single-site errors on 3×3. [QADA-103](QADA103_PROOF_DISCIPLINE.md)
documents separately discharged production primitive obligations; it is
not a formal proof of the whole decoder. [QADA-106](QADA106_PERFORMANCE_OBSERVATORY.md)
records scoped matched syndrome measurements. No general decoding,
hardware or threshold claim.
