# INV-TOMO-002 — The Kernel Intersection: frozen protocol

Freeze before executing the new native implementation. Prior exploratory
enumeration already identified the candidate; exhaustive testing is
verification, not a blind discovery claim. The fixed field polynomial
is x^4+x+2 over GF(3); label a_i is the base-three expansion of i.
Verify field irreducibility independently (all 80 nonzero elements
have inverses; also polynomial divisibility by every monic degree 1/2).
All 6561 field products compare with an independent polynomial oracle.

Compare scalar sum, original positional and bucket signatures, their
nine-row reduced stack, and S0/S1/S2 over GF(81). Keep the omitted fifth
bucket recoverable by S0 minus the other four buckets. Compute actual
GF(3) ranks and nullities. Exhaustively enumerate identity, all 128
single, 8064 paired and 333312 triple perturbations. Record detection,
collision histograms, unique localization and concrete invisible
witnesses for each method; reject any quadratic collision on weight <=2.
Higher-weight aliases are mandatory negative controls. In particular
enumerate triples mapping to weight<=2 candidates, not just zero.
A lookup can report NONE, UNIQUE or AMBIGUOUS only relative to a
declared bounded catalog; even a unique candidate is not recovery
authority. A zero signature does not establish correctness.

For the cost comparison generate 1024 identical dense/mixed-sparsity
64-trit inputs using SHA-256 seed inv-tomo002-cost-v1; run all five
methods in five cyclic and five reversed rotations. Check every
output against the oracle before retaining elapsed process time
(includes startup, input/output and native setup). Record raw samples,
median, theoretical packed width, actual catalog entry counts and
serialized bytes, observed Python construction and lookup times and
full-candidate comparison cost. Do not call these kernel-only speedups.
Timing observations separate from canonical semantic evidence.
Original QADA-202 files and receipts remain immutable; its 1200-trial
corpus is retrospective only. No decoder or trust-ledger changes.

Proof boundary: prove executing bounded scalar arithmetic and
base-three packing contracts in SPARK. Full field, rank, injectivity
and localization are independent exhaustive computational evidence
plus stated mathematical argument, not a general SPARK theorem.
