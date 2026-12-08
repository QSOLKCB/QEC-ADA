# QADA-506 — THE INFORMATION ENGINE (v4.7.0 candidate)

Independent finite observation and recovery diagnostics, based on UFT-ID 3.0's deterministic observation calculus, finite counterexamples, recovery and comparability definitions. See [frozen protocol](../research/QADA506_PROTOCOL.md). Exact source pins live in the verifier; no donor execution. QADA-502 remains the sole existing syndrome decoder, and this engine does not grant correction authority.

```sh
gprbuild -p -P qada506.gpr -cargs:Ada -O2
gprbuild -p -P qada502.gpr -cargs:Ada -O2
gprbuild -p -P qada505.gpr -cargs:Ada -O2
./build/bin/qec_information_506_cli query 0 255 0
./build/bin/qec_information_506_cli query 1 255 0
./build/bin/qec_information_506_cli query 2 255 0
./build/bin/qec_information_506_cli intersect 0 15 1 15 2
uv run --no-project python -m unittest discover -s tests -p test_qada506.py -v
mkdir -p evidence/qada506
uv run --no-project python scripts/qada506_verify.py --native build/bin/qec_information_506_cli --decoder build/bin/qec_ququart_oracle_cli --harmonic build/bin/qec_harmonic_505_cli --donor-root "$HOME" > evidence/qada506/information.json
uv run --no-project python scripts/qada506_verify.py --native build/bin/qec_information_506_cli --decoder build/bin/qec_ququart_oracle_cli --harmonic build/bin/qec_harmonic_505_cli --donor-root "$HOME" --verify evidence/qada506/information.json
git rev-parse HEAD > evidence/qada506/commit.txt
git rev-parse 'HEAD^{tree}' > evidence/qada506/tree.txt
(cd evidence/qada506 && sha256sum information.json commit.txt tree.txt > SHA256SUMS && sha256sum -c SHA256SUMS)
```

Query arguments: domain (0 unrestricted, 1 radius one, 2 stabilizer-expanded radius one, 3 logical-X shifted radius one, 4 weight-two refusal singleton), mask and value. Output: states, distinct stabilizer cosets, least representative (-1 empty), diagnostic status (0 empty, 1 ambiguous, 2 incomplete, 3 baseline refused, 4 incompatible, 5 conditionally eligible). Domains 1–4 are declared promises, not inferred from the syndrome. Domain 3 deliberately produces an incompatible baseline and domain 4 a baseline refusal even with a unique state. Representative is NOT a correction. Contradictory observations produce empty fibres. The entropy expression is exact symbolic logarithm arithmetic on integer masses and is not used for admission.

Full ideal syndrome has 4096 possible phase-free errors in each fibre and 16 distinct cosets. Restricting the error model to radius one allows 76 uniquely identifiable patterns. Enlarging to stabilizer-equivalent translates leaves 76 recoverable cosets but 256 labels per admitted fibre. No unrestricted fibre is eligible. Unknown coherent phase shifts demonstrate a second, nonlinear observation-equivalence relation: four possible original symbols per waveform, independent intake veto required. No proof transfer, physical claim, or speed claim.

## QADA-505 owner qualification (transcribed)

PR #56 merged at 0ff88adbd53966aa9960394fe4884810062a3f46; owner-tested fbf36596e113b74fbc7dfeaa5f5bac46f93e79e2, tree 2ce8d9500ac7e02b715414fd7bb85c54efd385e8. Native 4688 blocks, 586 cases, 538 verified, 42 refused, six coherent substitutions vetoed, zero verified false accepts in declared corpus, ten invalid controls, four tests and exact donor-inclusive receipt replay. Canonical digest b4e023d970bac588fbafcd4f8ca7134014bd596e9e5a3780d33cb9fbd1e12e5a. Playwright Python 1.62.0 Chromium 151.0.7922.34 and system Chrome 158.0.8127.107: both 48 matrices, three FER cases, zero page errors/external requests, inert imports. Owner sealed 25 artifacts. Raw owner JSON not supplied; no new independent verification of those files. Prior proof remains NOT_RUN.
