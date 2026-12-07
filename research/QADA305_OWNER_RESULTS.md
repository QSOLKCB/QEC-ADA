# QADA-305 — owner-reported merged validation

2026-12-07, commit 7fdea3a52698d5d906805fbb4b0404bc04c3b702, tree 3eb6b590b3ff92321bbc5ecfd5e52f216bc3ef66.
Owner terminal: 14/14 tests in 2.102 s; create/verify SHA-256 agreement;
receipt and environment checksum verification. Transcribed output only,
not independently retrieved receipt bytes.

- Receipt SHA-256: 6abfa808d12bf9a792250ea53b52b64b7cc6986fcb4efc7c1d73b51ffb459298
- Cohort SHA-256: ef2ed2860b1b26222b22d0bfc73630c5d118a943cf289f61c87d38adf34ae4bd
- Result SHA-256: 9cc404f5fff957a99428a48c7413137e83b98dee7eaddec65f6d2ad2581effb6
- Schema qada305-v2; hypothesis EXPERIMENTAL.

| Metric | Grid | Gauss-Newton |
| --- | ---: | ---: |
| Objective evaluations | 4186 | 512 |
| Mean frequency error (24 identifiable cases) | 0.019166667 | 0.012497680 |
| Mean damping error (24 identifiable cases) | 0.012916667 | 0.011240569 |
| Abstained /36 | 6 | 11 |
| Wrong-basin proxy | 0 | 0 |
| Truth outside band | 1 | 1 |
| Refinement wall time ms | 194.904 | 58.152 |

Shared selection 38.870 ms; observed refinement ratio 3.3517x, including
selection 2.4095x. Objective count ratio about 8.18x, excluding shared
selection. Gauss-Newton: 25 converged, 5 stalled, 6 singular; all six
off-model cases converged despite no identifiable single-component truth.
Grid: 30 minima, 6 singular. Preserve boundary stalls, off-model
convergence, and null nonidentifiable errors. Single-run timing not a
qualified speedup. No optimizer or recovery promotion.
