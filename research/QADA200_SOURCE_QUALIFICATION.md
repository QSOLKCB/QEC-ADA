# QADA-200 source qualification — LEAN-SPARK-001

## Identity and rights

Marc Brendecke, ORCID 0009-0009-4034-598X, Quantum Sphaera Companion,
concept DOI 10.5281/zenodo.19210728. Reference A:
Moriarty1982/QuantumSphere-Unfold commit
778501890cd10d768f021b47d0d9f9559d78c3df, tree
65b61dec290862736be90ecfc32b82e4af9499d1. Reference B:
Moriarty1982/qam-framework-interface commit
78e00951c66364e58481fa51c5721f48a1e2fbd9, tree
ab12bd9c6cac89bf502691167a4c2d3a18bc4566.

Selected raw source bytes were fetched for inspection from these exact
commits; 33 paths (28 A, 5 B) with Git blob and SHA-256 identities are
recorded in fixtures/qada200_sources.json. No source bodies are vendored.
A's citation metadata declares CC BY 4.0; B requests agreement on software
licensing and attribution. Reuse and reference execution remain deferred
until separately approved. The independent adapter is MPL-2.0.

## Formal inventory

formal/registry.json enumerates 251 named theorem/lemma declarations across
all 16 substantive modules using a static declaration scan, with source
line anchors, namespace identifiers, imports and module-level assumptions.
This is not a Lean parser, exhaustive axiom audit or proof run. Individual
premise/quantifier mapping and exact refinement remain OPEN. Toolchain
metadata pins leanprover/lean4:v4.35.0 and Mathlib revision
56a005855ea17e0b0958f73ec801ae140b0a1679 (v4.35.0). Other dependencies
are bound by the original lake-manifest.json hash. No Lean, Mathlib or
donor tool installed or executed here. Keep all original mathematics at
its source, including the six partial modules and Entropy.

## Concept decisions

| Concept | Disposition | Evidence or boundary |
| --- | --- | --- |
| Read-only typed context and structural checks | EXPERIMENTAL | Independent local schema, synthetic controls; donor wire parity not established |
| Explicit guard and residual preservation | EXPERIMENTAL | Independent ordered-argument checks and truth table |
| QAM equivalence/admissibility axioms | CONDITIONAL | QAM.lean, Models.lean and Route.lean; no physical model selected |
| Integer quaternion/octonion and signed masks | DEFERRED to 202 | Dixon.lean and k71 storage note |
| Two-clock indexing | DEFERRED to 203 | k71 identifies H_0(k)=k+1, H_mask(k)=2^k, reserved zero and inverse back; exact update order/clock schedule still requires primary-definition audit |
| Zero-divisor compatibility | OPEN | Annihilation does not establish resource compatibility |
| Cryptanalysis diagnostics | DEFERRED to 201 | tools/krypto/README.md and METHODEN.md; diagnostic only, null models and search corrections |
| General real analysis | LEAN_ONLY or partial planned | Retain abstract statements; no numerical refinement claim |
| Donor code reuse and execution | BLOCKED | Owner approval and software rights unresolved |

HS(0) through HS(6) are seven indexed stages, six increments; C_n=2^n,
selector count 2^(C_n), HS(6) has 64 channels, not arbitrary coefficients
compressed into 64 bits. The Dixon tensor product is not the sixth
Cayley–Dickson algebra. These are source-inspected distinctions, not a
new physical theorem. The primary atlas was also inspected directly at snapshot A, file
sources/research/parts/v470/32_atlas_and_op_promotion.tex, lines 2355–2430:
its two-clock definition explicitly separates carrier cardinality and mask
cardinality and denies a 2^64-dimensional Dixon interpretation. The exact
update scheduling is still open. The atlas, k71 executable and additional
crypto modules are not part of the selected 33-file manifest; do not claim
independent byte qualification of those files. No donor test counts are claimed as executed:
the handoff reports 47 interface tests, the crypto README reports k419
and k235 controls. The latter are future approved reference runs.

Independent local controls are deliberately synthetic, not copied donor
fixtures. Exact native proofs, mathematical refinement and donor execution
are not claimed. QADA-201 may build on this experimental boundary without
promoting it to decoder authority. Before claiming a complete formal port,
audit exact premises per theorem and independently execute approved proof
lanes. Review rights, exact clock convention and annihilation/resource
mapping with Marc.
