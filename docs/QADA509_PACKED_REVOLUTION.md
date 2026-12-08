# QADA-509 — THE PACKED REVOLUTION (v5.0.0 release candidate)

Correctness before speed. [Frozen protocol](../research/QADA509_PROTOCOL.md). This is a candidate, not a published release. Generation IV's released README and commands are preserved; use this guide for Generation V.

## Local qualification

```sh
uv run --no-project python -m unittest discover -s tests -p test_qada509.py -v
uv run --no-project python scripts/qada509_release.py --donor "$HOME/OPT" --output evidence/qada509
uv run --no-project python -O scripts/qada509_release.py --donor "$HOME/OPT" --output evidence/qada509 --verify
(cd evidence/qada509 && sha256sum *.json *.log *.zip > SHA256SUMS && sha256sum -c SHA256SUMS)
```

Use a clean empty output directory, Python 3.11+, GNAT/GPRbuild and GNU time. The runner force-builds QADA-502 and QADA-509 with O2 and assertions. No dependencies beyond standard library. Donor option checks local Git objects only; CI and owner use it for matching semantic digests. Replay requires the same source and native binaries, reconstructs complete semantic results, and checks the source archive against freshly generated Git bytes and recomputes the timing summaries from retained samples; it does not repeat timings or authenticate the measurement environment. Separate fresh output directory for another timing trial. Package is source-only, not a runnable binary release.

## Native batch interface

```sh
gprbuild -p -P qada509.gpr -cargs:Ada -O2
printf '\000\000\000' > /tmp/qada509-input.bin
./build/bin/qec_packed_509_cli syndrome scalar /tmp/qada509-input.bin /tmp/qada509-scalar.bin
./build/bin/qec_packed_509_cli syndrome packed /tmp/qada509-input.bin /tmp/qada509-packed.bin
cmp /tmp/qada509-scalar.bin /tmp/qada509-packed.bin
```

Output paths must not exist. stdout is setup/kernel/write nanoseconds, binary records in output file. Read all qualification data from the separate JSON receipts. Batch syndrome records are evaluator outputs; FOUND is not logical success. Word mode is GF(4), not cyclic Z4.

## Generation V guide

| Mission | Guide |
|---|---|
| 500 | [Excavation](QADA500_EXCAVATION.md) |
| 501 | [Four-state algebra](QADA501_FOURTH_STATE.md) |
| 502 | [Ququart oracle](QADA502_QUQUART_ORACLE.md) |
| 503 | [NEXUS engine](QADA503_NEXUS_ENGINE.md) |
| 504 | [Switching engine](QADA504_SWITCHING_ENGINE.md) |
| 505 | [Harmonic observer](QADA505_HARMONIC_OBSERVER.md) |
| 506 | [Information engine](QADA506_INFORMATION_ENGINE.md) |
| 507 | [Adaptive ququart](QADA507_ADAPTIVE_QUQUART.md) |
| 508 | [Inquisition](QADA508_INQUISITION.md) |
| 509 | This guide |

Earlier native builds and regressions: [GETTING_STARTED](../GETTING_STARTED.md). For offline browser use, serve the checkout via `uv run --no-project python -m http.server 8766 --bind 127.0.0.1`, then open `http://127.0.0.1:8766/gui/qada505/`. No external runtime dependencies. QuTiP and Playwright research lanes remain optional.

## Owner QADA-508 receipt (transcribed)

PR #59 merged at d1a22c42b4cfb395ea129c27d71442ce498b4568. Tested 41e9158dd1bf65a7935dd64fce0d36937fa920d0, tree 3e3fc56f0466d2675fbb356b4e4110500869a29e; 41 mutations detected, zero survived, 579 predecessor blobs, 14 actual native builds across O0/O2, six regression tests, 18 owner-verified evidence checksums, full replay PASS. Canonical receipt b059eea4c91ebe5931e58416de7aa020279af10d53612b5aef7d2d5d7fa18e31 matches final CI. Provider archive 13 reported completed / 4 failed, one transcribed counts record, 12 missing completed counts. Formal proof NOT_RUN. Raw owner bytes not supplied; no new independent file verification.

## Release boundary

Candidate evidence is not authorization. Require exact-head CI including previous jobs, owner qualification and review, explicit scope/limitations, then owner alone creates v5.0.0 tag/release. No automatic adaptive promotion; biased MAP zero-fidelity result and history logical-failure increase remain negative witnesses. No four-state speed conclusion before measurement, no 15% ternary claim, no hardware or proof claim.
