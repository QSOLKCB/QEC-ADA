# QADA-400 — THE DECODER INTERFACE

Baseline v3.0.0: 8aa48f823e0f17e09e420c822f228213495bc657. New implementations live in dec/; keep
decode/, codes/ and earlier experiments intact. Protocol committed
before implementation, public deterministic design, not blinded.

Pauli coordinates X then Z, field 2 or 3, ignoring global phase.
Syndrome row_X dot Z minus row_Z dot X mod p. Additive correction:
candidate syndrome must be the negative measured syndrome.
Immutable ordered code definition, validate symbols, dimensions,
commutation, rank and logical dimension. Redundancy allowed; native
configurable GF(3) requires independent rows and preserves whole-code
ambiguity refusal. Explicit FOUND, AMBIGUOUS, NO_REPRESENTATIVE,
CODE_REFUSED, UNRESOLVED; no placeholder correction on refusal.
FOUND means syndrome-consistent, not logical success. Decoder receives
only admitted model and syndrome. Evaluator alone sees planted error.

Bounded exact oracle enumerates all p^(2n) Pauli vectors only for GF(2)
n<=7 or GF(3) n<=5. Minimize joint support weight (not coset likelihood),
refuse inequivalent minimum-weight ties; lexicographic first within one
coset. Independent radius-one catalog uses identity then site, X, Z
ascending, refuses inequivalent collisions. Native fixed/configurable/
toric adapters exercise unchanged released lookup kernels, compare native
checks to model bytes, and preserve refusal. Binary CSS Phase 1I and
QADA-104 are frozen comparators; no new scalable BP in this milestone.
Evaluate true residual by independent exact stabilizer span and syndrome;
refusal is unresolved even if actual error is a stabilizer. No zero-
syndrome logical-success claim without evaluator truth.

Models: cyclic fixed5, same configurable definition, ambiguous two-site
GF(3) code, four-site CSS and Steane7 GF(2), toric 2x2, 2x3, 3x3.
Exhaustive small-code error evaluation for fixed5, css4, Steane7 for exact
and radius-one; frozen binary comparators on 64 deterministic errors
per binary model, separately reported. Toric all radius-one candidates
plus 64 deterministic higher-weight samples per model; exact oracle
unavailable at that size. Native parity on distinct requested syndromes
in matched cohort. Report logical, unresolved, coverage, observed time
and memory, not superiority. No persistence-assisted decoding, noisy
syndrome or hardware claim. Native build and conformance separate from
proof; no new proof claims. No merge/tag/release.
