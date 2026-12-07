# QADA-304 — owner-reported merged validation

2026-12-07, commit 08a0599f9ba9b9306a93eb32fe935617e892b096,
tree 2854f9d5852a7c2518e6ecbfd38ba50f976a1aaf. Owner terminal
reported QADA-304 8/8 in 2.689 s, QADA-303 16/16 in 18.348 s
with ResourceWarning tracing and no warning, create/verify digest
agreement and SHA256SUMS checks. Receipt SHA-256:
019d6602943a72b39c43d3928817dcc0164883611967da455c8c4ab2b4fd37c9.
Result SHA-256:
3fe3dc939097fe97851c50fbec655dd1f059765543521d66331d1ef9df4b7c26.
Archive root:
fef2fe1db446841c79312d86b4fe7a34936eab0a69f5a42e5c525cd4d33061a5.
These are transcribed owner outputs, not independently retrieved receipt
bytes or an authenticated attestation.

| Policy | Classified /192 | Correct /128 | Unseen rejected /64 | Family-blocked rejected /128 | Mean log loss | Mean Brier |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Exact | 24 | 24 | 64 | 128 | 1.102807 | 0.577561 |
| Frequency | 10 | 1 | 57 | 101 | 1.172051 | 0.647697 |
| HMM | 125 | 76 | 29 | 47 | 0.754374 | 0.392607 |
| Markov | 118 | 65 | 24 | 36 | 0.835236 | 0.432819 |

HMM improves known-family correct count and closed-set scores over
Markov on this cohort, with extra supervised latent labels, but rejects
only 47/128 family-blocked tapes (81 false known classifications).
Exact lookup abstains on all 128 family-blocked and 64 unseen tapes,
with low known-class coverage. Preserve the negative rejection result;
no classifier promotion, no generalization or correctness guarantee.
