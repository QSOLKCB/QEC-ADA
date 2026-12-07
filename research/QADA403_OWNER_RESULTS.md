# QADA-403 owner results — merged-tree qualification

Owner-reported local validation 2026-12-08. Main commit
914fddec60edb6d4d583245e9166b5a25c0c6cfc, tree
8ea93f0aa51cfe21ed7ede3ec5311dfb96e97e9b. GNAT 14.3.0, GPRBUILD
Pro 18.0w, Bun 1.4.5, uv 0.13.9. Twelve tests passed in 1.863 s,
no skips. Both native workers rebuilt, receipt replay/checksums passed.

Receipt SHA-256: 2ae618c3c755b9e78edd375d9de03c7a601aa602df7d64de2a03cc5c1b40cf52.
Result SHA-256: 675d6d6df0ec2359e9b073b10aedb55f80ffcada0bf3696da1bf976bbf758246.
Evidence: ~/QEC-ADA-QADA403-validation-20261208-072008-btuTpE.
This is a transcription, not the original receipt or an independent replay.

| Model | Frames | Terminal success/logical/unresolved | Temporal BP | Temporal OSD | Last noisy |
| --- | ---: | --- | --- | --- | --- |
| css4 | 48 | 24/5/19 | 24/5/19 | 24/6/18 | 19/2/27 |
| fixed5 | 48 | 38/4/6 | 36/3/9 | 39/7/2 | 32/0/16 |
| steane7 | 48 | 37/4/7 | 36/2/10 | 43/4/1 | 36/1/11 |
| tiny-binary | 1024 | 128/384/512 | 128/384/512 | 128/384/512 | 64/192/768 |
| tiny-ternary | 59049 | 2187/17496/39366 | 2187/17496/39366 | 2187/17496/39366 | 729/5832/52488 |
| toric22 | 48 | 31/3/14 | 33/1/14 | 35/2/11 | 27/0/21 |
| toric33 | 48 | 46/0/2 | 44/0/4 | 46/1/1 | 33/0/15 |

On the five 48-frame cohorts, terminal-only gives 176 successes,
16 logical failures and 48 unresolved. Temporal OSD gives 187 successes,
20 logical failures and 33 unresolved. The net gain of 11 successes
coexists with four additional logical failures. Tiny exact OSD minimum
cost matches 8/8 binary and 27/27 ternary observation keys; exact oracle
outcomes equal temporal and terminal-only aggregate counts on those
uniform history censuses. Contradictory toric terminals refused.
Neither coverage nor exact syndrome matching establishes logical success.
No promotion. QADA-404 compares matched new cohorts; these old denominators
must not be silently combined with the new experiment.
