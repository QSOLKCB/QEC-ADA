# QEC-ADA

**Independent native Ada/SPARK implementation of selected, deterministic QEC kernels.**

QEC-ADA is an independent implementation, not a fork of QSOLKCB/QEC or a
complete port of its Python research programme. Generation I delivered
bounded native GF(3) qutrit decoding, configurable stabilizer and periodic
toric code kernels, GF(2) CSS residual classification, exact algebra,
scoped SPARK verification and reproducible evidence. Generation II extends
these foundations with classical computational fault observation and
recovery, Dixon algebra, finite-field tomography and guarded routing.

The native decoder capabilities and their limits are indexed in
[decode/README.md](decode/README.md). Classical computation faults and
quantum error models remain separate: the new resilience experiments do
not establish general quantum decoding, hardware fault tolerance or
complete historical Python decoder equivalence.

- **Reference:** [QSOLKCB/QEC](https://github.com/QSOLKCB/QEC) at pinned commit
  `27bbc798c4e38138ca5b0fff70b15c3271a1917d`.
- **Generation I (released):** [Beyond Conformance](ROADMAP.md) · [v1.0.0](https://github.com/QSOLKCB/QEC-ADA/releases/tag/v1.0.0).
- **Generation II (released):** [The Self-Correcting Machine](ROADMAP-V2.md) · [v2.0.0](https://github.com/QSOLKCB/QEC-ADA/releases/tag/v2.0.0).
- **Generation III (released):** [The Persistence Engine](ROADMAP-V3.md) · [v3.0.0](https://github.com/QSOLKCB/QEC-ADA/releases/tag/v3.0.0).
- **Active research roadmap:** [Generation IV — The Adaptive Quantum Decoder](ROADMAP-V4.md).
- **Documentation:** [docs/README.md](docs/README.md), including the verbatim
  mirror in [docs/reference/qec/](docs/reference/qec/).
- **Source layout:** `codes/` exact algebra and bounded native decoders;
  `decode/` single-check primitive and decoder capability index;
  `routing/` classical selection, reservation and scheduling;
  `invariants/` verification contracts; `spectral/` graph diagnostics;
  `formal/` theorem traceability; `spark/` scoped proof targets;
  `scripts/` independent oracles, research decoders and evidence tools;
  `research/` research protocols and investigations.
- **Fixtures:** `fixtures/qec_reference_manifest.json` records Git blob
  hashes of 103 preserved reference files; two support assets are explicitly
  excluded (see [reference note](docs/REFERENCE.md)).
- **GUI:** open [gui/index.html](gui/index.html) locally in a modern desktop
  browser—no network requests, install, account, backend or build step.
- **Licensing:** MPL-2.0, with attribution in [NOTICE](NOTICE).

## Build the native CLI

Requires a GNAT Ada compiler and GPRbuild. No runtime libraries or package
manager are needed for the initial kernel.

~~~sh
gprbuild -p -P qec_ada.gpr
./build/bin/qec_ada --help
./build/bin/qec_ada gf3 add 1 2
./build/bin/qec_ada gf3 mul 2 2
./build/bin/qec_ada syndrome 1 2 1 2 0 1
~~~

For the fixed qutrit code and routing pilot:

~~~sh
./build/bin/qec_ada selftest qutrit
./build/bin/qec_ada qutrit decode 10000 00000
./build/bin/qec_ada qutrit lookup 0002
./build/bin/qec_ada route 1 2 0 1 0101 0011 1010
~~~

[Algorithm, OPT design and limits](docs/PHASE1A_DECODER_ROUTING.md).

On Windows use `build\bin\qec_ada.exe`. The original syndrome demo accepts a
three-term check vector followed by a three-term error vector; it does **not**
run a general quantum decoder.

## Portable docs CLI

Only the Python standard library is used. With uv:

~~~sh
uv run --no-project python scripts/qecada.py status
uv run --no-project python scripts/qecada.py docs search qutrit
uv run --no-project python scripts/qecada.py docs list --json
uv run --no-project python scripts/qecada.py docs show QUTRIT_HARMONIC_QEC.md
uv run --no-project python scripts/qecada.py verify
uv run --no-project python scripts/qecada.py gui
~~~

Or use `python3` in place of `uv run --no-project python`. Docs search is
offline, never fetches GitHub, and returns paths using stable source-relative
identifiers. The catalogue deliberately distinguishes **reference** from
**implemented** functionality.

## Validation status

The mirrored documents were compared by Git blob SHA-1 to their source at
import time. Ada compilation, GNATprove proof discharge and physical hardware
validation are separate gates; source code or a GUI demonstration alone is not
a formal proof. See [porting plan](docs/PORTING.md) and [CI policy](AGENTS.md).

## Project principles

1. Independently implement mathematics; preserve donor attribution and licence.
2. Use immutable, pinned source fixtures; never reinterpret old receipt bytes.
3. Reproduce defined behaviour before claiming equivalence or acceleration.
4. Keep execution and proof separate. SPARK annotations are not proof results.
5. Local-first, reproducible, no Docker, Node, CDN or cloud dependency.
6. Maintain reviewable PRs; no automatic release, merge or public GUI deployment.

## Phase 1B — Configurable stabilizer-code pilot

A separate bounded Ada decoder now accepts **1–5 qutrit sites and 1–4
independent, commuting stabilizer checks**. It validates finite-field
symplectic constraints, syndrome collision degeneracy, and radius-one
correctability. OPT contributions are immutable and held together with the
exact code-definition snapshot. A scalar path and independent Python tests
provide cross-code validation.

~~~sh
./build/bin/qec_ada selftest config
./build/bin/qec_ada config decode 2 10 01 0010 0001
~~~

[Phase 1B implementation and limits](docs/PHASE1B_CONFIGURABLE.md).

An isolated GNATprove 16.1.0 GF(3) arithmetic proof target completed
**28/28 checks**. See [proof receipt](docs/PHASE1B_SPARK_PROOF.md).
This does not certify the configurable decoder, OPT cache, or hardware QEC.

## Phase 1C — Observational SPECTRAL/Tanner + deterministic Strowger

The separately compiled `qec_research` CLI adds **exact bounded Tanner
graphs**, non-backtracking 4th-moment calculations, and a classical
Strowger event-stream pilot.

~~~sh
gprbuild -p -P qec_ada.gpr
./build/bin/qec_research tanner 2 1100 0012
./build/bin/qec_research strowger 1020 3333 1100 0100 0010 none
~~~

See [Phase 1C scope and evidence boundaries](docs/PHASE1C_TANNER_SPECTRAL.md).
Observational diagnostics do not alter decoder execution. No universal
eigensolver or physical QEC / audible physics claim is made.

### SPECTRAL export, 24-bit sonification and Strowger receipt replay

~~~sh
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
~~~

The graph-to-audio demonstration produces **48 kHz signed 24-bit PCM**,
not 16-bit, and is deliberately distinct from SPECTRAL QEC/APP's separate
decoder event-import and render-receipt protocol. All receipt verification
remains offline with the Python standard library.

## Phase 1D — Sparse non-backtracking spectral observatory

A separate native Ada graph observer computes numerical dominant
**recurrent-component** non-backtracking spectral radii, IPR, top-energy
concentration and stable edge-sensitivity rankings. Sparse edge
transitions and deterministic SCC handling avoid a dense Hashimoto matrix
and periodicity-induced failure of naive power iteration.

~~~sh
./build/bin/qec_research spectral 2 1100 0012
./build/bin/qec_research spectral 3 111000 000111
~~~

The solver fails closed if numerical convergence is not reached. It does
not modify the decoder or produce hardware-QEC evidence. Its mode
vectors are local to the selected recurrent SCC, not necessarily global
eigenvectors on reducible graphs. See
[Phase 1D method and test contract](docs/PHASE1D_SPARSE_SPECTRAL.md).

### Auditable spectral observation

~~~sh
uv run --no-project python scripts/nb_spectral_export.py create \
  /tmp/qecada-nb-k23.json 3 111000 000111
uv run --no-project python scripts/nb_spectral_export.py verify \
  /tmp/qecada-nb-k23.json
~~~

This makes a canonical SHA-256 receipt binding source Tanner rows,
independently checked exact graph metrics and the native SCC-local
numerical spectrum. The verifier reconstructs the result from the
declared source using only Python's standard library, no Ada binary.
It is not a hardware-QEC certificate.

## Phase 1E — Scaled sparse spectral observatory and controlled BP validation

A separate native Ada executable, `qec_scale`, handles up to **128
variables, 128 check nodes and 2,048 canonical Tanner edges**. A
deterministic SCC-aware matrix-free non-backtracking solver reports
numerical recurrent-block spectral radii, IPR and edge-energy metrics.

A separate Python-standard-library experiment runs real **classical GF(2)
min-sum BP** on deterministic synthetic graph/noise ensembles and records
replayable per-iteration failures. Evaluation is **graph-blocked**: no
shared topology between training and held-out predictive testing.

The first 20-graph, 720-trial study **did not meet the preregistered
IPR predictive threshold**. At the primary 8% noise level, held-out
IPR AUROC was 0.595238 vs a 0.383598 edge-density baseline. This is
a negative experimental observation, not a physical quantum prediction.

~~~sh
gprbuild -p -P qec_ada.gpr
uv run --no-project python scripts/phase1e_experiment.py run \
  /tmp/qecada-phase1e.json --graphs 20 --trials 12 \
  --variables 32 --checks 24 --seed qecada-phase1e-001
uv run --no-project python scripts/phase1e_experiment.py verify \
  /tmp/qecada-phase1e.json
~~~

[Full Phase 1E methods, results, limits and evidence](docs/PHASE1E_SCALED_SPECTRAL_BP.md).
The earlier small-graph decoder, SPECTRAL sonification, Strowger receipts
and independent QEC donor provenance are preserved.

### Phase 1E measurement correction (post-exec RSS)

`scripts/phase1e_memory.py` now obtains Linux `VmHWM` **inside the
executing Ada binary**, not through a potentially contaminated
`RUSAGE_CHILDREN` high-water mark. Normal `qec_scale inspect`
output remains unchanged; the benchmark opts in with `--native-rss`.
Earlier CI readings obtained from the Python parent were **not isolated
native RSS measurements** and are superseded by v2 evidence. See the
[corrected measurements and limitations](docs/PHASE1E_SCALED_SPECTRAL_BP.md).

The same Phase 1E audit also makes average precision undefined (`null`)
when a held-out dataset contains only failures or only successes,
matching the AUROC missing-class policy.

## Phase 1F — Graph-cluster uncertainty and pinned QEC BP comparison

Phase 1F keeps the original 720-trial negative result intact. Its
**deterministic graph-blocked bootstrap** resamples held-out Tanner graph
identities (not correlated BP trials), reports missing-class draws and
conditional AUROC ranges, and independently replays all evidence.

A separately opt-in reference lane executes the **actual pinned QEC
`bp_decode`** on matched binary H/BSC inputs. The two decoders have
different numerical updates: this is a controlled agreement comparison,
not a claim of correction or algorithm parity. The initial 24 matched
cases agreed on the frame-failure label 23 times; stronger conclusions
require more independent graphs and code families.

~~~sh
uv run --no-project python scripts/phase1f_blocked_inference.py create \
  /tmp/qecada-phase1e.json /tmp/qecada-phase1f-blocked.json --resamples 512
uv run --no-project python scripts/phase1f_blocked_inference.py verify \
  /tmp/qecada-phase1e.json /tmp/qecada-phase1f-blocked.json
~~~

The QEC reference lane requires a separately pinned donor checkout,
NumPy and the explicit `--execute-pinned-donor` opt-in; no new
dependency is added to the native executable or normal stdlib
research path. See [Phase 1F source/protocol/evidence](docs/PHASE1F_GRAPH_BLOCKED_QEC_BP.md).

## Phase 1G — Pinned QEC CSS code-family evaluation

Phase 1G admits Tanner matrices from QEC's exact source-pinned
`create_code` rather than only our synthetic graph generator. For
**24 predeclared GF(8)-protograph CSS construction candidates** it checks both
`H_X` and `H_Z` binary matrices, independent GF(2) CSS orthogonality,
canonical graph identity and deterministic pretrial de-duplication
within each source family. Cross-family graph-identity duplicates
fail closed. Only the classical
X-error/`H_Z` slice is fed to the existing native sparse observatory
and two *different* controlled BP implementations.

The `rate_0.75` code family is held out completely. Fixed code seeds,
lifts and BSC rates are frozen; **up to 288** integer BP trials
and **up to 48** actual QEC reference cases run on uniquely
admitted graph topologies. All duplicate exclusions and effective
sample counts are retained in the source-bound SHA-256 cohort.
A full verifier reexecutes the pinned generator and decoders rather
than approving a self-consistent hash. This remains research evidence
**from the existing QEC generator**, not a new independent published
QLDPC dataset or quantum-hardware result.

~~~sh
gprbuild -p -P qec_ada.gpr
uv run --no-project --with numpy==1.26.4 python \
  scripts/phase1g_pinned_css.py create /tmp/qecada-css.json \
  --donor /path/to/pinned/QEC --execute-pinned-donor
uv run --no-project --with numpy==1.26.4 python \
  scripts/phase1g_pinned_css.py verify /tmp/qecada-css.json \
  --donor /path/to/pinned/QEC --execute-pinned-donor
~~~

[Phase 1G scientific protocol and evidence boundaries](docs/PHASE1G_QEC_CSS_FAMILY.md).
The original Phase 1E/1F negative outcomes and the native
Ada GF(3) decoder, Strowger and SPECTRAL work remain unchanged.

### Executed Phase 1G finding

GitHub Actions verified **23 unique Tanner graphs from 24 pinned QEC
construction candidates** (one exact within-family duplicate removed
*before* any trials), **276** integer BP traces and **48** actual
source-pinned QEC BP executions. The frame-failure labels agreed
48/48 but **not** under equivalent numerical update equations.

The prespecified 8% heldout-family IPR AUROC was **0.500**, failing
the unchanged predictive advantage criterion. All source, graph,
spectrum, decoder and numerical evaluation evidence is independently
reexecuted and retained under PR #9. See
[the Phase 1G results and receipt](docs/PHASE1G_QEC_CSS_FAMILY.md).

## Phase 1H — Independent, source-pinned QLDPC parity matrices

Phase 1H evaluates **nine CSS H_X/H_Z parity-check pairs** from
two independently maintained public sources, neither generated by
QSOLKCB/QEC:

- Simula UiB **NISQEC** (two quantum Tanner codes, CC BY 4.0,
  DOI 10.5281/zenodo.23378284).
- Wang and colleagues' **Explicit QLDPC Database** (seven HGP/BB/
  lifted-product pairs, repository licence **unspecified**).

Every original file is pinned by provider commit **and exact Git
blob** and read from a separate verified checkout. Both GF(2) CSS
commutation and rank are computed independently, followed by
native `qec_scale` spectral measurements and matched classical BP.
No raw third-party matrices are added to QEC-ADA or research artifacts.

The publisher-level holdout (seven graphs) produced **108** BP trials
and **18** matched QEC reference comparisons. At the primary 8%
BSC rate, **IPR AUROC was 0.510695**, below the unchanged 0.65
criterion. All 18 matched *frame-failure labels* agreed; that is not
correction equality. The result is exploratory, not a statistically
validated QLDPC predictor or quantum hardware result.

Reproduce using the three exact source checkouts, `qec_scale` and
the opt-in QEC reference dependency:

~~~sh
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
~~~

[Phase 1H admission manifest, executed results and limitations](docs/PHASE1H_EXTERNAL_CSS.md).
Original Phase 1E/1F/1G negative findings remain immutable.

## Phase 1I — Ideal-syndrome CSS Pauli and exact logical faults

A new, separate Python-standard-library mathematical module performs
**CSS Pauli X/Y/Z decoding** using **only measured X and Z syndromes**,
then tests the correction residuals against exact GF(2) stabilizer
row spaces. It separates stabilizer-equivalent successes, nontrivial
zero-syndrome logical faults and **detected but unresolved syndromes**.
A zero syndrome alone is not considered successful recovery.

The experiment uses nine existing, externally pinned Phase 1H H_X/H_Z
matrix pairs, with a deterministic depolarizing channel and
**216 source-bound Pauli trials** (three probabilities, eight trials
per code/rate). Y errors set correlated X and Z components.
The results include complete syndrome-only decoding traces,
exact logical classifications, source hashes and full offline
reexecution. Third-party raw matrices are **never redistributed**.

~~~sh
gprbuild -p -P qec_ada.gpr
uv run --no-project python scripts/phase1i_experiment.py create \
  /tmp/qecada-phase1i.json \
  --simula /path/to/pinned/nisqec \
  --explicit /path/to/pinned/explicit-qldpc
uv run --no-project python scripts/phase1i_experiment.py verify \
  /tmp/qecada-phase1i.json \
  --simula /path/to/pinned/nisqec \
  --explicit /path/to/pinned/explicit-qldpc
~~~

[Phase 1I CSS mathematics, limits and evidence](docs/PHASE1I_CSS_PAULI_LOGICAL.md).
This is an **ideal-syndrome phenomenological model**, not a
fault-tolerant circuit, joint correlated BP decoder, physical QEC
threshold or independent hardware measurement. The existing
native Ada GF(3) code and Phase 1E–H negative IPR evidence
are left unchanged.

## QADA-101 — Native algebraic foundation (v1.0.0)

A separate native `qec_algebra` executable provides bounded exact GF(3)
rank, row-space membership and finite periodic SUM/SWAP circuit actions.
Six QEC v177.2 fixtures are pinned as data, including the 17-gate toric
case. The executing local gate unit has its own SPARK proof target;
see [scope and reproduction](docs/QADA101_ALGEBRAIC_FOUNDATION.md).

## QADA-102 — Native toric engine (v1.0.0)

A separate `qec_toric_cli` constructs periodic GF(3) CSS checks for
2–6 cells per axis and performs syndrome-only radius-one lookup.
Ambiguous keys fail closed; residual classification uses exact stabilizer
membership. See [implementation and limits](docs/QADA102_TORIC_ENGINE.md).

## QADA-103 — Production proof discipline (v1.0.0)

The executing SPARK integer primitives for elimination, lattice indexing,
toric contribution and admission have a separate strict proof target,
source-bound receipts and native exhaustive domain tests.
See [proof scope and open obligations](docs/QADA103_PROOF_DISCIPLINE.md).

## QADA-104 — Correlated decoder (released experimental research)

Native GF(2) CSS residual classification with Python deterministic paired
joint-support candidate selection, a frozen Phase 1I comparison and
separate static-readout and index-pair noise experiments. The prespecified
improvement criterion failed; the candidate is not a promoted decoder.
See [protocol and limits](docs/QADA104_CORRELATED_DECODER.md).

## QADA-105 — Trusted evidence kernel (v1.0.0)

An opt-in local observation gate composes real Ed25519 evidence and
independently pinned grants, native SPARK admission decisions, and
transactional SQLite replay/revocation history. No decoder or network
service is connected to it. See [trust and storage boundaries](docs/QADA105_TRUSTED_EVIDENCE.md).

## QADA-106 — Performance observatory (v1.0.0)

The native toric OPT path uses a validated sparse column plan (two terms
per Pauli component), retaining scalar and previous cached-vector paths.
The Linux observatory measures identical batches with full-output oracle
parity, balanced trial order, kernel/prepare/process latency and post-exec
VmHWM. See [protocol and limitations](docs/QADA106_PERFORMANCE_OBSERVATORY.md).

## QADA-200 — The Bridge (merged research milestone)

Read-only structural QAM-inspired adapter, pinned source metadata and
Lean theorem inventory. See [scope, reproduction and limitations](docs/QADA200_BRIDGE.md).

## QADA-201 — The Self-Correcting Kernel (merged research milestone)

Isolated native result-boundary fault laboratory, independent exact oracle,
cryptanalysis-inspired diagnostics and bounded recovery gate. See
[protocol and limits](docs/QADA201_SELF_CORRECTING_KERNEL.md).

## QADA-202 — The Dixon Engine (merged research milestone)

Native bounded signed tensor-product algebra, channel masks, scaled projectors
and INV-TOMO-001 perturbation signatures. See [scope and reproduction](docs/QADA202_DIXON_ENGINE.md).

## INV-TOMO-002 — The Kernel Intersection (merged research checkpoint)

Standalone nine-trit signature research checkpoint before QADA-203. See
[scope, evidence and reproduction](docs/INV-TOMO-002.md).

## QADA-203 — The Hilbert Network (merged research milestone)

Bounded two-clock channel addressing, deterministic graph routing, independent
admission/release and INV-TOMO observability controls. See
[scope and reproduction](docs/QADA203_HILBERT_NETWORK.md).

## QADA-204 — The Zero-Divisor Router (merged research milestone)

Directed annihilation inventory, independently guarded scheduling, matched
five-policy evaluation and exact bounded temporal reconstruction. The
preregistered annihilation-guided scheduling advantage criterion failed;
ordinary load balancing remains the comparator, not an inferior policy.
The temporal reconstruction experiment is a separate positive result for
the specified cyclic GF(3) dynamics, not quantum logical-error recovery.
See [scope and reproduction](docs/QADA204_ZERO_DIVISOR_ROUTER.md).

## Development sequence

Generation II is complete and released as v2.0.0; see [ROADMAP-V2.md](ROADMAP-V2.md).
[Generation III — The Persistence Engine](ROADMAP-V3.md) is the active
research programme. Advanced decoder unification, beyond-radius-one
decoding, belief propagation, Phase 1J repeated/noisy syndrome models and
persistence-assisted decoding are deferred to [Generation IV](ROADMAP-V4.md).
General decoder equivalence remains open.

## QADA-205 — The Compression Discipline (merged research milestone)

Canonical lossless coefficient codecs, packed ternary observations, sparse
Dixon multiplication and native temporal reconstruction with measured
mixed-density costs. See [scope and reproduction](docs/QADA205_COMPRESSION_DISCIPLINE.md).

## QADA-206 — The Resilient Quantum Kernel (v2.0.0 released)

Opt-in integrated classical QEC execution, exact independent verification,
bounded recovery, guarded routing and local transactional research replay.
See [scope and reproduction](docs/QADA206_RESILIENT_QUANTUM_KERNEL.md) and
[owner release qualification](docs/QADA206_RELEASE_AUDIT.md). No general
quantum decoder or trusted-evidence authority is conferred.

## Generation III — The Persistence Engine (v3.0.0 candidate)

Bounded recurrence, symmetry sectors, finite-field compression, audited
historical lookup, probabilistic inference, continuous refinement and
adaptive candidate ordering behind independent complete-result verification.
The [QADA-307 release audit](docs/QADA307_RELEASE_AUDIT.md) defines the
1200-case qualification and owner release gate. Negative results remain
part of the research record; no production decoder promotion or physical
fault-tolerance claim. Generation IV remains deferred.

## Generation IV — The Adaptive Quantum Decoder

The owner has released [v3.0.0](https://github.com/QSOLKCB/QEC-ADA/releases/tag/v3.0.0).
[Generation IV](ROADMAP-V4.md) begins with QADA-400, a syndrome-only
common interface in [dec/](dec/), independent bounded small-code oracles
and frozen native adapters. Historical decode/ and codes/ remain intact.
See [scope and reproduction](docs/QADA400_DECODER_INTERFACE.md).

## Optional Bun tooling

[QADA-OPT-001 — The Toolchain Revolution](docs/QADA_OPT001_TOOLCHAIN.md)
provides a pinned, zero-package Bun orchestration experiment and bounded
Ada batch workers. Python/uv and the original native qualification remain
independent and unchanged. No production promotion is implied.

[QADA-403 — The Spacetime Decoder](docs/QADA403_SPACETIME_DECODER.md)
adds bounded phenomenological repeated-syndrome inference with perfect
initial and terminal boundaries, retaining independent history evaluation.

[QADA-404 — The Correlation Engine](docs/QADA404_CORRELATION_ENGINE.md)
adds bounded synthetic pair-correlated history scoring and matched
geometry/independent/scrambled ablations with family holdouts.

[QADA-405 — The Persistent Decoder](docs/QADA405_PERSISTENT_DECODER.md)
adds a bounded archived-observation ranking experiment and guarded
logical-coset comparator; no production promotion.

## Generation IV — v4.0.0 release candidate

[QADA-406 — The Adaptive Quantum Decoder](docs/QADA406_ADAPTIVE_DECODER.md)
adds the integrated adaptive API, exact zero-history route and separate
experimental consensus policy, with final logical/performance/proof
qualification. This is a candidate, not a published v4.0.0 release.

[QADA-OPT-002 — Qualification Acceleration](docs/QADA_OPT002_QUALIFICATION.md)
provides an alternate source-bound final qualification path with shared
request-local work, independent evaluation and live stderr progress.
