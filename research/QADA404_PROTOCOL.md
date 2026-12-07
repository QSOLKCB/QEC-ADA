# QADA-404 — THE CORRELATION ENGINE

v3.5.0 candidate. Protocol frozen before implementation, not blinded.
Baseline 914fddec60edb6d4d583245e9166b5a25c0c6cfc, tree 8ea93f0aa51cfe21ed7ede3ec5311dfb96e97e9b. Owner QADA-403 receipt and result in fixture.
Pinned QEC and INVARIANT sources are static research references, not
executed dependencies or transferred proofs.

Retain QADA-403 perfect initial/terminal phenomenological model, two
noisy rounds. Geometry is an explicit disjoint set of adjacent site
pairs, not inferred from planted faults. Toric pairs are the two
oriented edges at each vertex (same origin). Chain pairs are consecutive
sites (0,1),(2,3), etc. Fixed5 uses a declared synthetic ring embedding
with the same consecutive pairs; no claim of physical layout. Tiny
controls use two sites with one pair. Pair blocks do not overlap.
Scramble by cyclically permuting the second endpoint among pairs;
one-pair controls have identical scramble, flagged as such.

Independent history cost: 6 per nonidentity Pauli event, 3 per nonzero
readout event. Geometry cost discounts 5 when both sites of a declared
pair have the SAME nonzero Pauli state in the same round (7 instead of
12); scrambled uses the same rule on scrambled pairs. This is a
synthetic bounded cost model (can define block weights 2^-cost), not
a calibrated channel or circuit-level noise. Other pairs and times
do not get discounts. Geometry affects candidate scoring only, not BP
messages. Shared candidate pool: all feasible QADA-403 OSD proposals
plus zero, single-site and equal-state two-distinct-site events at one
round (ALL site pairs, not just geometry), derive readout offsets
uniquely from observation and candidate cumulative syndrome; require
terminal match. All policies rank exactly the same pool, then refuse
equal-best inequivalent cumulative stabilizer cosets. Full history
reconstruction and independent cost verification. No global optimality
claim. Terminal-only and unchanged spacetime OSD are comparators.
Full native reference parity via existing Python/Bun batch modes.

Two tiny controls: exhaustive 1024/59049 physical histories with
multiplicities, exact weighted geometry oracle. Development toric
GF2/GF3; heldout chain GF2/GF3 and mixed fixed5 are different code
families, toric33 separately labelled heldout size (not new family).
48 deterministic histories per non-tiny model, six each of clean,
single, adjacent pair, nonmatched pair, pair+readout, separate-round
pair, readout-only, pair+extra independent data event. SHA256 seed,
same observations across policies, no fitting or tuning on any cohort.
All group labels frozen; no claim of blinded external validation.
For tiny oracle uniform history census, not draws from the cost prior.

INVARIANT-inspired finite controls: detector/terminal equality does
not determine logical coset; same net error need not determine
geometry cost; exact pair block cost invariant under endpoint swap,
not under changing geometry. Compare full equality, retain witnesses
and distinguish finite checks from formal proof. Report candidate
counts, exact cost/ambiguity gaps, paired outcomes by model and fault
class, development vs heldout separately, work and descriptive timing.
No promotion without later qualification; no threshold or hardware
claim, no automatic merge/tag/release.
