# QADA-206 — THE RESILIENT QUANTUM KERNEL

Generation II implementation candidate for v2.0.0. No release or general
quantum decoder claim. [Frozen protocol](../fixtures/qada206_protocol.json),
commit 25c2612a25ce772e22bc5a8a626155f118acf11a.

## Opt-in execution boundary

The native qec_resilient_cli evaluates a bounded 3x3 toric syndrome and
a projected Dixon product (18 syndrome trits followed by the first 46
product coefficients modulo three). The immutable 36-trit snapshot is
the two Pauli components; the two component vectors are also embedded
in separate Dixon halves. This is a classical computation on QEC data,
not a new logical decoder. The projection does not verify the discarded
18 Dixon coefficients, nor claim arbitrary full-product recovery.

A trusted independent row-gather/recursive oracle supplies the expected
64-trit projection; a separate copy of the snapshot is the recovery
checkpoint. The native program is an opt-in laboratory, not a hostile
client admission service: the supplied oracle, snapshot and guard bit
are trusted harness inputs. Candidate observation uses scalar, reduced
combined and quadratic signatures. It then checks full output,
adaptive coefficient codec roundtrip, packed trits and full temporal
reconstruction. A synthetic result or verification-boundary fault can
trigger one scalar retry from the identical saved snapshot. A persistent
fault or damaged checkpoint must refuse. An inconsistent observation or
truncated codec is retried from the snapshot, not guessed from the
invalid record. The read-only QAM bridge supplies structural continue
or guard dispositions; open residuals remain recorded. This does not
prove QAM equivalence or grant authorization.

Before publication the existing Hilbert API validates, reserves and
releases a route, checks exact payload bytes and reconciles resources.
A blocked route or unresolved requested guard refuses publication. The
native gate requires exact verification, checkpoint equality, codec and
temporal consistency, successful route release and clear structural
guard. All 64 Boolean combinations are tested. No diagnostic alone can
satisfy admission. QADA-204's negative scheduling heuristic stays
isolated, not promoted. QADA-104 remains experimental.

## Qualification

100 cases per 12 classes (1200 total): clean, single, cancellation,
combined-kernel witness, quadratic-kernel witness, persistent corruption,
damaged checkpoint, truncated codec, inconsistent temporal observation,
blocked route, unresolved structural guard, stale previous output.
Output faults are injected after computation; input/verification faults
are synthetic controls. No arbitrary internal mutation, common-mode
oracle corruption, adversarial host or physical quantum noise coverage.
Record effective faults, missed diagnostic signatures, full check and
retry results, accepted/refused and exact output/path parity. The
independent full oracle is mandatory even if every signature agrees.
No wrong accepted result in the declared domain is the qualification
gate. An observed consistent temporal alias is not correction authority.

The Python stdlib harness executes the two native protected modes on
identical tapes, four alternating orders, including all refusal cases.
The scalar path uses the original toric and Dixon implementation; the
OPT path uses qualified sparse plans. Both retain the same diagnostics,
codec, temporal checks and route admission. Both also prepare the immutable
Dixon plan, even though the scalar path does not use it; this is a shared
setup cost, not an optimized minimal scalar executable. Native jobs are
sequential; contention is qualified by the unchanged QADA-203/204 tests,
while duplicate journal commits are exercised concurrently here. Separate unprotected 3x3
toric-only measurements rebuild the exact nine released v1.0.0 kernel
and benchmark source blobs. The 1024-input subset has matched syndrome
outputs; it is not equivalent total work to the integrated lane, nor
a replay of the historical executable. Process measurements include
setup and all checks/retries. Journal transaction costs are reported
separately; no universal performance or memory claim.

## Local checkpoint and restart

Research-only SQLite journal (not QADA-105). Exclusive creation,
trusted local quiescent filesystem and SQLite installation, DELETE
journal mode, synchronous FULL, monotone IDs 1..1200. Bind the journal
to source/binary/protocol and exact deterministic workload. Stage the
immutable snapshot before committing its independently evaluated
result. BEGIN IMMEDIATE serializes updates. Repeated identical commit
is an existing record, not another committed result. Conflicting
snapshot/result bytes, gaps and missing pending checkpoints refuse.
The harness audits every row against fresh native/oracle replay, not
just the stored hash. Actual interrupted transaction process death is
tested separately; the cohort simulates rollback at job 601, restarts
and checks all 1200 rows, then races two connections for one result.
This is bounded local logical idempotence, not exactly-once computation,
distributed delivery, privileged rollback resistance or guaranteed
power-loss durability. No operation touches QADA-105's authority,
quota, signature, revocation or replay ledger. Journal results are
research evidence, not trusted evidence admission. Explicit init creates a new journal; resume refuses a missing journal.
Resume reruns the whole deterministic corpus; it does not skip prior computation.
A failure during initial schema creation requires operator inspection
of the incomplete file; never silently recreate it.

## Reproduce (Linux)

~~~sh
gprbuild -p -P qec_ada.gpr qec_resilient_cli.adb qec_perf.adb -cargs:Ada -O2
uv run --no-project python -m unittest discover -s tests -p test_qada206.py -v
out="$(mktemp -d)"
uv run --no-project python scripts/qada206_integrated.py create "$out/receipt.json" --observations "$out/observations.json"
uv run --no-project python scripts/qada206_integrated.py verify "$out/receipt.json"
uv run --no-project python scripts/qada206_integrated.py init "$out/research.sqlite3"
uv run --no-project python scripts/qada206_integrated.py resume "$out/research.sqlite3"
gnatprove -P spark/qec_resilient.gpr -u qec_resilient_gate.adb --mode=all --level=2 --report=all --checks-as-errors=on --warnings=error --output=oneline -f
~~~

Receipt binds exact Git commit/tree, both executable hashes, sources,
protocol, preserved approved and historical Dixon provenance, and
all per-job records. Semantic replay reexecutes both native paths,
oracle and journal experiment. Timing samples are separate and are
not authenticated by semantic replay. See the
[release qualification matrix](QADA206_RELEASE_AUDIT.md).
