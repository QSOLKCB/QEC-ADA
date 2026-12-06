# QADA-106 — The Performance Observatory

Generation I implementation completed in PR #17 and released as
[v1.0.0 — The Verified Quantum Kernel](https://github.com/QSOLKCB/QEC-ADA/releases/tag/v1.0.0), commit
`70ed93cc395be49de5d9f2fa729855e3cd98f7a2`. The implementation was developed
on merged PR #16 (`619547a5964f8bc072a21b7518c415572b91024d`). All earlier
evidence, trust contracts, decoder lookup/classification and formal targets
remain intact. This page retains the original measurement protocol and limits;
see the release for executed observations and [Generation II](../ROADMAP-V2.md)
for active research.

## Invariant-based optimization

For every admitted toric site, the HX and HZ columns each have precisely
two nonzero entries (periods 2–6). Prepare derives two signed contribution
terms for X and two for Z from its actual check matrices, validates
degree and checks the sparse result against every independently computed
scalar identity/single-site Pauli candidate before publishing the model.
By linearity over GF(3), each occupied component adds just its two
terms. No change to syndrome ordering, sign, logical classification,
candidate ordering or ambiguity handling. The public OPT path now uses
the sparse plan; Cached_Syndrome retains the old full-vector cache loop.
The scalar path is unchanged. This is an algorithmic operation-count
argument, not a measured latency claim or new formal proof.

All three paths use the same prepared model including the original dense
checks/candidate table and the added sparse column plan. Consequently
this is a fair kernel comparison but not a before/after memory footprint
comparison or a claim of a smaller model. Preparation cost is retained.

## Frozen measurement protocol

- Five shapes: 2×2, 2×3, 3×2, 3×3 and 6×6, 1,024 inputs each.
- Identity and every single-site nonidentity Pauli first; remaining
  entries use domain-separated SHA-256 draws at four nominal densities
  (1%, 10%, 50%, 100%). Same ordered bytes for all modes; no planted
  inputs supplied to decoder lookup. Only syndrome generation measured.
- Independent Python oracle expands the pinned Laurent fixture and
  computes exact GF(3) products. Every returned syndrome line, including
  warmups and all timed samples, must equal the oracle byte-for-byte.
- Fresh same-executable build, -O2, all paths identical build flags.
  One warmup per mode per shape, then six rounds using each permutation
  of the three paths exactly once. 90 measured native processes total.
- Native Ada monotonic elapsed time for preparation and kernel loop
  separately; Python process elapsed includes startup, parsing, setup
  and output. Kernel includes full result stores but excludes input
  parsing/output and preparation. Linux /proc/self/status VmHWM is
  sampled inside the already-exec'd native process after computation
  and before output; includes runtime, model and batch storage, not
  parent/pre-exec Python RSS.
- Retain every sample, minimum, median, nearest-rank p95 and maximum,
  per-shape scalar/OPT and cached/OPT median kernel ratios. Six samples
  mean p95 is the maximum; not a tail guarantee. No CI speed threshold,
  no cross-machine or decoder-throughput inference. Ratios below one
  are retained rather than discarded.

## Reproduction

From a clean committed Linux checkout with GNAT/GPRbuild:

```sh
uv run --no-project python scripts/qada106_observatory.py measure /tmp/qada106.json
uv run --no-project python -m unittest discover -s tests -p test_qada106.py -v
uv run --no-project python scripts/qada106_observatory.py verify /tmp/qada106.json
```

Measure builds the target with fixed flags; verify uses that exact binary.
The canonical receipt binds Git commit/tree, selected source SHA-256s,
binary SHA-256, build invocation/log, environment, deterministic corpus
hashes, raw timing/RSS observations and recomputed summaries. Publication
is atomic and no-overwrite on a filesystem supporting hard links.
Verification reconstructs the deterministic corpus, checks the complete
sample inventory and summaries, and re-executes each path for every case.
It does not reproduce or authenticate historical timing values. A
self-consistent receipt is not independent custody proof or a signed
QADA-105 authorization. No performance number is claimed before CI or
local execution. Existing correctness and strict SPARK gates are mandatory;
the new sparse plan has executed differential coverage, not a full proof.

v1.0.0 has been qualified and published by the owner. The original protocol
and proof boundaries still apply to subsequent changes; the frozen tag and
release evidence must not be altered.
