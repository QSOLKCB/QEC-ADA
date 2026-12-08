# QADA-505 — THE HARMONIC OBSERVER (v4.6.0 candidate)

Native integer spectral receiver, independent PCM generation/verification and sealed synthetic observation replay. See [protocol](../research/QADA505_PROTOCOL.md). The acoustic model encodes declared classical syndrome bytes, not physical quantum measurement. The receiver is intentionally blind to the transmitted byte; a coherent substitution can pass every harmonic test. Only a separately trusted intake can veto that substitution in this experiment. No physical noise or authentication claim.

```sh
gprbuild -p -P qada505.gpr -cargs:Ada -O2
gprbuild -p -P qada502.gpr -cargs:Ada -O2
uv run --no-project python -m unittest discover -s tests -p test_qada505.py -v
mkdir -p evidence/qada505
uv run --no-project python scripts/qada505_verify.py --native build/bin/qec_harmonic_505_cli --decoder build/bin/qec_ququart_oracle_cli --donor-root "$HOME" --wav-dir evidence/qada505/wav > evidence/qada505/observer.json
uv run --no-project python scripts/qada505_verify.py --native build/bin/qec_harmonic_505_cli --decoder build/bin/qec_ququart_oracle_cli --donor-root "$HOME" --verify evidence/qada505/observer.json
git rev-parse HEAD > evidence/qada505/commit.txt
git rev-parse 'HEAD^{tree}' > evidence/qada505/tree.txt
(cd evidence/qada505 && sha256sum observer.json commit.txt tree.txt wav/*.wav > SHA256SUMS && sha256sum -c SHA256SUMS)
```

The optional WAV export writes selected original/noisy/reference/filtered synthetic signals. No sound plays automatically. To inspect matrices, exact FER, waveform, and prior local receipts:
```sh
uv run --no-project python -m http.server 8765 --bind 127.0.0.1
```
Open http://127.0.0.1:8765/gui/qada505/ . No runtime external dependencies or network calls. Imported JSON is explicitly unverified and inert; use the CLI replay for qualification. Viewer does not grant correction authority. Donor root optional; local Git object audit only.

## QADA-504 owner receipt (transcribed)

PR #55 merged at 1a7697b902c6930ca65ad7943ea97eb135d87772. Owner tested df2331a3d1fd6f8b3b1a438d9d3fd452b8d5a106, tree cdd283f6c3c057aa253f03d1155ca0998b8e039f, 174 batches, 4110 requests, 1943 delivered, all ten outcome classes, 14 native malformed controls, seven tests, complete replay and three owner-verified hashes. Canonical receipt 1370efc28a185489c185dde6c7feca1f7f2ef205c8284d68dd4b1a7b1a6555c0 matches prior CI. Nonblocking request-array warning retained; prior source not changed. Raw owner JSON not supplied; no new independent hash verification.

## Optional browser acceptance

With an existing Playwright Python environment and Chromium installed, run `uv run --no-project --python 3.12 --with playwright==1.62.0 python scripts/qada505_browser.py --receipt evidence/qada505/observer.json`. The browser uses a loopback-only HTTP server and blocks external requests. If using an existing system Chromium, pass `--executable /path/to/chromium`. This lane is optional and separate from native CI; do not claim browser acceptance until it runs successfully.
