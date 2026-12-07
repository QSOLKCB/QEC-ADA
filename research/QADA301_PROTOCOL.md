# QADA-301 — The Compensator, protocol v1

## Research boundary
Read-only H388/H389 result notes at the pinned commit/tree in
[the source inventory](../fixtures/qada301_sources.json). H388 distinguishes
frame-swap J_B (reported positive sector dimension 8 on a real 16-space)
from the kernel-projector involution L8^-1 R8 (reported dimension 2).
H389 reports commuting left/right swaps and their product, with different
fixed-space dimensions and agreement on only a restricted set of named
readout states. Its field-operator choice remains unresolved. These are
donor-reported results, not independently reproduced donor calculations.
No donor code is copied or executed. The inventory records exact Git blobs
and SHA-256 of retrieved note bytes; it is not a licence grant.

## Independent bounded model
Use GF(3)^6, column vectors, standard bilinear dot product modulo 3.
This is a new model, not an embedding or port of the real donor operators.
Left J swaps the three adjacent pairs; kernel-sign K fixes the first
pair and negates the other four coordinates. Right R=JK=KJ. All three
are distinct involutions, with identity generating a Klein four group.
The independent oblique negative control acts as (x0+x1,-x1,x2,...,x5).
Construct C=2(I+J), A=2(I-J) modulo 3. Check J²=I, C²=C, A²=A,
CA=AC=0, C+A=I, rank sum 6 and exhaustive reconstruction. Do not apply
division by two in characteristic two. Complementarity does not imply
orthogonality: test the standard dot product using projected basis pairs.
Compare pairwise C action across all 729 inputs; agreement on one
subspace does not identify operators.

## Observation comparison
Full raw I; C alone; A alone; stacked [C;A]; partial H selecting
coordinates 0,2,4; invertible recoding (y0+y1,y1,y2) of Hx; and
stacked [HC;HA] as a **separately measured** observation design. The last
is not necessarily computable from Hx alone. Enumerate all 729 states,
compare exact fiber partitions, rank/nullity by elimination, sizes and
first alias witnesses; find a pair equal under H but differing under HC
where possible. Full stacked and invertibly recoded partitions must match
their respective raw baselines. Report structural matvec counts (output
coordinates, nonzero terms, coefficients equal to 2, row additions);
these are not timing or measured speedup. No extra independent information
is created by a deterministic transformation of already available data.
Independent direct coordinate formulas and expected ranks test all states.

Protocol and implementation committed together; not an independently
timestamped preregistration. No inference over physical systems, no
classification/decoder promotion. QADA-300 source and results are frozen.
Receipt uses the established QADA-300 provenance and publication discipline;
historical environment is descriptive, not authenticated. Exact Git checkout,
committed source bytes and local POSIX directory-relative operations, hard
links and directory fsync required. The manifest is read from the exact
commit blob and its digest checked before parsing. Publication is bound to
the opened directory inode, including if its pathname is renamed or replaced.
Independent partition tests compare every state and reject an equally ranked
but different observation map.
No formal proof or native execution claimed; QADA-306 is the native
promotion stage. QADA-302 remains separately gated.
