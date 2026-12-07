# QADA-401 — THE BELIEF PROPAGATION ENGINE

Implementation candidate v3.2.0; [frozen protocol](../research/QADA401_PROTOCOL.md)
and [five excavations](../research/mine/QADA401_EXCAVATION.md).
All new decoder code lives in dec/. Existing QADA-400, MINE-001/002
and older source files are untouched.

`dec/bp.py` admits a QADA-400 Code, measured syndrome, optional normalized
integer component priors and iteration cap. Mixed stabilizer rows are
explicitly CODE_REFUSED. For each CSS row, check coefficients are
(-Z,X) mod p and target is -s, so output is an additive correction.
The conventional native engine is `dec/qec_bp_cli.adb`; its request
is a bounded linear parity graph, not standalone quantum admission.
The Python reference directly recomputes each excluded-neighbor
min-plus residue convolution. Native uses sparse check/variable
adjacency and prefix/suffix convolutions; no dense message matrix.
Costs normalize to min zero and cap 63, priors cap 31, integer
accumulators are wide enough for at most 128 incoming checks.
Degree-one unreachable values saturate to 63 (not infinite hard
constraints), final exact syndrome gate always required. Degree-zero
inconsistent and contradictory checks cannot return FOUND.

`reuse` compares full check incoming costs within a single immutable
request. No hash identity, persistence, damping or adaptive schedule.
Cache retains outgoing messages only if all incoming vectors equal.
Independent accounting reconstructs expected hits/misses and
residue-pair visits from full matched traces. Fixed points/cycles
are observational; only exact syndrome match or iteration cap stops
the decoder. FOUND is not logical success. No candidate payload on
refusal. No joint Pauli posterior, OSD, repeated measurement or
hardware claim.

~~~python
from dec.bp import decode
from dec.models import inventory
code = inventory()[3]
result, trace = decode(code, (0, 0), policy="native")
print(result.record())
~~~

~~~sh
gprbuild -p -f -P qec_ada.gpr qec_bp_cli.adb -cargs:Ada -O2 -gnata
uv run --no-project python -m unittest discover -s tests -p test_qada401.py -v
OUT="$(mktemp -d "$HOME/QEC-ADA-QADA401-XXXXXX")"
uv run --no-project python scripts/qada401_qualify.py create "$OUT/receipt.json"
uv run --no-project python scripts/qada401_qualify.py verify "$OUT/receipt.json"
~~~

Qualification compares exact full round trace bytes before hashing,
independent logical outcomes on common errors, frozen radius-one/exact
comparators and measured work. Native timing includes startup, graph
preparation, trace I/O and parsing; Python and aggregate child peak
RSS are descriptive, not per-kernel memory. Exact small-code enumeration
is the declared minimum-weight comparator, not maximum-likelihood.
The fixed census and deterministic sample are not population-level
inference. No formal proof or speedup/promotion asserted.

Native storage uses fixed-capacity sparse edge and adjacency arrays
(maximum 2,048 edges), not dynamic allocation proportional to the exact
instance size. This is a bounded scalable graph architecture; unrestricted
code size and measured memory scaling are not claimed.
