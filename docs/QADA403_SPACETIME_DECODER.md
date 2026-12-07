# QADA-403 — THE SPACETIME DECODER

Phase 1J, v3.4.0 candidate. [Frozen protocol](../research/QADA403_PROTOCOL.md).

The model starts at ideal syndrome zero. At each measurement round a
Pauli increment may arrive, followed by an additive measurement offset.
The final measurement is perfect and observes the same data state as
the last noisy measurement; no extra terminal data faults occur.

    d_t = y_t - y_(t-1) = S(e_t) + eta_t - eta_(t-1)
    d_(T+1) = b - y_T = -eta_T

All operations are over GF(p), including subtraction for qutrits.
The detector graph has T*(n+m) variables and (T+1)*m checks.
Data variables hold full Pauli states; measurement variables are
scalar offsets embedded in the existing joint engine with an unused
spectator coordinate. No spectator may enter a selected history.

dec/spacetime.py constructs the graph, offers all feasible round hard
states and optionally searches all single-event histories plus a bounded
affine lane. It verifies every selected history by direct cumulative
syndrome reconstruction. Costs are 6 per nonidentity data event and
3 per nonzero readout event. Equal-best histories in different
cumulative stabilizer cosets refuse; multiple time histories in the
same coset need not imply logical ambiguity. The returned correction
is the negative sum of inferred data increments, never the readout
offset. No global optimum claimed for bounded search.

dec/spacetime_eval.py independently simulates physical histories, holds
planted truth away from decoder inputs, enumerates tiny histories
and classifies residuals. The exact tiny census counts multiplicities.
Noisy-only and perfect-terminal-only QADA-402 comparators receive only
their respective measurement. A noisy-only correction inconsistent
with the true terminal is counted as unresolved; raw disposition is
retained in the transcript. Terminal-only has the same perfect
boundary as the temporal policy, so the comparison tests whether
history contributes beyond that boundary.

~~~python
from dec.interface import Code
from dec.spacetime import Observation, Decoder
code = Code("example", 3, 1, ((0,1),))
obs = Observation(((1,), (0,)), (0,))
result, detail = Decoder(code).decode(obs, backend="native")
print(result.record())
~~~

The native computation uses unchanged qec_joint_cli and qec_joint_batch.
Qualification compares every byte of Python batch C and Bun batch D
against the frozen scalar reference, then independently audits history
search and logical outcomes. No automatic tooling or decoder promotion.

## Local qualification (Linux)

~~~sh
bun --version
gprbuild -p -f -P qec_ada.gpr qec_joint_cli.adb -cargs:Ada -O2 -gnata
gprbuild -p -f -P qec_opt.gpr qec_joint_batch.adb -cargs:Ada -O2 -gnata
uv run --no-project python -m unittest discover -s tests -p test_qada403.py -v
(
    set -euo pipefail
    OUT="$(mktemp -d "$HOME/QEC-ADA-QADA403-XXXXXX")"
    uv run --no-project python scripts/qada403_qualify.py create "$OUT/receipt.json"
    uv run --no-project python scripts/qada403_qualify.py verify "$OUT/receipt.json"
    cd "$OUT"
    sha256sum receipt.json > SHA256SUMS
    sha256sum -c SHA256SUMS
    echo "$OUT"
)
~~~

The native engine is reused, not a new native circuit-level decoder.
The bounded Python graph/search stage is not a SPARK proof. T <= 3,
128 variables/checks and 2048 edges maximum; six fixed BP rounds.
No online correction, missing terminal boundary, leakage, circuit
faults, correlated spatial noise, or threshold claims. Uniform tiny
census and fixed larger cohorts are descriptive, not IID physical
failure estimates. Timing includes subprocess and verification overhead.

The audit separately counts unique last-noisy targets and physical history
multiplicities whose offered correction fails the perfect-terminal gate.
The single-event proposal inventory is exhaustively checked on the tiny
models, including readout-only and syndrome-invisible Pauli events.
