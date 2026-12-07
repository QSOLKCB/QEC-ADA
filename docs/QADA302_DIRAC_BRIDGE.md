# QADA-302 — THE DIRAC BRIDGE

A bounded structural operator laboratory inspired by Marc Brendecke H270.
See [protocol](../research/QADA302_PROTOCOL.md) and
[source inventory](../fixtures/qada302_sources.json). Four compensators
and five operators over GF(3)^6; all 729 states per case. Separate GF(81)^2
lane sweeps all 6,561 coefficient pairs and all 6,561 states at fixed
parameters. Compression identity, rank, collision partitions and negative
controls distinguish a coupling correction from new observations.
No physical Dirac equation, general rank-two claim, formal proof, speedup
or decoder authority. Prior evidence is unchanged. The H270 inventory must
match the independently inspected pins and explicit licence/admission status;
a matching local manifest hash alone cannot admit a different donor identity.
The research licence declaration is not authorization to reuse software.
Offline replay checks those pins, not a fresh external donor checkout.

From a committed checkout on a POSIX filesystem supporting hard links
and directory fsync:

~~~sh
uv run --no-project python -m unittest discover -s tests -p test_qada302.py -v
OUT="$(mktemp -d /tmp/qada302.XXXXXX)"
uv run --no-project python scripts/qada302_dirac_bridge.py create "$OUT/receipt.json"
uv run --no-project python scripts/qada302_dirac_bridge.py verify "$OUT/receipt.json"
sha256sum "$OUT/receipt.json"
~~~

Use a fresh output name. Receipt creation follows the opened directory
inode if renamed. A directory-sync failure after publication reports
unconfirmed durability. Replay requires the recorded revision and source
bytes; it does not authenticate historical environment or claim tests ran.
