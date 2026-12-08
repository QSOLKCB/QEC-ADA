# QADA-504 — THE SWITCHING ENGINE (v4.5.0 candidate)

Native Ada bounded switching laboratory, independent standard-library interval oracle, continuity and receiver admission. See [protocol](../research/QADA504_PROTOCOL.md) for explicit mode, path, ownership, deadline and fault definitions. The models are inspired by the pinned QEC switching documents and intentionally do not implement the complete historical schemas, telephony signaling, audio tone checks, physical switching hardware or real network stacks.

```sh
gprbuild -p -P qada504.gpr -cargs:Ada -O2
gprbuild -p -P qada502.gpr -cargs:Ada -O2
uv run --no-project python -m unittest discover -s tests -p test_qada504.py -v
mkdir -p evidence/qada504
uv run --no-project python scripts/qada504_verify.py --native build/bin/qec_switch_504_cli --decoder build/bin/qec_ququart_oracle_cli --donor "$HOME/QEC" > evidence/qada504/switching.json
uv run --no-project python scripts/qada504_verify.py --native build/bin/qec_switch_504_cli --decoder build/bin/qec_ququart_oracle_cli --donor "$HOME/QEC" --verify evidence/qada504/switching.json
git rev-parse HEAD > evidence/qada504/commit.txt
git rev-parse 'HEAD^{tree}' > evidence/qada504/tree.txt
(cd evidence/qada504 && sha256sum switching.json commit.txt tree.txt > SHA256SUMS && sha256sum -c SHA256SUMS)
```

Native stdin example (mode 5 packet, epoch 504, two requests, queue bound 2, TTL 16):
```sh
printf '5 504 2 2 16\n0 0 0 0 17 0\n4 0 0 1 33 0\n' | ./build/bin/qec_switch_504_cli
```
Rows A: request ID, allocation status (0 reserved, 1 busy, 2 queue full, 3 deadline), start, finish, route, resource mask; W: request ID, epoch, source, destination, observation kind, arrival tick, byte. Refusal uses -1 for start/finish/route and zero mask. These are logical ticks, not time measurements. Use the Python verifier for admission, receipt and continuity; raw wire delivery is not verified observation admission. The six clean readout batches transport actual QADA-502 ideal and intentionally perturbed syndrome bytes. The separate evaluator verifies all 120 byte and kind identities before consulting the native decoder table; no planted truth enters transport. The 14 malformed native inputs and a rehashed full-receipt forgery are rejection controls. Donor option checks local Git objects only; omit it for an offline synthetic run without donor objects. All prior source and evidence preserved; no proof discharge.

## QADA-503 owner qualification (transcribed)

PR #54 merged at a5ce31a775cf00b8951878afcdeb7c51b489338c. Owner tested 02546a5f89939bea960b6da9457be01aa2b7fc97, tree fca668e660965d4b094c749a688efa7a2010b097. 261 reversible trajectories, 11,055 state rows, 314,760 register comparisons, 36,900 atlas rows, seven source anchors, 80 marginal checks, nine negative controls, four regression tests, three owner-verified checksums. Trace SHA-256 5073734d8073aaa6acf01cc158294a5842ac6190f1b29e8863c4cd18c73ecdfb. Structured: 739 corrected, 896 refused, 413 logical failures. Shuffled: 664 corrected, 1019 refused, 365 logical failures. Retain this mixed finding; transport does not repair it or authorize decoder changes. Raw owner artifact not supplied; Rust/Lean execution remains NOT_RUN.
