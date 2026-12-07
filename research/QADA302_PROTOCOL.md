# QADA-302 — The Dirac Bridge, protocol v1

H270 (2026-11-29) is a donor-reported exploration on a real/complex
16-dimensional carrier and an eight-component momentum symbol. Its stated
involution is minus L(e8)R(e8); its antisymmetric sector has dimension 14.
The author reports compression D=ALA, not restriction, and a rank-two
correction for momenta with directional components. The claimed spectral
offset identification fails; physical operator choice remains open.
See the [pinned H270 source inventory](../fixtures/qada302_sources.json).
The pinned CITATION.cff declares CC-BY-4.0 for the research record; this
is not a software reuse grant. Inventory admission is read-only metadata,
with software reuse explicitly unauthorized. Receipt generation checks the
complete inventory against independently inspected fixed identity fields
(commit/tree, path, Git blob, SHA-256, byte count, attribution and licence
status), including strict types and duplicate-key rejection. It does not
fetch or execute external source bytes during offline replay.
No donor code executed, copied or qualified for reuse. No physical
self-adjointness, Clifford, dispersion, spinor or spectral-offset claim here.

Independent model: over GF(3)^6 use the four QADA-301 involutions and five
fixed linear operators: identity, permutation swapping 0/2,1/3,4/5,
one-way transfer from coordinates 2/3 to 0/1, diagonal (1,0,1,0,2,0),
and identity plus the permutation. Column vectors; no physical momentum.
A+C=I gives AL²A=ALA LA+ALCLA; hence D²=AL²A−K, K=ALCLA.
Check sector preservation and scalar-square reduction only when L²=sI.
Enumerate all 729 vectors per case (20 cases), compare independent
coordinate oracle, exact rank/nullity, fiber partitions, alias witnesses,
cross-sector ranks and omitted-K witnesses. K=0 does not imply commutation:
one-way transfer has CLA nonzero but ALC zero in the kernel-sign model.
Rank-two K in the bridge-swap example is a model result, not a universal law.
Compare raw full, partial H (0,2,4), A, D, K, stacked D/K, A plus D/K,
and partial H plus separately observed D/K. Since D=DA and K=KA,
A plus D/K cannot split A fibers. Separate observation of full-state
features is not derivation from H alone. Counts are structural sparse
matvec operations, not benchmark timings.

GF(81) extension lane: use the existing INV-TOMO-002 modulus t^4+t+2,
packed base-three coefficients. C=diag(1,0), A=diag(0,1),
L=[[u,v],[v,u]], sweep all 6,561 ordered u,v; D restricted to A is u,
K is v², D² is u² and AL²A is u²+v². Compare independent shift/reduce
field multiplication on every pair; check every nonzero has an inverse.
The extension lane is two-dimensional, not an exhaustive six-coordinate
GF(81) sweep. At u=t (packed 3), v=1, enumerate all 6,561 two-coordinate
states and compare raw, A, D/K, A plus D/K and A plus independently
observed AL; latter contains a new measurement of the C coordinate.
Report class sizes, aliases and structural operation counts.

Protocol committed with implementation; not independent preregistration.
No decoder/recovery authority or new runtime dependency. Exact committed
source, manifest blob digest, directory-relative no-clobber publication,
semantic replay and explicit test/proof status follow QADA-301 discipline.
Historical environment remains descriptive, not authenticated.
