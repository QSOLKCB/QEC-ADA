# QADA-201 — The Self-Correcting Kernel (implementation candidate)

Classical computational fault research, not a quantum-hardware error
correction result. The native laboratory calls existing GF(3) Add and
Eliminate, SUM gate, cached/OPT and scalar toric syndrome, and Strowger
first-free selection. A synthetic serialized metadata lane completes
the 22-trit row. It does not modify actual persistent evidence or route
resources. Faults are injected into isolated result copies, not the native
instruction stream. The original input is the checkpoint.

[Preregistered protocol](../research/QADA201_PROTOCOL.md) and
[exact machine-readable protocol](../fixtures/qada201_protocol.json) were
committed before execution in d9253497404b64a526532fdee6c0fa6613df4a59.
The fixed domain is 2×2 toric, 16 input trits, five output lanes.
Eight frames per held-out trial, 12 classes of 100 trials; 396 exhaustive
single-result-trit corruptions across the declared nine input cases.
Stale/wrong-index substitutions can be ineffective; keep those trials.
Drop/duplicate represent lost/repeated nonzero additive updates to the
result field, not arbitrary instruction omission/reexecution.

The independent row-gather Python oracle calculates all 22 output trits
from the original input. Initial and retry native outputs must agree
before controlled injection. Weak per-lane GF(3) checksum residuals
are compared with complete exact equality. Cancellation is deliberately
included. A diagnosis can prioritize lane inspection but never grant
admission. Full comparison always visits all five lanes. Exact permutation
statistics and transition-conditioned spectral sensitivity are bounded
to eight symbols. These are independent finite analogues of Marc
Brendecke's diagnostic ideas, not donor code or a reproduction of his
reported tests. Ranking is exploratory, not a significance decision.

The executing SPARK gate maps VALID to VERIFIED or SUSPECT, SUSPECT to
RECOVERING or REFUSED, RECOVERING to VERIFIED or REFUSED; terminals are
absorbing. A separate Publish predicate requires VERIFIED and full
equality. The caller executes at most one retry from an intact input
checkpoint. Persistent errors and invalid checkpoints are expected
refusals. The Python oracle, checkpoint integrity assumptions and
orchestration are not proved by the gate's contracts. This is not a proof
of durable atomicity, general logical-coset correction or arbitrary
fault tolerance. No decoder state or QADA-105 ledger is modified.

## Reproduce

From a clean committed checkout with GNAT/GPRbuild and Python:

```sh
gprbuild -p -P qec_ada.gpr qec_fault_lab.adb -cargs:Ada -O2
uv run --no-project python -m unittest discover -s tests -p test_qada201.py -v
out="$(mktemp -d)"
uv run --no-project python scripts/qada201_fault_lab.py create "$out/receipt.json" --observations "$out/observations.json"
uv run --no-project python scripts/qada201_fault_lab.py verify "$out/receipt.json"
sha256sum "$out/"*.json
```

For scoped proof (GNATprove 16.1.0):
```sh
gnatprove -P spark/qec_recovery.gpr -u qec_recovery_gate.adb --mode=all --level=2 --report=all --checks-as-errors=on --warnings=error --output=oneline -f
```

The receipt contains exact source/tree and binary hashes, source hashes,
all trial identities, inputs, observed/retry results, weak residual streams
(lane and frame order specified by protocol), statistical counts, lane
inspection order, state transitions and outcome counts. Replay reexecutes
native evaluation and compares canonical receipt bytes, not just hashes.
Raw observational timings are separate and not authenticated by replay.
Fixed scan and diagnostic-plus-scan times are measured sequentially and
include Python overhead; they are not balanced A/B kernel benchmarks.
Native timing includes process startup and I/O. No throughput or speedup
claim follows from fewer comparisons to the first mismatch.

## LEAN-SPARK-001

The gate is an independently authored bounded transition contract inspired
by Store.lean and StoreProgress.lean, pinned in the QADA-200 inventory.
Their abstract progress, rejection atomicity and lineage remain Lean
reference statements; no donor proof execution or formal refinement
claimed. The new gate contracts are separate from those statements.
The actual proof run, not the presence of contracts, determines proof
status. No donor source copied or executed.

## Results

Candidate: consult exact-head CI receipts, proof reports and test logs.
No measurements or discharged proof counts are asserted here before execution.
A negative primary diagnostic result does not justify changing the protocol.
