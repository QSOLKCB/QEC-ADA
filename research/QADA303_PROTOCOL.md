# QADA-303 — The Rainbow Archive, protocol v1

A local, project-specific diagnostic history index, not a cryptographic
rainbow table. No connection to the QADA-105 trust ledger, no authorization,
repair, inference or decoder effects. The sole initial observation domain
is QADA-300's 12 binary residual flags. Full canonical observation bytes
are retained beside SHA-256 buckets; equal digests never imply equal
observations. Project, schema, exact commit/tree and source hashes,
algorithm/model digest, fault model, workload and horizon bind each
archive. Incompatible bindings are refused; no automatic upgrade or
recreation. Schema v1 is the first schema; there is no previous format
to migrate. Future migration must explicitly replay into a new archive,
preserve the original and verify both roots.

History is 256 synthetic records (64 each period-2, period-3, IID, burst),
generated using SHA-256 domain qada303-v1:history:family:index. The actual
QADA-300 diagnostic is evaluated for every tape and its complete evidence
object hashed. The historical label describes the generator, not a
predicted or physical fault. Admission and audit regenerate that record.
No QADA-300 held-out cohort is imported or trained on. Operator notes
NEGATIVE, REFUSED or UNKNOWN carry a caller-supplied external evidence
digest, not an authenticated claim; never a verified label. Conflicting
labels or statuses are AMBIGUOUS; absent exact observations are UNKNOWN.
Exact historical matches are not current predictions. All matches, aliases
and negative records are retained in deterministic ID order.

SQLite local rollback journal, synchronous FULL, parameterized data SQL,
exclusive provisioning, one atomic batch per write, read-only audited
snapshot per lookup or benchmark. 2,048 records, 4,096 bytes per record,
512 records per batch, 32 MiB database page/file cap (fixed 4 KiB pages,
8,192 pages; literal reviewed PRAGMA assignments), 256 benchmark
queries, 5-second lock wait. Compare exact schema, source binding, record
count, canonical records, digest/bucket/bytes and ordered inventory root
before use, including full SQLite integrity_check for table/index parity.
The live source binding is rechecked around public transactions. Archive
provision, append and receipt publication hold a nonblocking exclusive
POSIX flock on qada303-source.lock in the common Git directory from initial
binding validation through final commit/publication and post-write check.
All checkout/source changes must cooperate by taking that same lock; plain
Git commands and editors do not honor it automatically. If noncooperating
drift is observed after commit, report that the write completed under its
recorded source binding rather than falsely claiming rollback. Historical
artifacts remain valid at their exact source revision. Optional externally
retained root detects snapshot mismatch.
This is integrity/replay, not authenticated storage: a hostile writer
who can replace the database and recompute unanchored metadata can delete
or forge operator notes; history records must still replay. A trusted
stable local directory and SQLite/filesystem durability are assumptions,
not protections against arbitrary concurrent pathname replacement,
storage failure or privileged rollback. Failed provisioning may leave
an incomplete file and must not trigger automatic recreation.

The comparison uses 128 query tapes from a disjoint query seed namespace
(32 per family), without feeding evaluator labels to lookup. Repeated
observation values are expected, not disjoint fault families. This is
not a held-out generalization study or HMM training benchmark. Compare
exact indexed and independently implemented in-memory linear scan answers,
including status, labels, all records, aliases, ordering and authority.
The reference matcher compares logical tape values across all records and
does not use the production result-classification routine. Record open/audit, first indexed query, warm indexed batch and
scan batch separately; open is not guaranteed OS-cache cold. Report
actual measurements without claiming a speedup. Benchmark output contains
source/environment, semantic summary and separate observed timings; no
authentication of timing or proof/test execution. create-receipt publishes
canonical benchmark evidence without overwrite using the QADA-301
directory-relative discipline; verify-receipt replays the semantic results
on the same inventory and source, not historical timings or environment.
Protocol and code
committed together, not independently timestamped preregistration.
No native promotion until QADA-306.
