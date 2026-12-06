# QADA-104 — The Correlated Decoder

Developed on merged PR #14, `8a54ec117cdb974285de29c4d390fc93f8a50ae6`,
merged via PR #15 at `82c9d35079e27340f85e1d3e023ab75dc35a445b`, and
released as experimental research in [v1.0.0 — The Verified Quantum Kernel](https://github.com/QSOLKCB/QEC-ADA/releases/tag/v1.0.0).
Phase 1I and all GF(3) source and prior proof gates remain unchanged.

## Fixed protocol before new evaluation

The historical cohort has already been observed; this is a prespecified
paired comparison, not a fresh blind confirmatory study. No tuning after
evaluation. Primary endpoint: heldout publisher at 800 bps, net paired
stabilizer-equivalent recoveries gained minus lost >=4 of 56, and no
increase in confirmed nontrivial logical count. Record both counts and
all failures even if criterion is missed. This criterion is descriptive
and is not a statistical significance test.

Candidate receives only measured syndromes and code. Separate min-sum
components supply one seed. Canonical GF(2) affine solves and repair of
min-sum residuals yield two feasible candidates per component; cross all
four pairs, perform at most four deterministic sweeps of stabilizer
toggles and select minimum joint support |X union Z|, then integer X,Z
tie-break. Small n<=6 enumerates all feasible pairs exactly. This is a
joint-support heuristic, not joint BP or a global optimum for large codes.
Inconsistent syndromes return an explicit unsolved result and are always
counted as DETECTED_UNRESOLVED without classifying placeholder masks.
Feasibility does not imply logical success. Native Ada classifier independently
checks commutation, syndrome and GF(2) row-space membership, compared
against the existing Python evaluator for every solved candidate and all
matched baseline residuals. Unsolved candidate outcomes use the explicit
decoder-admission rule rather than native residual classification.

## Independent lanes

- 216 matched Phase 1I ideal-syndrome depolarizing trials: reconstruct
  baseline receipt bytes exactly, compare identical tapes and code pins.
- 216 static-error, three independent noisy-readout rounds, 500 bps per
  check per round, majority vote. No data evolution or circuit model.
  Classify solved candidates against actual residual, not the noisy majority.
  Inconsistent majority readouts remain unresolved even if no data error occurred.
- 72 ideal-syndrome correlated index-pair trials at 800 bps: disjoint
  adjacent canonical index pairs share a Pauli, odd last site independent.
  This is a synthetic index correlation, not physical spatial geometry.

The native executable takes residual vectors and admitted checks; raw
matrices are not included in evidence. Source admission uses original
Phase 1H pins and Phase 1I replay. Receipts include all derived trial
outcomes, tapes and noisy readouts, baseline digest and fixed protocol.
Verification recomputes all bytes. Receipt schema v2 records the corrected
unsolved-outcome semantics; earlier v1 candidate artifacts are superseded,
not silently reinterpreted. The matched comparison criterion and error
tapes are unchanged. Publication writes and fsyncs a temporary file in the
destination directory, then atomically hard-links the completed bytes
without overwriting any existing receipt. A failed write or interrupted
pre-publication process cannot leave a partial final receipt. An abrupt
termination may leave an orphan temporary file; retrying the final path
is safe if absent. Hard-link support is required; no crash-durability
claim for the directory entry is made.

The native subprocess has a fixed executable from the trusted build tree,
explicit shell=False, and only bounded numeric and binary arguments.
The local build tree and installed toolchain remain operator trust
boundaries. No scanner suppression or new mandatory dependencies.

```sh
gprbuild -p -P qec_ada.gpr
uv run --no-project python -m unittest discover -s tests -p test_qada104.py -v
uv run --no-project python scripts/qada104_experiment.py create /tmp/qada104.json \
  --baseline /tmp/qecada-phase1i.json --simula /path/to/nisqec --explicit /path/to/explicit
uv run --no-project python scripts/qada104_experiment.py verify /tmp/qada104.json \
  --baseline /tmp/qecada-phase1i.json --simula /path/to/nisqec --explicit /path/to/explicit
```

Status: released experimental research, not a promoted decoder. At the
prespecified 8% held-out publisher endpoint (56 cases), baseline and
candidate stabilizer-equivalent successes were 19 and 26, confirmed
nontrivial logical failures 5 and 30, and unresolved cases 32 and 0.
The increased logical-failure count violates the primary criterion.
See the [release](https://github.com/QSOLKCB/QEC-ADA/releases/tag/v1.0.0)
and [Generation I record](../ROADMAP.md). No whole-decoder formal proof,
physical threshold, circuit-level fault tolerance, performance gain or
decoder promotion is claimed. Dynamic repeated syndrome (Phase 1J) and
physical geometry-aware correlation remain open.
