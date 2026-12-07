# QADA-402 — THE JOINT DECODER

v3.3.0 candidate. [Frozen protocol](../research/QADA402_PROTOCOL.md),
[amendment A](../research/QADA402_AMENDMENT_A.md),
[excavation](../research/mine/QADA401_EXCAVATION.md),
[owner QADA-401 evidence](../research/QADA401_OWNER_RESULTS.md).

The new native engine dec/qec_joint_cli.adb uses one local Pauli state
p*x+z, four states for GF(2), nine for GF(3). Each check projects the
state through its symplectic coefficients; prefix/suffix residue
convolution computes extrinsic costs. A joint prior is a full
nonseparable site-cost vector. Mixed commuting stabilizers are admitted
through QADA-400. The native CLI itself is a bounded linear factor
engine, not a standalone quantum code verifier.

The independent dec/joint.py reference uses excluded-edge residue
gathers. Both execute six fixed rounds by default, normalize and cap
messages, and retain all round hard decisions. The raw trace status
describes the final hard state only. The search layer in
dec/joint_search.py collects feasible proposals across rounds and,
for joint_osd, adds all feasible radius-one vectors (including ambiguous alternatives)
and reliability-
ordered affine candidates. The bounded order-2 lane varies up to four
free coordinates (at most 11 GF(2) or 33 GF(3) affine proposals).
Original joint prior scores decide among feasible vectors, not BP
confidence. Equivalent stabilizer cosets are deduplicated for ambiguity;
equal-best distinct cosets refuse. A bounded search can miss a globally
better or tied candidate. FOUND is syndrome consistency, not logical
success or maximum likelihood.

~~~python
from dec.joint_search import Decoder
from dec.models import fixed
result, detail = Decoder(fixed()).decode((0,0,0,0), policy="joint_osd")
print(result.record())
~~~

~~~sh
gprbuild -p -f -P qec_ada.gpr qec_joint_cli.adb qec_bp_cli.adb -cargs:Ada -O2 -gnata
uv run --no-project python -m unittest discover -s tests -p test_qada402.py -v
OUT="$(mktemp -d "$HOME/QEC-ADA-QADA402-XXXXXX")"
uv run --no-project python scripts/qada402_qualify.py create "$OUT/receipt.json"
uv run --no-project python scripts/qada402_qualify.py verify "$OUT/receipt.json"
~~~

Qualification compares native/reference full traces, actual candidates
with independent syndrome/cost/coset checks, and an exhaustive weighted
small-code comparator. Counts include missed global ambiguity and
unreached minima, not just acceptance. The frozen cohort uses symmetric
joint-support costs, not calibrated posterior probabilities, and
descriptive uniform census / deterministic samples. Split BP uses its
original component priors; this is a policy comparison, not an isolated
factor-graph ablation. Resource timing includes process startup and
trace I/O. No performance promotion, hardware, threshold or new proof
claim. QADA-403 repeated noisy syndrome is separate.

The paired logical-outcome reference is frozen split BP. Complete-state
recurrence is reported as a diagnostic only, not a termination or correction
rule. All bounded search candidates are generated regardless of recurrence.
