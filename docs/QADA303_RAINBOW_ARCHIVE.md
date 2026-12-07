# QADA-303 — THE RAINBOW ARCHIVE

Local SQLite diagnostic catalogue for the bounded 12-frame observation
domain. [Protocol](../research/QADA303_PROTOCOL.md). No third-party
dependencies. The archive stores full observations, independently replayed
synthetic history and explicitly unverified negative/refusal/unknown notes.
Matching, ambiguity and absence are diagnostic results only.

From a committed checkout on a stable local POSIX filesystem:

~~~sh
OUT="$(mktemp -d /tmp/qada303.XXXXXX)"
DB="$OUT/history.sqlite3"
uv run --no-project python -m unittest discover -s tests -p test_qada303.py -v
uv run --no-project python scripts/qada303_archive.py init "$DB"
uv run --no-project python scripts/qada303_archive.py load-history "$DB"
uv run --no-project python scripts/qada303_archive.py lookup "$DB" 010101010101
uv run --no-project python scripts/qada303_archive.py audit "$DB"
uv run --no-project python scripts/qada303_archive.py benchmark "$DB"
uv run --no-project python scripts/qada303_archive.py create-receipt "$DB" "$OUT/receipt.json"
uv run --no-project python scripts/qada303_archive.py verify-receipt "$DB" "$OUT/receipt.json"
~~~

Use --project NAME before the command to isolate a different project.
Capture the audit root externally and pass --expected-root ROOT on audit or lookup
to require that precise inventory. Repeated load-history is idempotent.
A source/model/project change refuses the old archive; retain the original
revision for replay. A future schema migration must explicitly create a
new archive and qualify its contents; v1 does not silently migrate.
Never delete an old archive to work around a mismatch. Operator notes
use the note subcommand with a stable ID, 12-bit tape, NEGATIVE/REFUSED/
UNKNOWN and SHA-256 of the external evidence; the digest is not verified
against external bytes. No operator note can claim a verified label.

The benchmark measures open/audit separately from indexed and scan
lookup; it does not flush OS caches or assert an acceleration. Use its
semantic digest and separately recorded environment to compare matched
workloads. create-receipt refuses overwrite; verify-receipt reexecutes the
current archive query cohort, not historical timing or environment data. The database root detects accidental corruption but is not a
signature; retain external anchors. SQLite is not a trust ledger.
