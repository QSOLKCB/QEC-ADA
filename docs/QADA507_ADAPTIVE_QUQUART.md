# QADA-507 — THE ADAPTIVE QUQUART (v4.8.0 candidate)

Experimental packed-code joint likelihood and temporal candidate laboratory. [Protocol](../research/QADA507_PROTOCOL.md). Native exact class-mass computation; independent Python BP/OSD and same-pool ranking, NEXUS held-out trajectories, matched repeated readout and guard. No decoder promotion.

```sh
gprbuild -p -P qada507.gpr -cargs:Ada -O2
gprbuild -p -P qada502.gpr -cargs:Ada -O2
uv run --no-project python -m unittest discover -s tests -p test_qada507.py -v
mkdir -p evidence/qada507
uv run --no-project python scripts/qada507_verify.py --native build/bin/qec_adaptive_507_cli --decoder build/bin/qec_ququart_oracle_cli > evidence/qada507/adaptive.json
uv run --no-project python scripts/qada507_verify.py --native build/bin/qec_adaptive_507_cli --decoder build/bin/qec_ququart_oracle_cli --verify evidence/qada507/adaptive.json
git rev-parse HEAD > evidence/qada507/commit.txt
git rev-parse 'HEAD^{tree}' > evidence/qada507/tree.txt
(cd evidence/qada507 && sha256sum adaptive.json commit.txt tree.txt > SHA256SUMS && sha256sum -c SHA256SUMS)
```

Native `policy 0` emits 256 syndrome/class/representative rows; ties refuse. `query 0 0 1` refuses a heralded leakage flag; admission 0 declares trusted terminal, 1 leakage, 2 unverified acoustic, 3 absent terminal. These are declared test flags, not authentication. Native `static 0` or `static 1` emits 4096 class ID / least representative / exact mass rows. `history 2 0 1 3` emits 16 terminal-only then 16 history-conditioned rows for terminal syndrome 3. Repeated readout uses known ideal terminal; no correction from untrusted harmonic candidate. Optional --performance path records total campaign elapsed ns and Python traced allocation peak separately; tracemalloc changes timing, no native speed claim. Guard is a baseline-compatible refusal filter, not a proof of correctness. Fixed code, no whole-code-family holdout or circuit-level result. Bounded numerical leakage channel below, not a physical hardware model.

## Numerical recovery and leakage witness

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 ~/QEC-QUQUART-LAB/.venv/bin/python scripts/qada507_quantum.py --native build/bin/qec_adaptive_507_cli --decoder build/bin/qec_ququart_oracle_cli --backend qutip > evidence/qada507/qutip.json
```

SciPy CI and optional QuTiP owner run construct the encoding isometry, check the full syndrome basis and evaluate actual native MAP correction classes on 75 cyclic Weyl and ten coherent channels, with the frozen scalar baseline. Report minimum logical entanglement fidelity including refusal; never postselect. A distinct 5x4 local erasure channel models leakage into an orthogonal fifth level, tests Kraus completeness and explicit heralded erasure over five sites at two rates. It is not a device model. Retain quantum JSON in a separate checksum manifest or add it to the owner manifest.

## QADA-506 owner qualification (transcribed)

PR #57 merged at 4c54222b4a76a55a45da8b91b34dcc3e384f838e. Tested 8c1ee10d6137bd54b4d3de81e205c81994b083a6, tree ee1133942775e01e6a43ae4272d40313b619f7aa. Owner verified 1,605 native rows, million-pattern census, five regressions, eight invalid controls and full replay, all three evidence checksums. Canonical receipt cd8c402956a4ba96fd8b77897a559619ef4024e434b7f0a459ae825e9ab938c1, fibre transcript 898b93c68167cbd14629df18f865fd1005fa1668fff0f19365c49c34fe2cb666 match CI. Full-syndrome eligible counts 0,76,76,0,0 for unrestricted, radius one, stabilizer-expanded, shifted and refusal-singleton domains. No correction authority from information score. Owner transcript only; raw bytes not supplied. Formal proof NOT_RUN.
