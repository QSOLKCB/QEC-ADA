# QADA-405 — THE PERSISTENT DECODER

v3.6.0 experimental candidate. [Frozen protocol](../research/QADA405_PROTOCOL.md).
Owner QADA-404 PR-head validation: 12 tests in 1.303 s, no skips,
native rebuild and matching receipt create/verify; SHA-256
73b4557409c97078d2ba2d7741ff0b317107e035b5e0be382c39946f5d7c6316.
Evidence directory reported by owner:
~/QEC-ADA-QADA404-validation-20261208-073539-446lgs.
No owner QADA-404 numerical outcome table was provided; do not infer
a positive geometry result from its successful correctness receipt.

## Persistent inference

The decoder receives admitted code, geometry, measured observations
and a frozen archive of historical observation/class pairs. Training
uses only 96 previously declared synthetic development histories:
48 binary and 48 ternary toric2x2, eight balanced classes. No planted
evaluation fault or logical label enters the decoder. The archive
contains no correction payload. Strict immutable rows, canonical
serialization and SHA-256 identity permit round-trip persistence.
The qualification receipt contains the archive itself; verification
regenerates it from frozen source. A rehashed arbitrary archive is
not thereby qualified. No mutable database, online learning or
automatic source trust is introduced.

The observation feature is three counts clipped at two: terminal
syndrome weight, first noisy syndrome weight, final noisy/terminal
mismatch count. Conditional counts use only the matching feature
bucket, with support >=3. The eight-class histogram produces bounded
integer penalties added to the original geometry cost; no learned
penalty on unsupported keys. These are heuristic costs, not calibrated
probabilities or a hidden-state model. Lossy feature collisions are
reported rather than assumed to identify a physical error.

Every policy receives the same frozen QADA-404 candidate pool.
Global frequency and cyclically shuffled labels are negative controls.
The conditional policy may propose a changed uniquely admitted
baseline coset, but cannot override an existing base refusal. All
histories must reconstruct the original observations, and equal-best
inequivalent cumulative cosets refuse. Guarded history additionally
refuses any proposed change of the baseline coset. It can reduce
coverage, not establish that the baseline correction is logically
right. Archive confidence never bypasses exact syndrome validation.

## Qualification

Six evaluation models with 48 fresh-seeded histories each. Two toric
development models are seen-family; two chain codes and fixed5 are
family holdouts; toric33 is size holdout. Training and evaluation
seed namespaces differ; identical observation values may recur, and
same-code overlaps are reported. No fitting on evaluation labels.
Compare terminal-only, temporal OSD, geometry, global frequency,
conditional history, shuffled history and guarded history. Report
fault-class prediction (correct, incorrect, tied, unsupported),
logical outcomes, paired transitions versus geometry, support,
changed-coset and refusal counts, and resource observations.
The independent evaluator reconstructs every offered history, recomputes
its cost/class/penalty and verifies the selected coset. The tests
exhaustively compare the two class implementations on 60,073 tiny
physical histories, not an exhaustive learned-decoder optimum test.
No new native kernel: frozen joint BP and batch workers are reused,
both Python and Bun paths must match full scalar reference bytes.

QADA-304 family-blocked HMM rejection and QADA-307 negative promotion
remain preserved. QEC bounded scores and dark-state diagnostics,
INVARIANT complete semantic keys and finite falsification are pinned
static research guidance, not donor execution or proof transfer.
There is no recurrence claim from two noisy rounds, no new Markov/HMM,
no physical threshold or hardware claim, and no automatic promotion.

## Local validation

~~~sh
bun --version
uv run --no-project python scripts/qada_opt_workers.py
gprbuild -p -f -P qec_ada.gpr qec_joint_cli.adb -cargs:Ada -O2 -gnata
gprbuild -p -f -P qec_opt.gpr qec_joint_batch.adb -cargs:Ada -O2 -gnata
uv run --no-project python -m unittest discover -s tests -p test_qada405.py -v
(
    set -euo pipefail
    OUT="$(mktemp -d "$HOME/QEC-ADA-QADA405-XXXXXX")"
    uv run --no-project python scripts/qada405_qualify.py create "$OUT/receipt.json"
    uv run --no-project python scripts/qada405_qualify.py verify "$OUT/receipt.json"
    cd "$OUT"
    sha256sum receipt.json > SHA256SUMS
    sha256sum -c SHA256SUMS
    echo "$OUT"
)
~~~
