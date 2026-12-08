<!-- SPDX-License-Identifier: MPL-2.0 -->
# QADA-500 — The Great Excavation (v4.1.0 candidate)

Planning baseline 3cd3f787c59d5b1c8676da17378bd1246321455e; tree 28257fd68be47451ad1de056447d5cd740dfcdaf. This mission implements source discovery and an independent packed-ququart FER research baseline, not a native decoder or completed donor-execution qualification.

## Source admission

[Machine inventory](../research/fourth-state/qada500-donors.json) pins 21 revisions, 95 path/blob occurrences (including licenses). Metadata was obtained through GitHub commit/tree reads; independent local object validation is separately runnable:

```sh
uv run --no-project python scripts/qada500_audit.py
uv run --no-project python scripts/qada500_audit.py --donor-root "$HOME" --require-all
```

The latter assumes local Git repositories named QEC, NEXUS, SONIFICATION, SPECTRAL, UFT-ID-3.0, HERESY-SOFA and OPT with all pinned commits and blobs already fetched. Missing checkouts are NOT_RUN; missing objects, tree/blob mismatches fail. It never fetches or executes donors. Git object identity does not authorize reuse. The static anchors are not a complete import closure. Historical QEC v170.0.0 and v170.1.0 root LICENSE is CC BY 4.0; later licensing-normalization policy at v170.2.1 is MPL-2.0 for QSOL-authored materials, retaining older grants and third-party notices. Do not assume retrospective MPL licensing or copy donor source. NEXUS/SONIFICATION/HERESY MPL, SPECTRAL/UFT MIT, OPT Apache-2.0 are repository-level notices; file-specific rights and dependencies require further review.

Primary paths: codes.py defines two copies of the five-qubit code; gf2.py and packed.py encode phase-free binary symplectic operations, exact.py uses a syndrome-only bounded lookup and residual membership check. Oracle.py uses a 1024-state lane table and combines lane outcomes; channels.py uses independent per-site faults, not per-frame p. Ququart package initialization and parent decoder initialization import additional modules (including rpc, energy, decoder_interface); benchmark package initialization imports harmonic and report. Thus ordinary donor import is not an admitted dependency-complete execution surface. No donor code is executed or vendored here. Complete dependency closure and owner opt-in are required before any future execution. Later donor anchors are discovery only.

## Run exact FER and Monte Carlo

```sh
uv run --no-project python scripts/qada500_fer.py
uv run --no-project python scripts/qada500_fer.py --p 0.001 0.005 0.01 0.02 0.05 0.1 --trials 100000 --seed 500
mkdir -p evidence/qada500
uv run --no-project python scripts/qada500_fer.py --p 0 0.001 0.01 0.1 1 --trials 10000 --seed 500 > evidence/qada500/fer.json
sha256sum evidence/qada500/fer.json
uv run --no-project python -m unittest discover -s tests -p test_qada500.py -v
```

The independent Python reference constructs the four declared binary stabilizers, checks commutation and rank, computes the complete 1024-state lane census and independently classifies all pairs. The radius-one packed decoder admits only lane correction supports whose union has at most one site. Success requires residual membership in both stabilizer spans. FER includes refusal and logical failure. Exact probabilities are rational; p is independent nonidentity probability at each physical ququart, all 15 nonidentity products equally likely. Monte Carlo is optional and reports seeded counts, point estimates and Wilson intervals. No finite sampling result substitutes for the exact oracle; zero observed failures does not imply zero FER. This is ideal syndrome, not circuit-level, hardware, threshold, or native Ada performance evidence.

All six historical weight rows reproduced in an authoring-environment Python run (Python 3.13.5), plus a five-rate sweep with 10,000 trials per rate. Full repository/hosted CI and independent local donor-object checks remain pending. Future QADA-502 must perform per-pattern donor/native comparisons and independent quantum code-space recovery; matching aggregate counts alone is not complete parity.

## Evidence addendum

Owner verified all six archived SHA256SUMS.available entries and ran the packaged QIR audit on 8 December at 15:20 Adelaide time, detached at da62273bb2850e659bcaac67f96eecd9e5657afb. Max residual 3.209075962780508e-16, basis order q2 q1 q0, dominant outcome 100. See [owner receipt](../research/fourth-state/evidence/2026-12-08/OWNER-REPLAY-001.md). Three original source/lock files and twelve other completed job counts remain NOT_RUN. No further paid jobs required.

The dedicated QADA-500 workflow runs the focused tests in normal and optimized Python, compares two fresh FER reports byte-for-byte, and retains SHA-256 evidence. Its donor rows are NOT_RUN unless a separate local object audit is executed; it requires no remote quantum service.
