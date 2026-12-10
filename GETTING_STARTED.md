<!-- SPDX-License-Identifier: MPL-2.0 -->
# Getting started — Generation VI

[README](README.md) · [Dossier](docs/QADA610_REVOLUTION_DOSSIER.md) · [Limitations](docs/QADA610_LIMITATIONS.md)

The final target is v6.0.0; do not assume a tag exists before publication. Commands below run locally from the repository root. Use full Git history for source/archive qualification, Linux for the documented owner gate, Python 3.11+, Ada 2022 GNAT and GPRbuild. Python's standard library suffices for Generation VI. Older optional experiments have separate requirements (Bun 1.4.5, NumPy, cryptography, QuTiP, etc.); they are not runtime dependencies of the fixed native decoder.

## 1. Tooling and source identity

On Debian/Ubuntu, if needed:

```sh
sudo apt-get update
sudo apt-get install -y git gnat gprbuild
```

Install uv separately if unavailable; an installed compatible python3 can replace `uv run --no-project python`. Lean uses Elan only for formal verification (section 7). No environment activation or package install is needed for the core.

```sh
git clone https://github.com/QSOLKCB/QEC-ADA.git
cd QEC-ADA
git switch main
git pull --ff-only origin main
git rev-parse HEAD HEAD^{tree}
git status --short
uv --version
uv run --no-project python --version
gnat --version
gprbuild --version
```

For a released tag use `git switch --detach v6.0.0` only after confirming it exists. Record actual commit and tree, not a guessed tag identity. The historical qualification and original owner archive are bound to `0273f5ee7888bb2606ea4a93611ab99214401191` (tree `e5e7d60cc74327985936f3c379884fb1062c1e51`), not the dossier commit.

## 2. Native builds

```sh
gprbuild -p -P qada502.gpr -cargs:Ada -O2 -gnata
gprbuild -p -f -P qada603.gpr -cargs:Ada -O2 -gnata -gnatwe
export QADA_NATIVE="$PWD/build/bin/qec_ququart_oracle_cli"
export QADA603_NATIVE="$PWD/build/bin/qec_lattice_603_cli"
test -x "$QADA_NATIVE"
test -x "$QADA603_NATIVE"
./build/bin/qec_ququart_oracle_cli decode packed-ququart.v1 0
./build/bin/qec_lattice_603_cli transform 3 2 0 0000000000000000 0000000000000000
sha256sum "$QADA_NATIVE" "$QADA603_NATIVE"
```

The first output is `0 0`; the second is `0000000000000000 0000000000000000`. A returned -1 from the decoder represents a mathematical refusal. It is not a transport failure or physical recovery claim.

For earlier native GF(3) and ququart tools:

```sh
gprbuild -p -P qec_ada.gpr -cargs:Ada -O2 -gnata
./build/bin/qec_ada gf3 add 1 2
./build/bin/qec_ada selftest qutrit
for n in 501 503 504 505 506 507 509; do
    gprbuild -p -P "qada${n}.gpr" -cargs:Ada -O2 -gnata
done
```

