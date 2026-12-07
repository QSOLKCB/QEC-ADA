# v3.0.0 candidate — THE PERSISTENCE ENGINE

Owner release decision pending. This is an implementation and audit
checklist, not a tag or evidence of a completed release. The frozen
[qualification protocol](../research/QADA307_PROTOCOL.md) and
[fixture](../fixtures/qada307_protocol.json) precede implementation.

## Hypothesis disposition before final qualification

| Milestone | Status | Scope |
| --- | --- | --- |
| QADA-300 recurrence | EXPERIMENTAL | Exact bounded null computations; no QADA-306 ranking gain |
| QADA-301 compensator | QUALIFIED | Declared finite GF(3) projector identities and partitions, not physical coupling |
| QADA-302 Dirac bridge | QUALIFIED | Declared finite-field compression identity, not physical Dirac operator |
| QADA-303 archive | QUALIFIED | Bounded local replay and refusal tests, not authenticated trust ledger |
| QADA-304 inference | EXPERIMENTAL | Known-family HMM score improvement; unseen rejection NEGATIVE |
| QADA-305 refinement | EXPERIMENTAL | Reduced objective work on declared cohort; off-model convergence retained |
| QADA-306 adaptive ranking | EXPERIMENTAL | Native primitive parity/proof; HMM/Markov work advantage NEGATIVE on owner cohort |
| QADA-307 raw work | EXPERIMENTAL | Receipt determines bounded work gate only |
| Timing superiority | EXPERIMENTAL | No automatic promotion |
| Production adaptive correction | DEFERRED | No release authority |
| Generation IV | DEFERRED | Conventional decoder independent of persistence |

The qualified rows concern the specific bounded prior executed controls,
not hypothesis superiority. Preserve QADA-104/204 negative findings,
all prior receipts and the v1.0.0/v2.0.0 source and tags. INV-TOMO-003
structural companion evidence is bounded to the GF(3)/GF(81) domains
and QADA-306 commuting/noncommuting controls; no new observation
information from deterministic recoding. Do not generalize to physical QEC.

## Reproduce

~~~sh
gprbuild -p -f -P qec_ada.gpr qec_adaptive_cli.adb qec_resilient_cli.adb -cargs:Ada -O2 -gnata
uv run --no-project python -m unittest discover -s tests -p test_qada307.py -v
OUT="$(mktemp -d /tmp/qada307.XXXXXX)"
uv run --no-project python scripts/qada307_qualify.py create "$OUT/receipt.json"
uv run --no-project python scripts/qada307_qualify.py verify "$OUT/receipt.json"
sha256sum "$OUT/receipt.json"
~~~

Separate proof: gnatprove -P spark/qec_adaptive.gpr -u
qec_adaptive_gate.adb --mode=all --level=2 --report=all
--checks-as-errors=on --warnings=error --output=oneline -f.
Scope is executing GF(3) repair and equality/legacy eligibility only.
Not a proof of oracle, statistical inference, storage or integrated
fault tolerance. Preserve exact proof report and binary/source hashes.
Receipt does not claim proof execution. No new donor code copied.

## Owner release gate

Require exact reviewed tree, complete correctness/proof CI, local native
build and no skipped QADA-307 native test, verified semantic receipt,
zero incorrect accepts across all policies, and explicit work gate
disposition. Negative work result is publishable as unpromoted research.
Timing data and amortization estimates descriptive; no end-to-end speed
claim. Retain archive refusal/alias/poisoning controls, full transcripts,
paired uncertainty and resource evidence. Preserve receipt bytes and
binary identities at original revision. Only owner may tag/release
v3.0.0 after reviewing post-merge CI and local evidence. Generation IV
opens only after that decision; no implementation here.
