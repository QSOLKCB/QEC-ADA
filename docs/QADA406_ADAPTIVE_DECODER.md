# QADA-406 — THE ADAPTIVE QUANTUM DECODER

v4.0.0 release candidate; [frozen protocol](../research/QADA406_PROTOCOL.md)
and [QADA-405 owner results](../research/QADA405_OWNER_RESULTS.md).
The prior milestones remain source-pinned. This is a hybrid implementation:
Ada joint message arithmetic, Python graph, candidate and admission layers,
Bun optional batch orchestration. No claim of complete native SPARK decoder.

## Public entry point

~~~python
from dec.models import toric
from dec.geometry import Decoder as GeometryDecoder, consecutive
from dec.spacetime import Observation
from dec.adaptive import Decoder

code = toric(2, 2)
row = (0,) * len(code.rows)
decoder = Decoder(GeometryDecoder(code, consecutive(code)))
result, detail = decoder.decode(Observation((row, row), row))
print(result.record(), detail)
~~~

Default adaptive_exact validates the entire graph before choosing its
route. All-zero observations have a feasible zero history, included
in the frozen geometry event catalogue. Since pair blocks are disjoint,
each pair contributes 0,6,7,12; unpaired Pauli events cost 6 and readout
events cost 3. Every nonzero valid history has positive cost. Thus the
zero history is uniquely minimum, and the full geometry decoder returns
the identical zero correction. The shortcut skips factor execution and
candidate search, NOT model admission. A zero terminal alone is not
enough. An actual logical error can be invisible to all measurements:
returning identity is baseline-equivalent, not proof of successful recovery.

For nonzero observations adaptive_exact executes frozen geometry selection.
adaptive_consensus is experimental: require a supplied immutable history
archive and agreement of temporal OSD, geometry and guarded history in
the same logical coset. Preserve baseline refusal; refuse disagreement
or comparator refusal. Consensus can reduce coverage and logical failure
but cannot recover a frame the geometry baseline failed to recover.
No learned score grants correction authority. Runtime accepts an admitted
archive; qualification regenerates the exact owner-sealed training archive.
No online learning or cross-request reuse.

## Final qualification

Eight models, all 60,073 tiny histories, 288 fresh deterministic larger
histories, independent family/size holdouts, exact tiny weighted oracle,
spatial/temporal/geometry/history comparators and both adaptive policies.
Fresh seeds do not constitute blind external validation. Report paired
logical transitions and finite cohort counts rather than extrapolated
thresholds. Native batch Python C and Bun D must match full frozen scalar
reference bytes; independently reconstruct and score every candidate.
Three paired alternating one-shot timing trials over first eight physical
observation keys per model; include zero route, verify every output.
Time includes graph preparation, native process, pipe and search.
Skipped work refers to residue-pair visits and pool candidates in the
matched conventional trace, not a hardware throughput claim.
Peak RSS is process maximum, not aggregate memory. No automatic promotion.

## Scoped proof

The native cost probe exercises the actual SPARK Pair_Cost, Single_Cost
and Readout_Cost units. The independent Python discount formula checks
97 pair, 13 single and 5 readout cases. Separate GNATprove CI analyzes
only these scalar contracts and absence of runtime errors. The disjoint
block composition argument above is mathematical, not a machine-checked
refinement of Python. Neither BP, affine search, logical recovery,
archive ranking nor full decoder is formally proved. Correctness receipt
labels proof SEPARATE_CI_REQUIRED. No proof status inferred from compilation.

## Local validation and release gate

~~~sh
bun --version
uv run --no-project python scripts/qada_opt_workers.py
gprbuild -p -f -P qec_ada.gpr qec_joint_cli.adb -cargs:Ada -O2 -gnata
gprbuild -p -f -P qec_opt.gpr qec_joint_batch.adb -cargs:Ada -O2 -gnata
gprbuild -p -f -P qec_release.gpr -cargs:Ada -O2 -gnata
uv run --no-project python -m unittest discover -s tests -p test_qada406.py -v
(
    set -euo pipefail
    OUT="$(mktemp -d "$HOME/QEC-ADA-QADA406-XXXXXX")"
    uv run --no-project python scripts/qada406_qualify.py create "$OUT/receipt.json"
    uv run --no-project python scripts/qada406_qualify.py verify "$OUT/receipt.json"
    cd "$OUT"
    sha256sum receipt.json > SHA256SUMS
    sha256sum -c SHA256SUMS
    echo "$OUT"
)
~~~

With compatible GNATprove, separately run:
~~~sh
gnatprove -P spark/qec_history_cost.gpr -u qec_history_cost.adb \
    --mode=all --level=2 --report=all --checks-as-errors=on \
    --warnings=error --output=oneline -f
~~~

Release checklist: exact candidate/merged tree identity, all historical
correctness and new QADA-406 CI gates green, exact-tree scoped proof
report, owner local complete qualification with no skipped tests,
receipt and environment hashes preserved, numerical results reviewed
including all refusals and logical failures. Proof CI is separate
and can be dispatched against merged main if needed. Only the owner
decides whether to tag and publish v4.0.0. Correctness qualification
does not imply learned inference or performance promotion.

Timing totals and medians are checked against their recorded per-target
observations during replay. This ensures internal consistency, not authenticity
of the historical elapsed-time measurements. Route counts in select() describe
the factor evaluations needed by the policy, not new subprocess launches
when supplied an already evaluated trace; actual one-shot timings are separate.
