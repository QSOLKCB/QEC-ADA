<!-- SPDX-License-Identifier: MPL-2.0 -->
# Getting started with QEC-ADA v4.0.0

[README](README.md) · [Published release](https://github.com/QSOLKCB/QEC-ADA/releases/tag/v4.0.0) · [Documentation index](docs/README.md)

This guide targets a real Git checkout of the published release on Linux.
Commands are grouped by purpose: run the section you need, not the entire
document as one script. The native CLI and offline GUI have simpler
requirements than full qualification. Historical research lanes are optional
and retain their own tool requirements, scope and receipt formats.

## Contents

- [Toolchain](#1-toolchain) · [Clone and pin](#2-clone-and-pin) · [Build](#3-build-every-native-project)
- [Native and Python examples](#4-run-the-native-decoder-and-python-api) · [Offline GUI](#5-offline-docs-and-gui)
- [Tests](#6-focused-regression-suites) · [Final qualification](#7-final-release-qualification-accelerated) · [A/B benchmarks](#8-original-runner-and-ab-benchmarks)
- [Individual Generation IV milestones](#9-individual-generation-iv-milestones) · [SPARK](#10-scoped-spark-proofs) · [Donor audits](#11-knowledge-excavation-and-pinned-donors)
- [Troubleshooting](#12-troubleshooting) · [Earlier README commands](#13-historical-command-catalogue) · [Generations I–III recipes](#14-historical-milestone-recipes)

## 1. Toolchain

On Debian/Ubuntu, install the system build prerequisites. Use a GNAT with
Ada 2022 support (owner validation used GNAT 14.3.0) and compatible GPRbuild.
Install [uv](https://docs.astral.sh/uv/) and [Bun](https://bun.com/) using
their official installation instructions if not already present. Full
qualification pins Bun to 1.4.5. GNATprove 16.1.0 was used by the separate
proof CI, not required for ordinary execution.


```bash
sudo apt-get update
sudo apt-get install -y git gnat gprbuild python3 time
git --version
gnat --version
gprbuild --version
uv --version
uv run --no-project python --version
bun --version
test "$(bun --version)" = "1.4.5"
command -v gnatprove || true
```

Use Python 3.11+ for current research tools; a compatible installed
`python3` may replace `uv run --no-project python`. The core has no Python
package installation requirement. Optional historical donor and trust lanes
explicitly use NumPy or cryptography. No Node/npm, Docker or GPU required.
Linux-specific evidence publication uses procfs, POSIX permissions and
flock. Windows users can build the original native CLI with compatible
tools and invoke `build\\bin\\qec_ada.exe`; full Linux qualification
portability is not asserted.

## 2. Clone and pin


```bash
git clone https://github.com/QSOLKCB/QEC-ADA.git
cd QEC-ADA
git switch --detach v4.0.0
git rev-parse HEAD HEAD^{tree}
git status --short
test "$(git rev-parse HEAD)" = "ff1762f147826b9e37841fadb5018742cb462758"
test "$(git rev-parse HEAD^{tree})" = "5feebe9f99f67b1ed170e721f01ce84c3e7f9cca"
```

This guide is published on main after the release. It need not exist in the
tagged checkout. To work on current main instead, use `git switch main`
and `git pull --ff-only origin main`, record its actual commit/tree and
generate fresh evidence. Never move the release tag or verify historical
source-bound receipts against another revision.

## 3. Build every native project


```bash
gprbuild -p -f -P qec_ada.gpr -cargs:Ada -O2 -gnata
uv run --no-project python scripts/qada_opt_workers.py
gprbuild -p -f -P qec_opt.gpr -cargs:Ada -O2 -gnata
gprbuild -p -f -P qec_release.gpr -cargs:Ada -O2 -gnata
ls -1 build/bin
```

The first project builds the historical and current native mains:
`qec_ada`, `qec_research`, `qec_scale`, `qec_algebra`,
`qec_toric_cli`, `qec_proof_probe`, `qec_binary_cli`,
`qec_trust_cli`, `qec_perf`, `qec_fault_lab`, `qec_dixon_cli`,
`qec_tomo_cli`, `qec_hilbert_cli`, `qec_zero_router_cli`,
`qec_codec_cli`, `qec_resilient_cli`, `qec_adaptive_cli`,
`qec_decoder_cli`, `qec_bp_cli` and `qec_joint_cli`.
The OPT project builds `qec_bp_batch` and `qec_joint_batch`;
the release project builds `qec_history_cost_probe`.

For final QADA-406/OPT-002 only, a shorter build is sufficient:


```bash
uv run --no-project python scripts/qada_opt_workers.py
gprbuild -p -f -P qec_ada.gpr qec_joint_cli.adb -cargs:Ada -O2 -gnata
gprbuild -p -f -P qec_opt.gpr qec_joint_batch.adb -cargs:Ada -O2 -gnata
gprbuild -p -f -P qec_release.gpr -cargs:Ada -O2 -gnata
test -x build/bin/qec_joint_cli
test -x build/bin/qec_joint_batch
test -x build/bin/qec_history_cost_probe
./build/bin/qec_history_cost_probe
```

See [CLI guide](cli/README.md), [decoder interface](docs/QADA400_DECODER_INTERFACE.md),
[BP](docs/QADA401_BELIEF_PROPAGATION.md) and [joint](docs/QADA402_JOINT_DECODER.md).
Raw factor CLIs are bounded message engines, not independent quantum-code
admission commands.

## 4. Run the native decoder and Python API

After the full build:


```bash
./build/bin/qec_ada --help
./build/bin/qec_ada --version
./build/bin/qec_ada gf3 add 1 2
./build/bin/qec_ada gf3 mul 2 2
./build/bin/qec_ada gf3 neg 1
./build/bin/qec_ada syndrome 1 2 1 2 0 1
./build/bin/qec_ada selftest qutrit
./build/bin/qec_ada qutrit decode 10000 00000
./build/bin/qec_ada qutrit lookup 0002
./build/bin/qec_ada selftest config
./build/bin/qec_ada config decode 2 10 01 0010 0001
./build/bin/qec_toric_cli inspect 3 3
./build/bin/qec_toric_cli lookup 3 3 000000000000000000
./build/bin/qec_ada route 1 2 0 1 0101 0011 1010
```

The three-term syndrome demonstration is not a general decoder. FOUND
means syndrome-consistent correction, not guaranteed logical recovery.

### Adaptive exact: zero and nonzero observations


```bash
uv run --no-project python - <<'PY'
from dec.models import toric
from dec.geometry import Decoder as GeometryDecoder, consecutive
from dec.spacetime import Observation
from dec.adaptive import Decoder

code = toric(2, 2)
zero = (0,) * len(code.rows)
decoder = Decoder(GeometryDecoder(code, consecutive(code)))

for obs in (
    Observation((zero, zero), zero),
    Observation(((1,) + zero[1:], zero), zero),
):
    result, detail = decoder.decode(obs, backend="native")
    print(result.record())
    print(detail)
PY
```

Only the completely zero observation takes the shortcut. The second
example has nonzero noisy readout and zero terminal, so it takes the full
route and may refuse. Use backend="reference" for the scalar Python factor
reference if desired.

### Exact small oracle, split BP and joint OSD


```bash
uv run --no-project python - <<'PY'
from dec.models import fixed, inventory
from dec import PreparedDecoder
from dec.bp import decode
from dec.joint_search import Decoder

code = fixed()
target = (0,) * len(code.rows)
print(PreparedDecoder(code, "exact_small").decode(target).record())
print(Decoder(code).decode(target, policy="joint_osd")[0].record())
css = inventory()[3]
print(decode(css, (0,) * len(css.rows), policy="native")[0].record())
PY
```

The split BP example requires the full native build. Exact-small
enumeration is limited to the documented admitted code sizes.

### Experimental consensus


```bash
uv run --no-project python - <<'PY'
from dec.models import toric
from dec.geometry import Decoder as GeometryDecoder, consecutive
from dec.spacetime import Observation
from dec.adaptive import Decoder
from dec.persistence_eval import train

code = toric(2, 2)
row = (0,) * len(code.rows)
archive = train()
decoder = Decoder(GeometryDecoder(code, consecutive(code)), archive)
result, detail = decoder.decode(
    Observation((row, row), row), policy="adaptive_consensus")
print(result.record(), detail)
PY
```

This uses the frozen historical training fixture, not online learning.
Consensus retains an equivalent geometry correction or refuses;
it is experimental and not promoted.

## 5. Offline docs and GUI


```bash
uv run --no-project python scripts/qecada.py status
uv run --no-project python scripts/qecada.py docs list --json
uv run --no-project python scripts/qecada.py docs search decoder
uv run --no-project python scripts/qecada.py docs show architecture/INVARIANTS.md
uv run --no-project python scripts/qecada.py verify
uv run --no-project python scripts/qecada.py gui
```

Alternatively open [gui/index.html](gui/index.html) directly in a browser.
The GUI browses local documents and demonstrates GF(3); it does not run
Ada code or prove programs. [GUI guide](docs/GUI.md).

## 6. Focused regression suites

Build all three projects before running all Generation IV suites:


```bash
(
    set -euo pipefail
    test "$(bun --version)" = "1.4.5"
    for n in 400 401 402 403 404 405 406; do
        uv run --no-project python -W always::ResourceWarning \
            -m unittest discover -s tests -p "test_qada${n}.py" -v
    done
    for n in 001 002; do
        uv run --no-project python -W always::ResourceWarning \
            -m unittest discover -s tests -p "test_qada_opt${n}.py" -v
    done
    bun test tests/qada_opt001.test.js
)
```

For the final path only:


```bash
uv run --no-project python -W always::ResourceWarning \
    -m unittest discover -s tests -p test_qada406.py -v
uv run --no-project python -W always::ResourceWarning \
    -m unittest discover -s tests -p test_qada_opt002.py -v
```

Expect 14 and 11 tests respectively, with zero skips for full final
qualification. Broader historical suites:


```bash
uv run --no-project python -m unittest discover -s tests -v
```

Some historical suites need additional pinned donors or optional packages.
A skipped test is not a pass. The [correctness workflow](.github/workflows/validate.yml)
defines the separate jobs, dependencies and explicit native prerequisites.

## 7. Final release qualification (accelerated)

The original QADA-406 runner is frozen; OPT-002 is the accelerated
qualification-only path. Use the same runner to create and verify a receipt.
Progress is on stderr, digest on stdout. Both operations execute the full
experiment; source identities and native parity are checked.

Run from the root of the pinned clean checkout. The following creates an
exclusive owner-controlled evidence directory, retains time/RSS and
environment, and seals the evidence. No existing receipt is overwritten.


```bash
(
    set -euo pipefail
    set -o noclobber
    test "$(git rev-parse HEAD)" = "ff1762f147826b9e37841fadb5018742cb462758"
    test "$(git rev-parse HEAD^{tree})" = "5feebe9f99f67b1ed170e721f01ce84c3e7f9cca"
    test -z "$(git status --porcelain)"
    test "$(bun --version)" = "1.4.5"
    test -x build/bin/qec_joint_cli
    test -x build/bin/qec_joint_batch
    test -x build/bin/qec_history_cost_probe

    OUT="$(mktemp -d "$HOME/QEC-ADA-v4.0.0-FINAL-$(date +%Y%m%d-%H%M%S)-XXXXXX")"
    echo "Evidence: $OUT"

    /usr/bin/time -v -o "$OUT/create.time" \
        uv run --no-project python scripts/qada_opt002.py create "$OUT/receipt.json"
    /usr/bin/time -v -o "$OUT/verify.time" \
        uv run --no-project python scripts/qada_opt002.py verify "$OUT/receipt.json"

    {
        git rev-parse HEAD HEAD^{tree}
        bun --version
        uv --version
        uv run --no-project python --version
        gnat --version
        gprbuild --version
        uname -a
        sha256sum build/bin/qec_joint_cli build/bin/qec_joint_batch \
                  build/bin/qec_history_cost_probe
    } > "$OUT/environment.txt"

    cd "$OUT"
    sha256sum receipt.json environment.txt create.time verify.time > SHA256SUMS
    sha256sum -c SHA256SUMS
    echo "VALIDATED EVIDENCE: $OUT"
)
```

On later main, establish and record the intended commit/tree and adapt the
two expected values. Do not change sources or binaries during qualification.
If interrupted, preserve any published receipt and use a fresh directory
for a new run.

### Inspect the receipt without rerunning

Set OUT to the exact printed directory:


```bash
OUT="/absolute/path/to/your/printed/evidence-directory"
uv run --no-project python - "$OUT/receipt.json" <<'PY'
import hashlib
import json
import sys
from pathlib import Path

path = Path(sys.argv[1])
r = json.loads(path.read_text())
result = r["result"]
print("Receipt SHA-256:", hashlib.sha256(path.read_bytes()).hexdigest())
print("Result SHA-256:", r["result_sha256"])
print("Correctness:", result["correctness"])
print("Promotion:", result["promotion"])
print("Proof:", result["proof"])
print("Optimization:", json.dumps(r["optimization"], indent=2))
expected = "21a5796682ca4029936824ed3cfc6277efdb76e710731c547e91dba33a69b3d1"
print("Owner release result digest matched:", r["result_sha256"] == expected)
for name, model in result["models"].items():
    print("\n", name, model["family_group"])
    for policy, record in model["cohort"]["aggregate"].items():
        c = record["counts"]
        print(policy, c.get("STABILIZER_EQUIVALENT_SUCCESS", 0),
              c.get("NONTRIVIAL_LOGICAL", 0), c.get("DETECTED_UNRESOLVED", 0))
PY
(cd "$OUT" && sha256sum -c SHA256SUMS)
```

Expected correctness: MATCHED_ADAPTIVE_RELEASE_CANDIDATE_PASS.
The receipt retains DEFERRED promotion and SEPARATE_CI_REQUIRED proof
status; successful proof evidence is separate. The owner result hash
includes runtime/binary identities and may differ on another build.
The same-runtime comparison below is the appropriate differential test.

## 8. Original runner and A/B benchmarks


```bash
(
    set -euo pipefail
    OUT="$(mktemp -d "$HOME/QEC-ADA-original-XXXXXX")"
    uv run --no-project python scripts/qada406_qualify.py create "$OUT/receipt.json"
    uv run --no-project python scripts/qada406_qualify.py verify "$OUT/receipt.json"
    (cd "$OUT" && sha256sum receipt.json > SHA256SUMS && sha256sum -c SHA256SUMS)
    echo "$OUT"
)
```

The original runner is silent until completion; interrupting it is not a
failed mathematical test.

### OPT-002 comparison


```bash
(
    set -euo pipefail
    OUT="$(mktemp -d "$HOME/QEC-ADA-OPT002-AB-XXXXXX")"
    uv run --no-project python scripts/qada_opt002.py compare --repeat 2 > "$OUT/comparison.json"
    uv run --no-project python - "$OUT/comparison.json" <<'PY'
import json, sys
from pathlib import Path
r = json.loads(Path(sys.argv[1]).read_text())
assert r["equivalence"] == "COMPLETE_RESULT_BYTES_MATCH"
for key in ("analyze_ns", "search_ns"):
    a = r["medians_ns"]["reference"][key]
    b = r["medians_ns"]["optimized"][key]
    print(key, "reference s:", a/1e9, "optimized s:", b/1e9,
          "reduction %:", 100*(a-b)/a if a else None)
print(r["work"])
PY
    (cd "$OUT" && sha256sum comparison.json > SHA256SUMS && sha256sum -c SHA256SUMS)
    echo "$OUT"
)
```

Use --repeat 1 for one pair, --repeat 3 for three alternating pairs.
Analysis timings exclude source snapshot overhead.

### OPT-001 batch ladder

Requires BP and joint one-shot and batch executables (full build).

```bash
(
    set -euo pipefail
    OUT="$(mktemp -d "$HOME/QEC-ADA-OPT001-XXXXXX")"
    uv run --no-project python scripts/qada_opt_workers.py
    uv run --no-project python scripts/qada_opt001.py create "$OUT/receipt.json"
    uv run --no-project python scripts/qada_opt001.py verify "$OUT/receipt.json"
    (cd "$OUT" && sha256sum receipt.json > SHA256SUMS && sha256sum -c SHA256SUMS)
    echo "$OUT"
)
```

[OPT-001 guide](docs/QADA_OPT001_TOOLCHAIN.md) · [OPT-002 guide](docs/QADA_OPT002_QUALIFICATION.md).

## 9. Individual Generation IV milestones

After the full build, each frozen qualifier can be run separately. The
loop below creates fresh receipts for all six preceding milestones; select
one number if only one experiment is needed.


```bash
(
    set -euo pipefail
    for n in 400 401 402 403 404 405; do
        OUT="$(mktemp -d "$HOME/QEC-ADA-QADA${n}-XXXXXX")"
        uv run --no-project python "scripts/qada${n}_qualify.py" create "$OUT/receipt.json"
        uv run --no-project python "scripts/qada${n}_qualify.py" verify "$OUT/receipt.json"
        (cd "$OUT" && sha256sum receipt.json > SHA256SUMS && sha256sum -c SHA256SUMS)
        echo "QADA-$n: $OUT"
    done
)
```

Read the individual guides for capacities, priors and experimental limits:
- [400 — Interface](docs/QADA400_DECODER_INTERFACE.md)
- [401 — BP](docs/QADA401_BELIEF_PROPAGATION.md)
- [402 — Joint](docs/QADA402_JOINT_DECODER.md)
- [403 — Spacetime](docs/QADA403_SPACETIME_DECODER.md)
- [404 — Geometry](docs/QADA404_CORRELATION_ENGINE.md)
- [405 — Persistence](docs/QADA405_PERSISTENT_DECODER.md)
- [406 — Adaptive](docs/QADA406_ADAPTIVE_DECODER.md)

## 10. Scoped SPARK proofs

Use compatible GNATprove (proof CI pins 16.1.0); compiling Ada does not
discharge formal obligations. Retain source identity and strict proof log.


```bash
(
    set -euo pipefail
    OUT="$(mktemp -d "$HOME/QEC-ADA-SPARK-XXXXXX")"
    git rev-parse HEAD HEAD^{tree} > "$OUT/source.txt"
    sha256sum dec/qec_history_cost.ad[sb] spark/qec_history_cost.gpr >> "$OUT/source.txt"
    gnatprove --version > "$OUT/tool.txt"
    gnatprove -P spark/qec_history_cost.gpr -u qec_history_cost.adb \
        --mode=all --level=2 --report=all --checks-as-errors=on \
        --warnings=error --output=oneline -f 2>&1 | tee "$OUT/report.txt"
    (cd "$OUT" && sha256sum source.txt tool.txt report.txt > SHA256SUMS && sha256sum -c SHA256SUMS)
    echo "$OUT"
)
```

Original field and production proofs:

```bash
sh scripts/prove_spark.sh
OUT="$(mktemp -d "$HOME/QEC-ADA-QADA103-XXXXXX")"
uv run --no-project python scripts/prove_qada103.py --output "$OUT/proof"
```

All historical proof invocations are in [proof.yml](.github/workflows/proof.yml)
and [SPARK guide](spark/README.md). These proofs apply only to the analyzed
units and contracts, not the entire adaptive decoder.

## 11. Knowledge excavation and pinned donors

Static catalogue, no downloads required:

```bash
uv run --no-project python scripts/qada_mine.py status
uv run --no-project python scripts/qada_mine.py dossier QADA-406
uv run --no-project python scripts/qada_mine.py discover "decoder osd"
uv run --no-project python scripts/qada_mine.py discover "dark state"
```

Optional source audit needs an exact pinned donor checkout. The following
uses the network only to obtain the donor. Do not switch an actively used
donor checkout or execute donor code for static inspection.


```bash
DONOR_ROOT="$(mktemp -d "$HOME/QEC-ADA-donors-XXXXXX")"
git clone https://github.com/QSOLKCB/QEC.git "$DONOR_ROOT/QEC"
git -C "$DONOR_ROOT/QEC" switch --detach 27bbc798c4e38138ca5b0fff70b15c3271a1917d
git -C "$DONOR_ROOT/QEC" rev-parse HEAD HEAD^{tree}
test "$(git -C "$DONOR_ROOT/QEC" rev-parse HEAD^{tree})" = "256aa5a6bc60105ff5bd634ba3ecc6c0947262d9"

(
    set -euo pipefail
    set -o noclobber
    OUT="$(mktemp -d "$HOME/QEC-ADA-MINE-XXXXXX")"
    uv run --no-project python scripts/qada_mine.py symbols \
        --donor "$DONOR_ROOT/QEC" src/qec_qldpc_codes.py
    uv run --no-project python scripts/qada_mine.py audit --donor "$DONOR_ROOT/QEC" > "$OUT/audit.json"
    uv run --no-project python scripts/qada_mine.py verify --donor "$DONOR_ROOT/QEC" "$OUT/audit.json"
    uv run --no-project python scripts/qada_mine401.py audit --donor "$DONOR_ROOT/QEC" > "$OUT/audit401.json"
    uv run --no-project python scripts/qada_mine401.py verify --donor "$DONOR_ROOT/QEC" "$OUT/audit401.json"
    (cd "$OUT" && sha256sum audit.json audit401.json > SHA256SUMS && sha256sum -c SHA256SUMS)
    echo "$OUT"
)
```

[Excavation guide](research/mine/README.md) · [QADA401 dossier](research/mine/QADA401_EXCAVATION.md).
INVARIANT v1.0.0 is a static research companion, not a required executable
dependency. The historical Phase 1G/H/I lanes have their own source pins,
licenses and explicit opt-ins.

## 12. Troubleshooting

| Symptom | Action |
| --- | --- |
| Missing native executable | Build the appropriate GPR project in section 3. |
| Bun version mismatch | Use the pinned 1.4.5 toolchain. |
| Source differs / stale receipt | Check commit/tree; verify at the original checkout or create fresh evidence. |
| Receipt destination exists | Preserve it; make a fresh directory. |
| Silent original runner | Use OPT-002 stderr progress. |
| AMBIGUOUS / UNRESOLVED | Valid bounded decoder dispositions; not automatically defects. |
| Missing GNATprove | Separate correctness and proof; inspect the CI report. |
| Optional donor missing | Use static catalogue or the pinned donor instructions. |

Retain commit/tree, runtime, native hashes, receipt digest, replay result
and environment. Do not overwrite historical evidence.

## 13. Historical command catalogue

These are the former README's original shell examples, retained for
discoverability, not a single installer. The
[original README at v4.0.0](https://github.com/QSOLKCB/QEC-ADA/blob/v4.0.0/README.md)
and linked historical guides explain the research results and limitations.

Use fresh owner-controlled output paths instead of fixed /tmp examples.
Phase 1F consumes a Phase 1E receipt. Literal /path/to/... values are
placeholders for separately pinned donors: read
[Phase 1G](docs/PHASE1G_QEC_CSS_FAMILY.md),
[Phase 1H](docs/PHASE1H_EXTERNAL_CSS.md) and
[Phase 1I](docs/PHASE1I_CSS_PAULI_LOGICAL.md) before running them.
The donor execution flags are deliberate opt-ins; do not execute unreviewed
donor code. NumPy and cryptography are optional historical dependencies.

### Build the native CLI

```bash
gprbuild -p -P qec_ada.gpr
./build/bin/qec_ada --help
./build/bin/qec_ada gf3 add 1 2
./build/bin/qec_ada gf3 mul 2 2
./build/bin/qec_ada syndrome 1 2 1 2 0 1
```

```bash
./build/bin/qec_ada selftest qutrit
./build/bin/qec_ada qutrit decode 10000 00000
./build/bin/qec_ada qutrit lookup 0002
./build/bin/qec_ada route 1 2 0 1 0101 0011 1010
```

### Portable docs CLI

```bash
uv run --no-project python scripts/qecada.py status
uv run --no-project python scripts/qecada.py docs search qutrit
uv run --no-project python scripts/qecada.py docs list --json
uv run --no-project python scripts/qecada.py docs show QUTRIT_HARMONIC_QEC.md
uv run --no-project python scripts/qecada.py verify
uv run --no-project python scripts/qecada.py gui
```

### Phase 1B — Configurable stabilizer-code pilot

```bash
./build/bin/qec_ada selftest config
./build/bin/qec_ada config decode 2 10 01 0010 0001
```

### Phase 1C — Observational SPECTRAL/Tanner + deterministic Strowger

```bash
gprbuild -p -P qec_ada.gpr
./build/bin/qec_research tanner 2 1100 0012
./build/bin/qec_research strowger 1020 3333 1100 0100 0010 none
```

### SPECTRAL export, 24-bit sonification and Strowger receipt replay

```bash
uv run --no-project python scripts/tanner_spectral_export.py \
  2 1100 0012 --output /tmp/qecada-tanner.json
uv run --no-project python scripts/tanner_sonify.py \
  2 1100 0012 --wav /tmp/qecada-tanner.wav \
  --manifest /tmp/qecada-tanner-audio.json

uv run --no-project python scripts/strowger_receipt.py create \
  /tmp/qecada-route.json 1020 3333 1100 0100 0010 none \
  --request-id demo-001
uv run --no-project python scripts/strowger_receipt.py verify \
  /tmp/qecada-route.json
```

### Phase 1D — Sparse non-backtracking spectral observatory

```bash
./build/bin/qec_research spectral 2 1100 0012
./build/bin/qec_research spectral 3 111000 000111
```

### Auditable spectral observation

```bash
uv run --no-project python scripts/nb_spectral_export.py create \
  /tmp/qecada-nb-k23.json 3 111000 000111
uv run --no-project python scripts/nb_spectral_export.py verify \
  /tmp/qecada-nb-k23.json
```

### Phase 1E — Scaled sparse spectral observatory and controlled BP validation

```bash
gprbuild -p -P qec_ada.gpr
uv run --no-project python scripts/phase1e_experiment.py run \
  /tmp/qecada-phase1e.json --graphs 20 --trials 12 \
  --variables 32 --checks 24 --seed qecada-phase1e-001
uv run --no-project python scripts/phase1e_experiment.py verify \
  /tmp/qecada-phase1e.json
```

### Phase 1F — Graph-cluster uncertainty and pinned QEC BP comparison

```bash
uv run --no-project python scripts/phase1f_blocked_inference.py create \
  /tmp/qecada-phase1e.json /tmp/qecada-phase1f-blocked.json --resamples 512
uv run --no-project python scripts/phase1f_blocked_inference.py verify \
  /tmp/qecada-phase1e.json /tmp/qecada-phase1f-blocked.json
```

### Phase 1G — Pinned QEC CSS code-family evaluation

```bash
gprbuild -p -P qec_ada.gpr
uv run --no-project --with numpy==1.26.4 python \
  scripts/phase1g_pinned_css.py create /tmp/qecada-css.json \
  --donor /path/to/pinned/QEC --execute-pinned-donor
uv run --no-project --with numpy==1.26.4 python \
  scripts/phase1g_pinned_css.py verify /tmp/qecada-css.json \
  --donor /path/to/pinned/QEC --execute-pinned-donor
```

### Phase 1H — Independent, source-pinned QLDPC parity matrices

```bash
gprbuild -p -P qec_ada.gpr
uv run --no-project --with numpy==1.26.4 python \
  scripts/phase1h_external_css.py create /tmp/qecada-phase1h.json \
  --simula /path/to/pinned/nisqec \
  --explicit /path/to/pinned/explicit-qldpc \
  --qec /path/to/pinned/QEC --execute-pinned-qec

uv run --no-project --with numpy==1.26.4 python \
  scripts/phase1h_external_css.py verify /tmp/qecada-phase1h.json \
  --simula /path/to/pinned/nisqec \
  --explicit /path/to/pinned/explicit-qldpc \
  --qec /path/to/pinned/QEC --execute-pinned-qec
```

### Phase 1I — Ideal-syndrome CSS Pauli and exact logical faults

```bash
gprbuild -p -P qec_ada.gpr
uv run --no-project python scripts/phase1i_experiment.py create \
  /tmp/qecada-phase1i.json \
  --simula /path/to/pinned/nisqec \
  --explicit /path/to/pinned/explicit-qldpc
uv run --no-project python scripts/phase1i_experiment.py verify \
  /tmp/qecada-phase1i.json \
  --simula /path/to/pinned/nisqec \
  --explicit /path/to/pinned/explicit-qldpc
```

## 14. Historical milestone recipes

These guides remain the authoritative scope and prerequisite descriptions.
- [INV-TOMO-002](docs/INV-TOMO-002.md)
- [QADA101 ALGEBRAIC FOUNDATION](docs/QADA101_ALGEBRAIC_FOUNDATION.md)
- [QADA102 TORIC ENGINE](docs/QADA102_TORIC_ENGINE.md)
- [QADA103 PROOF DISCIPLINE](docs/QADA103_PROOF_DISCIPLINE.md)
- [QADA104 CORRELATED DECODER](docs/QADA104_CORRELATED_DECODER.md)
- [QADA105 TRUSTED EVIDENCE](docs/QADA105_TRUSTED_EVIDENCE.md)
- [QADA106 PERFORMANCE OBSERVATORY](docs/QADA106_PERFORMANCE_OBSERVATORY.md)
- [QADA200 BRIDGE](docs/QADA200_BRIDGE.md)
- [QADA201 SELF CORRECTING KERNEL](docs/QADA201_SELF_CORRECTING_KERNEL.md)
- [QADA202 DIXON ENGINE](docs/QADA202_DIXON_ENGINE.md)
- [QADA203 HILBERT NETWORK](docs/QADA203_HILBERT_NETWORK.md)
- [QADA204 ZERO DIVISOR ROUTER](docs/QADA204_ZERO_DIVISOR_ROUTER.md)
- [QADA205 COMPRESSION DISCIPLINE](docs/QADA205_COMPRESSION_DISCIPLINE.md)
- [QADA206 RELEASE AUDIT](docs/QADA206_RELEASE_AUDIT.md)
- [QADA206 RESILIENT QUANTUM KERNEL](docs/QADA206_RESILIENT_QUANTUM_KERNEL.md)
- [QADA300 PERSISTENCE LAB](docs/QADA300_PERSISTENCE_LAB.md)
- [QADA301 COMPENSATOR](docs/QADA301_COMPENSATOR.md)
- [QADA302 DIRAC BRIDGE](docs/QADA302_DIRAC_BRIDGE.md)
- [QADA303 RAINBOW ARCHIVE](docs/QADA303_RAINBOW_ARCHIVE.md)
- [QADA304 HIDDEN STATE](docs/QADA304_HIDDEN_STATE.md)
- [QADA305 NEWTON ENGINE](docs/QADA305_NEWTON_ENGINE.md)
- [QADA306 ADAPTIVE KERNEL](docs/QADA306_ADAPTIVE_KERNEL.md)
- [QADA307 RELEASE AUDIT](docs/QADA307_RELEASE_AUDIT.md)


### Generation I — algebra, toric, correlation and trust

After the full native build, the following are the bounded algebra and
toric command examples from the QADA-101/102 guides.

```bash
./build/bin/qec_algebra rank 3 120 210
./build/bin/qec_algebra contains 3 210 120
./build/bin/qec_algebra circuit 3 2 2 forward sum 0 1 1 -1 2
./build/bin/qec_toric_cli inspect 3 3
./build/bin/qec_toric_cli syndrome 3 3 opt 100000000000000000 000000000000000000
./build/bin/qec_toric_cli lookup 3 3 000000000000000000
./build/bin/qec_toric_cli classify 3 3 000000000000000000 000000000000000000
./build/bin/qec_proof_probe
uv run --no-project python -m unittest discover -s tests -p test_qada101.py -v
uv run --no-project python -m unittest discover -s tests -p test_qada102.py -v
```

QADA-104 is the historical unpromoted correlation experiment. Supply the
Phase 1I baseline and the exact NISQEC and Explicit QLDPC donor checkouts
described in its guide.

```bash
(
    set -euo pipefail
    OUT="$(mktemp -d "$HOME/QEC-ADA-QADA104-XXXXXX")"
    BASELINE="/absolute/path/to/phase1i/receipt.json"
    SIMULA="/absolute/path/to/pinned/nisqec"
    EXPLICIT="/absolute/path/to/pinned/explicit-qldpc"
    uv run --no-project python -m unittest discover -s tests -p test_qada104.py -v
    uv run --no-project python scripts/qada104_experiment.py create "$OUT/receipt.json" \
        --baseline "$BASELINE" --simula "$SIMULA" --explicit "$EXPLICIT"
    uv run --no-project python scripts/qada104_experiment.py verify "$OUT/receipt.json" \
        --baseline "$BASELINE" --simula "$SIMULA" --explicit "$EXPLICIT"
    echo "$OUT"
)
```

The QADA-105 trust test explicitly uses cryptography. The original
reference guide and CI define its separate evidence and proof scope.

```bash
gprbuild -p -P qec_ada.gpr qec_trust_cli.adb
uv run --no-project --with cryptography python -m unittest discover -s tests -p test_qada105.py -v
```

QADA-106 performance observatory:

```bash
(
    set -euo pipefail
    OUT="$(mktemp -d "$HOME/QEC-ADA-QADA106-XXXXXX")"
    uv run --no-project python scripts/qada106_observatory.py measure "$OUT/receipt.json"
    uv run --no-project python -m unittest discover -s tests -p test_qada106.py -v
    uv run --no-project python scripts/qada106_observatory.py verify "$OUT/receipt.json"
    echo "$OUT"
)
```

### Generation II — bridge and resilience laboratories

QADA-200 verifies its source-bound bridge fixtures. For the optional
separate donor-byte audit, supply the exact companion and interface
checkouts from the [bridge guide](docs/QADA200_BRIDGE.md).

```bash
(
    set -euo pipefail
    uv run --no-project python scripts/verify_qada200_sources.py
    uv run --no-project python -m unittest discover -s tests -p test_qada200.py -v
    OUT="$(mktemp -d "$HOME/QEC-ADA-QADA200-XXXXXX")"
    uv run --no-project python scripts/qada200_bridge.py create \
        fixtures/qada200/context.json fixtures/qada200/continue.json "$OUT/receipt.json"
    uv run --no-project python scripts/qada200_bridge.py verify \
        fixtures/qada200/context.json fixtures/qada200/continue.json "$OUT/receipt.json"
    echo "$OUT"
)
```

```bash
uv run --no-project python scripts/verify_qada200_sources.py \
    --companion /path/to/QuantumSphere-Unfold \
    --interface /path/to/qam-framework-interface
```

After building all native mains, the following pairs the documented test
and receipt commands for QADA-201–205, INV-TOMO-002 and QADA-206. Run a
single row or the whole optional sequence. These are classical computation
fault, tomography and routing experiments, not quantum hardware tests.

```bash
(
    set -euo pipefail
    while read -r milestone script testfile; do
        OUT="$(mktemp -d "$HOME/QEC-ADA-$milestone-XXXXXX")"
        uv run --no-project python -m unittest discover -s tests -p "$testfile" -v
        uv run --no-project python "scripts/$script" create "$OUT/receipt.json" \
            --observations "$OUT/observations.json"
        uv run --no-project python "scripts/$script" verify "$OUT/receipt.json"
        (cd "$OUT" && sha256sum receipt.json observations.json > SHA256SUMS && sha256sum -c SHA256SUMS)
        echo "$milestone: $OUT"
    done <<'LANES'
QADA201 qada201_fault_lab.py test_qada201.py
QADA202 qada202_experiment.py test_qada202.py
INV-TOMO-002 inv_tomo002.py test_inv_tomo002.py
QADA203 qada203_network.py test_qada203.py
QADA204 qada204_router.py test_qada204.py
QADA205 qada205_compression.py test_qada205.py
QADA206 qada206_integrated.py test_qada206.py
LANES
)
```

QADA-206 also provides a separate local journal demonstration:

```bash
(
    set -euo pipefail
    OUT="$(mktemp -d "$HOME/QEC-ADA-QADA206-journal-XXXXXX")"
    uv run --no-project python scripts/qada206_integrated.py init "$OUT/research.sqlite3"
    uv run --no-project python scripts/qada206_integrated.py resume "$OUT/research.sqlite3"
    echo "$OUT"
)
```

### Generation III — historical inference and release audit

Diagnostic inspections:

```bash
uv run --no-project python scripts/qada300_persistence.py inspect 010101010101
uv run --no-project python scripts/qada301_compensator.py inspect 012012
uv run --no-project python scripts/qada305_newton.py summary
```

Source-bound experiments (all native mains built for QADA-306/307):

```bash
(
    set -euo pipefail
    while read -r milestone script; do
        OUT="$(mktemp -d "$HOME/QEC-ADA-QADA$milestone-XXXXXX")"
        uv run --no-project python -m unittest discover -s tests -p "test_qada${milestone}.py" -v
        uv run --no-project python "scripts/$script" create "$OUT/receipt.json"
        uv run --no-project python "scripts/$script" verify "$OUT/receipt.json"
        (cd "$OUT" && sha256sum receipt.json > SHA256SUMS && sha256sum -c SHA256SUMS)
        echo "QADA-$milestone: $OUT"
    done <<'LANES'
300 qada300_persistence.py
301 qada301_compensator.py
302 qada302_dirac_bridge.py
304 qada304_hidden_state.py
305 qada305_newton.py
306 qada306_adaptive.py
307 qada307_qualify.py
LANES
)
```

QADA-303 uses a separate bounded SQLite archive. Create a fresh database;
do not silently recreate or overwrite existing history.

```bash
(
    set -euo pipefail
    OUT="$(mktemp -d "$HOME/QEC-ADA-QADA303-XXXXXX")"
    DB="$OUT/history.sqlite3"
    uv run --no-project python -m unittest discover -s tests -p test_qada303.py -v
    uv run --no-project python scripts/qada303_archive.py init "$DB"
    uv run --no-project python scripts/qada303_archive.py load-history "$DB"
    uv run --no-project python scripts/qada303_archive.py lookup "$DB" 010101010101
    uv run --no-project python scripts/qada303_archive.py audit "$DB"
    uv run --no-project python scripts/qada303_archive.py benchmark "$DB"
    uv run --no-project python scripts/qada303_archive.py create-receipt "$DB" "$OUT/receipt.json"
    uv run --no-project python scripts/qada303_archive.py verify-receipt "$DB" "$OUT/receipt.json"
    echo "$OUT"
)
```

### Historical strict proof commands

Run only with compatible GNATprove; the proof scope is the named unit.
The original proof workflow is the authoritative record of all separate
proof invocations. These commands do not establish whole-decoder proof.

```bash
(
    set -euo pipefail
    while read -r project unit; do
        gnatprove -P "$project" -u "$unit" --mode=all --level=2 \
            --report=all --checks-as-errors=on --warnings=error --output=oneline -f
    done <<'PROOFS'
spark/qec_gate.gpr qec_gate_step.adb
spark/qec_trust.gpr qec_trust_gate.adb
spark/qec_recovery.gpr qec_recovery_gate.adb
spark/qec_dixon.gpr qec_dixon_primitives.adb
spark/qec_tomo.gpr qec_tomo_primitives.adb
spark/qec_hilbert.gpr qec_hilbert_primitives.adb
spark/qec_zero_router.gpr qec_zero_router_gate.adb
spark/qec_codec.gpr qec_codec_primitives.adb
spark/qec_resilient.gpr qec_resilient_gate.adb
spark/qec_adaptive.gpr qec_adaptive_gate.adb
PROOFS
)
```

For the original isolated field, production and Generation IV cost
proofs, see section 10. To reproduce the complete historical job
dependencies and flags, use the pinned [correctness](.github/workflows/validate.yml)
and [proof](.github/workflows/proof.yml) workflow definitions.

**QSOL-IMC — Correctness outranks speed.**
