# QADA-OPT-001 — THE TOOLCHAIN REVOLUTION

[Protocol](../research/QADA_OPT001_PROTOCOL.md). This is a tooling
candidate, not a new decoder or release. Bun 1.4.5 is an optional pinned
orchestrator. Python + uv remain the independent mathematical reference;
Ada/SPARK remains the native computation layer. No dependencies to install
with Bun; no package.json, npm, Node executable or node_modules required.

Two bounded native batch programs are exact mechanically derived copies
of the original CLI algorithms with a nested Run_One scope and an outer
count/EOF gate. Every request initializes all state from scratch, including
reuse caches; the batch interface amortizes process startup, not graph
preparation or arithmetic. Frame dimensions and mode are fixed per batch;
each frame carries its own matrix, syndrome and priors. A failed process
invalidates the entire output, including any previously written frames.
No cross-request cache, unbounded daemon, dynamic command selection or shell.

## Local build and qualification (Linux)

Requires GNAT/GPRbuild, Python/uv, Git, GNU time and Bun 1.4.5 already
installed. The runtime version is checked, not installed automatically.

~~~sh
bun --version
uv run --no-project python scripts/qada_opt_workers.py
gprbuild -p -f -P qec_ada.gpr qec_bp_cli.adb qec_joint_cli.adb -cargs:Ada -O2 -gnata
gprbuild -p -f -P qec_opt.gpr -cargs:Ada -O2 -gnata
uv run --no-project python -m unittest discover -s tests -p test_qada_opt001.py -v
bun test tests/qada_opt001.test.js
(
    set -euo pipefail
    OUT="$(mktemp -d "$HOME/QEC-ADA-OPT001-XXXXXX")"
    uv run --no-project python scripts/qada_opt001.py create "$OUT/receipt.json"
    uv run --no-project python scripts/qada_opt001.py verify "$OUT/receipt.json"
    cd "$OUT"
    sha256sum receipt.json > SHA256SUMS
    sha256sum -c SHA256SUMS
    echo "$OUT"
)
~~~

The five modes A (Python one-shot), B (Bun one-shot), C (Python batch),
D (Bun batch), E (Bun four-worker batch) execute the same 96 requests in
three alternating order trials, with full reference stdout comparison.
A/B each start 96 native processes per trial; C/D start six; E starts 24
with at most four concurrent children. A vs B isolates orchestration;
A vs C and B vs D compare finite batching; D vs E also changes launch
count and parallelism, so is not a pure concurrency ablation.

The receipt preserves exact source/binary identities, deterministic
semantic digest and all trial timing observations. Verify re-executes
all five modes; timing observations are descriptive and are not replayed
as exact values. Peak RSS from GNU time is a process maximum, not a sum
of simultaneous workers. Driver dispatch includes child startup,
native arithmetic, graph preparation and pipe I/O; pure startup and
kernel-only cost cannot be separately identified from these frozen CLIs.
Outer timing includes driver startup, JSON encoding and output collection;
reference preparation and post-trial verification are measured separately.
No speed advantage is assumed. No prior qualification job is disabled or
replaced, and no production promotion is made. Owner review required.

The verifier also checks that recorded medians agree with the individual
recorded trials; historical timings remain observations rather than independently
authenticated measurements. The drivers receive only the bounded corpus, not
reference answers. Receipt creation is no-clobber in an owner-controlled directory.