For the earlier BP/joint/adaptive tools, full Bun/Python/OPT build, donor opt-ins and proof commands, use the [immutable historical guide](https://github.com/QSOLKCB/QEC-ADA/blob/0273f5ee7888bb2606ea4a93611ab99214401191/GETTING_STARTED.md). Earlier archive experiments remain available at their documented revisions.

## 3. End-to-end optional architecture

The following local example creates two historical batches with transport faults, verifies observations, and proposes a future plan with a reservation-loss guard. It does not submit the future plan.

```sh
uv run --no-project python - <<'PY'
from pathlib import Path
from dec import glass_box as g, observatory as o, revolution as v6
from routing import switchboard as sw

path = Path("build/bin/qec_ququart_oracle_cli")
native = g.Native(path, g.file_digest(path))
def plan(epoch, requests):
    return g.canonical({"schema": sw.PLAN_SCHEMA, "epoch": epoch, "requests": [
        {"id": i+1, "tick": tick, "ttl": ttl, "route": route,
         "request": g.request(syndrome).record()}
        for i, (tick, ttl, route, syndrome) in enumerate(requests)
    ]})

sources = []
for epoch in (1, 2):
    p = plan(epoch, [(0, 2, "A", 0), (2, 2, "A", 7)])
    w = sw.simulate(p, {2: "drop"})
    source, observed = o.run(p, w, native, (3, 5, 8))
    sources.append(source)

future = plan(3, [(0, 2, "B", 0), (0, 1, "A", 7)])
receipt = v6.supervise(tuple(sources), native, future)
print(receipt["guard"])
print("execution authority:", receipt["execution_authority"])
v6.verify(tuple(sources), native, future, g.canonical(receipt))
PY
```

Expected `WITHHELD_RESERVATION_LOSS`, lost ID 2, and false execution authority. The old `dec.supervisor` remains an immutable advisory laboratory; prefer `dec.revolution` when using the v6 guard. Replay executes historical requests, not future requests. Original plans, wire bytes and receipts must be retained independently.

### Standalone diagnostic and geometry use

```sh
uv run --no-project python - <<'PY'
from dec import coincidence as c, spectral_invariant as s, triple_lattice as l
values = (0, 1, None, 3) * 16
r = c.diagnose(values, 4)
c.verify(values, 4, c.canonical(r))
spectral = s.diagnose(values, 4)
s.verify(values, 4, c.canonical(spectral))
categorical_power, mask_power = s.powers(values, 4)
grid = l.pack(8, 2, list(values) + [None] * (512 - len(values)))
print(grid.identity(), l.project(grid, 3).identity())
PY
```

Missing is not zero. Smaller projections are lossy and no diagnostic is an independent vote for correction.

## 4. Focused tests

```sh
(
    set -euo pipefail
    export QADA601_NATIVE="$QADA_NATIVE" QADA602_NATIVE="$QADA_NATIVE"
    export QADA604_NATIVE="$QADA_NATIVE" QADA605_NATIVE="$QADA_NATIVE"
    export QADA606_NATIVE="$QADA_NATIVE" QADA607_NATIVE="$QADA_NATIVE"
    for n in 600 601 602 603 604 605 606 607 608 609 610; do
        uv run --no-project python -m unittest discover -s tests -p "test_qada${n}.py" -v
        uv run --no-project python -O -m unittest discover -s tests -p "test_qada${n}.py" -v
    done
)
```

Check for skips in native integration tests; a skip is not a pass. QADA-608 and QADA-609 full native experiments are separate from the short unit suites. Earlier workflows have their own dependencies and build prerequisites; see [correctness workflow](.github/workflows/validate.yml) and individual mission guides in [README](README.md).

## 5. Complete publication-source qualification

The dossier deliberately changes the root README and guide. QADA-508/509/609 historical all-blob guards cannot be run against changed front matter. Do not weaken or bypass them. On this dossier revision the dedicated gate checks the exact allowed documentation and workflow changes, all remaining protected paths and modes, proof bytes, and reexecutes the QADA-609 semantic gate. It produces a separate publication-source ZIP; the old owner archive remains bound to 0273f5e.

```sh
(
    set -euo pipefail
    OUT=$(mktemp -d "$HOME/QEC-ADA-v6-DOSSIER-XXXXXX")
    uv run --no-project python -m scripts.qada610_dossier --native "$QADA_NATIVE" --output "$OUT"
    uv run --no-project python -O -m scripts.qada610_dossier --native "$QADA_NATIVE" --output "$OUT" --verify
    git rev-parse HEAD > "$OUT/commit.txt"
    git rev-parse 'HEAD^{tree}' > "$OUT/tree.txt"
    (cd "$OUT" && sha256sum *.json *.zip *.txt > SHA256SUMS && sha256sum -c SHA256SUMS)
    echo "Dossier: $OUT"
)
```

If the original owner evidence directory is available, add `--owner-dir /absolute/path/to/archive` to both dossier commands to verify all eight original files against their recorded hashes/commit/tree. Do not confuse a fresh binary digest with an original owner digest. The verification does not authenticate timing samples or rerun timing. The new ZIP is source-only and is not the old owner ZIP.

## 6. Historical adversarial and performance replay

Use a separate immutable worktree, not a checkout that edits the current docs. The old runner requires an empty output directory and full Git history.

```sh
FROZEN=$(mktemp -d)
git worktree add --detach "$FROZEN" 0273f5ee7888bb2606ea4a93611ab99214401191
(
    set -euo pipefail
    cd "$FROZEN"
    gprbuild -p -P qada502.gpr -cargs:Ada -O2 -gnata
    NATIVE="$PWD/build/bin/qec_ququart_oracle_cli"
    OUT=$(mktemp -d "$HOME/QEC-ADA-v6-HISTORICAL-XXXXXX")
    uv run --no-project python -m scripts.qada609_release --native "$NATIVE" --output "$OUT"
    uv run --no-project python -O -m scripts.qada609_release --native "$NATIVE" --output "$OUT" --verify
    echo "Historical evidence: $OUT"
)
```

For verification of an existing historical receipt, use the exact qualified commit and same trusted executable bytes, and use its original directory with `--verify`. Never overwrite it. Remove the temporary worktree only after reviewing its content: `git worktree remove "$FROZEN"` (no force; generated files may require explicit owner cleanup). CI retains frozen QADA-508/509/609 execution against this same pre-dossier revision with artifact names distinguishing trigger from qualified source. Current-head native tests and dossier semantic replay remain separate gates.

To reproduce the statistical experiments without native decoding:

```sh
OUT=$(mktemp -d)
uv run --no-project python -m scripts.qada605_experiment --output "$OUT/coincidence.json"
uv run --no-project python -O -m scripts.qada605_experiment --verify "$OUT/coincidence.json"
uv run --no-project python -m scripts.qada606_experiment --output "$OUT/spectral.json"
uv run --no-project python -O -m scripts.qada606_experiment --verify "$OUT/spectral.json"
sha256sum "$OUT/"*.json
```

## 7. Scoped Lean proof

The root `lean-toolchain` pins Lean 4.36.0. If using Elan and the exact version is not already installed, an explicit one-time online installation is necessary:

```sh
elan toolchain list
elan toolchain install leanprover/lean4:v4.36.0
```

Once installed, the proof runs locally, with no external libraries:

```sh
(
    set -euo pipefail
    export ELAN_TOOLCHAIN=leanprover/lean4:v4.36.0
    lean --version
    lean formal/QADA608.lean
    PROOF_OUT=$(mktemp -d)
    uv run --no-project python -m scripts.qada608_proof --output "$PROOF_OUT/proof.json"
    cat "$PROOF_OUT/proof.json"
    sha256sum "$PROOF_OUT/proof.json"
)
```

The runner prints NOT_RUN if Lean is absent, FAIL on a failed tool invocation, PASS only on actual Lean acceptance. The original owner failure was at `lean --version`, not theorem elaboration. The same source hash subsequently passed. Both proof receipts are preserved. Implementation refinement is not established. GNATprove is a separate historical proof lane; see [SPARK guide](spark/README.md) and [proof workflow](.github/workflows/proof.yml).

## 8. Offline documentation and release

```sh
uv run --no-project python scripts/qecada.py verify
uv run --no-project python scripts/qecada.py docs list --json
uv run --no-project python scripts/qecada.py gui
```

The GUI is an offline educational/reference interface, not an Ada runtime. For all mission-specific commands follow the [mission table](README.md). Read the [dossier](docs/QADA610_REVOLUTION_DOSSIER.md), [negative register](docs/QADA610_LIMITATIONS.md) and [release notes draft](docs/RELEASE_NOTES_V6.md) before tagging. Preserve both old and new source receipts. Exact-head CI and explicit owner publication approval are required; no production promotion or automatic release.
