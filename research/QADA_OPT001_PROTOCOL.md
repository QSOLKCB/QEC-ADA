# QADA-OPT-001 — THE TOOLCHAIN REVOLUTION

Public frozen protocol, not blinded. QADA-402 merged baseline 2f01c0c0344088c2ad30bff999d0832cc4a8490a
tree eee58e7c65261167a1a47c1da9addec678bb20bf. Owner-reported QADA-402 build, 11 tests and receipt replay
passed; receipt hash in fixture. No changes to existing numerical oracles,
native CLIs, proof targets or existing receipt formats.

Bun 1.4.5 (same pin as Seclusion) is optional development orchestration.
No Node/npm, package installation, third-party JS libraries or network at
runtime. Python + uv remain independent oracle and qualification authority.

| Mode | Driver | Execution |
| --- | --- | --- |
| A | Python | Original one-shot CLI per request |
| B | Bun | Original one-shot CLI per request |
| C | Python | One bounded Ada batch process per group |
| D | Bun | Same batch process per group |
| E | Bun | Four concurrent batch shards per group, ordered collection |

Six groups, 16 requests each; exact model and engine order in fixture.
Generate using fixed SHA-256 seed, measured syndromes only, include identity,
nonzero radius-one and higher-weight errors and changed priors, and repeat
request 0 at index 15 and request 1 at index 14. Include contradictory
syndrome on toric22. Frozen original reference produces expected full
trace plus END counters (split reuse reconstructed from exact inputs).
No planted truth supplied to workers. Same bytes all modes, reset all
Ada arrays/caches on each frame. Batch shares process only, not graph or
message state. Max 64 frames; strict input, count and EOF; no partial
batch accepted on nonzero exit. E shards are four consecutive groups of
four frames, at most four children, results collected in original order.

Run three matched passes in A..E, E..A, A..E order. Verify every raw
stdout byte against independent reference; reject stderr, malformed,
missing, excess or out-of-order responses. Retain canonical semantic
digest, input/output byte counts, launches, version, binaries and source
hashes. Separate reference preparation, driver JSON parse, dispatch
(spawn + native execution + pipe I/O), driver output encoding, outer
elapsed and verification timing. Linux GNU time reports per-trial max
RSS (not aggregate parallel RSS). Timings are descriptive, not kernel
only; no automatic speedup/promotion. No modification of legacy CI jobs
or proof claims. Owner decides adoption after measurements.
