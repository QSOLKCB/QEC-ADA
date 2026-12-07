# QADA-401 owner results — preserved PR-head evidence

Owner-provided terminal output on 2026-12-08. PR #41 head
3c70459ce0033e4bbd74066d099c891536b51479; tree
343df3a7ba4dd12a7ba4a022eef4fb34f2288252. Native build passed with
aggregate syntax warnings. Nine tests in 0.416 s; receipt create/verify
and file checksums passed. Evidence directory reported by owner:
~/QEC-ADA-QADA401-validation-20261208-053715-jdXPI2.

Receipt SHA-256 e701a1b11d5ad7af9fc7d39bc3b6f4aa5924031be228ef7349d2582a6e31e167.
Result SHA-256 47ecd2c01f2d25a02e0237215bfc4437a218861b986b8d462e63c927086205b0.
Merged commit 20b25b176c8f718eeb37116198ccf5b8511138b4 has same tree.
This is a transcription of owner-reported evidence, not the original
receipt or an independent post-merge replay.

| Model | BP success | BP logical | BP unresolved | Radius-one success | Radius-one logical | Radius-one unresolved | Reuse work reduction |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| binary-toric44 | 113 | 0 | 16 | 97 | 0 | 32 | 0.464% |
| binary-toric88 | 412 | 0 | 5 | 385 | 0 | 32 | 0.102% |
| css3-4 | 9 | 720 | 5832 | 9 | 720 | 5832 | 91.667% |
| css4 | 4 | 60 | 192 | 4 | 60 | 192 | 91.667% |
| steane7 | 3712 | 11136 | 1536 | 1408 | 4224 | 10752 | 16.049% |
| toric22 | 2 | 3 | 92 | 33 | 1 | 63 | 6.447% |
| toric33 | 159 | 1 | 17 | 145 | 0 | 32 | 3.604% |
| toric66 | 607 | 0 | 2 | 577 | 0 | 32 | 0.098% |

1,494 matched targets; 10,302,384 conventional native residue-pair
visits, 10,183,752 reuse visits, 118,632 eliminated (1.151500%),
1,284 cache hits; 14 fixed-point and 68 cyclic targets (55 toric22).
Reuse reproduced the native outcomes; promotion DEFERRED.
Small-code census is uniform over error vectors, not a physical noise
prior. Large codes use a different cohort. The split BP baseline
improved coverage on several models but also increased logical failure
on Steane and failed badly on toric22. QADA-402 must retain these
negative findings. No native timing superiority or formal proof claimed.
