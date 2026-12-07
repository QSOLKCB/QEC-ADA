# QADA-401 — THE BELIEF PROPAGATION ENGINE

Frozen public protocol before implementation. Baseline f0546e698dad5d4f0f5e563a063a61c0a3ab69a2;
tree b6ef168d33e467addba85c2d4c5740c1261bf5fc. Owner-reported MINE-002 receipt
44fe4c56d8d5cc86be8917a83630ff604040277458d09b12fff04ef59d2fa61f.
No blinded or timestamped registration claim. Preserve existing sources.

Use CSS codes only (mixed stabilizer rows explicitly CODE_REFUSED).
Correction coordinates X then Z; linear checks (-row_Z,row_X) mod p,
target negative measured syndrome. Independent component priors, no joint
Pauli inference. Fixed flooding; normalized integer relative costs,
lowest-symbol tie, prior 0..31, per-message normalized cap 63. Singleton
unreachable residues saturate to 63; zero checks with nonzero target never
accept. No damping, OSD, layered schedule or persistence in this phase.
Initial state uses prior v2c and zero c2v; test hard decision at round 0
and after each completed flooding round, stop at exact syndrome match or
iteration cap. No correction on refusal. Fixed point/cycles observational.
Graph limits 256 component variables, 128 checks, 2048 edges, 32 rounds.
Native sparse adjacency, prefix/suffix min-plus convolution; independent
reference computes direct excluded-neighbor residue DP per edge. Compare
all messages in canonical edge order, posterior hard symbols and stop.
Experimental reuse only within one immutable request, exact full check
input tuple equality, no hash-only key; no cache across requests.

Frozen cohort: css4, steane7, css3-4 (HX=1111, HZ=1212),
GF(3) toric 2x2/3x3/6x6, GF(2) toric 4x4/8x8.
Small three codes: all syndrome vectors and all planted errors for
logical evaluation. Large five: identity, all single-site errors plus
32 deterministic higher-weight errors (SHA-256 seed qada401-frozen-v1,
support 2..4; collisions retained) and one contradictory redundant
syndrome. Native/reference/reuse executed on distinct syndrome targets,
same 12 rounds and symmetric component prior [0,6,...].
Radius-one baseline on same errors, exact small when in QADA-400 bounds.
All truth evaluator-only; compare counts success, logical failure,
unresolved, coverage and paired transitions. No tuning on cohorts.
Separate one-off native subprocess timing and process RSS from operation
counts; alternate native/reuse order by model index. Report full
trace digests only after exact byte comparison. Descriptive fixed
cohort, no population or speed superiority claim; no formal proof claim.
Qualification requires exact traces and valid correction syndrome,
not reduced logical failures or fewer operations. No automatic promotion,
merge, tag or release. Preserve negative QADA-104/307 findings.
