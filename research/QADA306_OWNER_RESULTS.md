# QADA-306 — owner-reported merged validation

2026-12-07; commit d5a4a9bf5c9c0baad5face72075f162a65714f8f; tree a42dfc97ebfbcf7d16d743cf9eff2b739be2f7dd.
Native forced rebuild with -O2 -gnata, 10/10 tests in 9.243 s,
receipt create/verify and checksum agreement, no skipped native tests.
Local GNATprove unavailable. CI correctness 47825426509, post-merge
47826770898, scoped proof 47825426314 (adaptive proof step 26) passed.
Owner terminal outputs transcribed; raw receipt bytes not retrieved.

| Policy | Checks | Mean policy ms |
| --- | ---: | ---: |
| fixed | 430 | 5.644 |
| recurrence | 430 | 70.536 |
| history | 399 | 7.767 |
| markov | 485 | 11.883 |
| hmm | 481 | 54.828 |
| raw | 364 | 5.333 |
| structural_commuting | 379 | 6.965 |
| structural | 364 | 6.812 |

Every policy: 80 accepted, 40 refused, 0 incorrect accepts, 10 fallbacks.
3332 native checks. Raw and noncommuting structural tie in work; raw
has lower observed policy time. History reduces work but costs time.
Markov/HMM increase work; recurrence no work gain. Preparation/audit
409.142 ms; oracle/legacy 89.128 ms; native differential 17.036 ms;
archive 167936 bytes; peak process RSS 34988 KiB. No end-to-end speed claim.

- Receipt: 183c2459b395341f546250331dc713d31654664659aaf0a6fbe564e302934254
- Result: 5bd005e69a734100211dfdbe507fbad840a82e7dc80c280e69739fa0bd568a2c
- Archive root: 2c6f4e037b40821ca193c92b0cecfea8dedff16d6cde02800c8f3fc987669701
- Training: 4d6fd0b516d175bb975787e3a5729926b21dc1293f4c3c72b4080f320217a8a0
- Legacy transcript: 75e99a8dca589c8be3bd3c863f9efcd07b60bbbb984100cb96f6f301c43226f8
- Candidate transcript: 87ccd37e34db856d6aa089259374ae7c9ed6002435fe5756c2e683505ca6a5e6
- Continuous replay: 9cc404f5fff957a99428a48c7413137e83b98dee7eaddec65f6d2ad2581effb6
- Adaptive binary: 201d55ec8de40dcdd2fc288775cb0856f009583ebadcc98c483af19a9e805a7d
- Resilient binary: e450f4fff968fb4142fbe137923f299203f0e227e21fb58180014ae9d05201bc

The preregistered QADA-307 candidate is raw residual ordering, not a
promotion of the full persistence pipeline or a production repair policy.
