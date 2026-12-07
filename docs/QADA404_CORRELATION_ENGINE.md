# QADA-404 — THE CORRELATION ENGINE

v3.5.0 candidate. [Frozen protocol](../research/QADA404_PROTOCOL.md),
[QADA-403 owner results](../research/QADA403_OWNER_RESULTS.md).

The same perfect-initial/terminal phenomenological model is retained.
Geometry is an immutable code-bound disjoint pair map. Each round has
a cost of 6 per Pauli data event, 3 per scalar readout event, and a
discount of 5 for identical nonidentity Pauli states on a matched pair.
An isolated pair therefore costs 7 instead of 12. This is a bounded
synthetic prior; it is not a calibrated physical channel. Toric
pairs share an edge origin, chain pairs are consecutive, and fixed5
uses a declared synthetic ring. Nonmatched pairs can still be spatial
neighbors; the contrast is matched vs not matched, not distance alone.

The unmodified QADA-403 BP and affine search propose candidate histories.
An additional geometry-blind catalogue proposes zero, one-site and
same-state two-site impulses, for all unordered site pairs and times.
For each proposed data history the noisy observations uniquely determine
readout offsets; a perfect terminal match is required. A separate
physical simulator independently reconstructs the complete event
catalogue and every offered history. The three pool policies see
identical histories, changing only the scoring rule:

| Policy | Cost |
| --- | --- |
| pool_independent | Original data/readout cost |
| pool_geometry | Declared matched pair discount |
| pool_scrambled | Same discount, second endpoints cyclically permuted |

The two preceding policies (terminal_only, spacetime_osd) remain
matched baselines. Equal-best inequivalent cumulative stabilizer
cosets refuse. Search is finite, not full MAP or marginal ML;
geometry affects candidate scoring, not native BP messages.
The exact tiny-history oracle measures missed global ambiguity and
unreached minima. All cohort multiplicities are retained.

## Research sources

QEC pinned commit 27bbc798c4e38138ca5b0fff70b15c3271a1917d:
src/qec/analysis/correlated_noise_simulator.py (blob
b51e467cab20d5a3a8bab763587b336fe9a45d28, lines 1–9) explicitly
describes an analysis-only deterministic triadic contrast, not a
physical channel. docs/reports/v6_bp_stability_spectra.md (blob
04bdc8559a5b433300a1480a9ae2d7e92a742f78) treats graph spectra as
diagnostics and LLR ratios as heuristic local stability proxies.
No spectral proxy authorizes recovery here.

INVARIANT v1.0.0 commit 226899b0745d7e052647ec87baf8501feeaefe56,
tree 948f5f1c257ec4fa45996b5a10ed5fca188c715f:
docs/HUNTER.md, invariants/INV-003.md, invariants/INV-005.md and
proofs/Invariant.lean are pinned in the protocol. Hunter tests
finite explicit models, not arbitrary executable inputs; INV-003
requires complete semantic keys, INV-005 concerns exact prefix
refinement. The new finite controls test symmetric pair costs,
refute net-only and geometry-free cost keys, and refute observation-only
logical keys. No donor execution or proof transfer. No runtime donor
checkout required. The pinned files were inspected via GitHub.

## Qualification

Two tiny controls and six larger models. Development: binary/ternary
toric2x2. Family holdouts: binary/ternary chains and mixed fixed5.
Size holdout: toric3x3, explicitly not an independent family.
No fitting is performed. Each larger cohort is 48 deterministic
histories with six cases in each of eight fault classes; not IID.
Tiny controls enumerate 60,073 physical histories. All 288 sampled
histories are disjoint from those exact domains by model identity.
The protocol is public, not blinded. Native Python/Bun batch traces
are compared byte-for-byte against the frozen scalar reference.
Report matched outcomes, paired scoring transitions, costs and
resource observations without production promotion.

~~~sh
bun --version
uv run --no-project python scripts/qada_opt_workers.py
gprbuild -p -f -P qec_ada.gpr qec_joint_cli.adb -cargs:Ada -O2 -gnata
gprbuild -p -f -P qec_opt.gpr qec_joint_batch.adb -cargs:Ada -O2 -gnata
uv run --no-project python -m unittest discover -s tests -p test_qada404.py -v
(
    set -euo pipefail
    OUT="$(mktemp -d "$HOME/QEC-ADA-QADA404-XXXXXX")"
    uv run --no-project python scripts/qada404_qualify.py create "$OUT/receipt.json"
    uv run --no-project python scripts/qada404_qualify.py verify "$OUT/receipt.json"
    cd "$OUT"
    sha256sum receipt.json > SHA256SUMS
    sha256sum -c SHA256SUMS
    echo "$OUT"
)
~~~

No new Ada kernel, circuit faults, temporal correlation calibration,
arbitrary overlapping graph model, hardware threshold, formal proof,
or generalization beyond these fixed families is claimed.

The shared pool is bounded by the declared event inventory plus the
frozen temporal candidate budget; invalid histories, spectator states,
noncanonical ordering and oversized candidate pools fail closed.
