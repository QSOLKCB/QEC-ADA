# INV-TOMO-001 — THE ALGEBRAIC FAULT OBSERVATORY

Status: proposed cross-cutting Generation II research specification,
6 December 2026. Not implemented, not a proof and not a change to the
QADA-201 experimental protocol. [Roadmap](../ROADMAP-V2.md).

**Detect the disturbance. Characterize its structure. Localize its origin.
Independently verify recovery.**

## 1. Central question

Can compact, mathematically justified signatures detect and distinguish
classical computation faults that escape conventional scalar residuals,
without confusing persistent dynamics with self-correction or trading
correctness for speed?

Keep these properties distinct:

- Detection: a specified observation distinguishes a faulty output from
  the expected output.
- Localization: the observation restricts the possible fault locations
  or classes, possibly to an ambiguous equivalence class.
- Observability: a declared measurement family over a specified time
  horizon distinguishes states/faults in a declared model.
- Recovery: a separately justified transformation produces a candidate
  that passes complete independent verification.
- Stability: bounded perturbations remain bounded; attraction additionally
  requires convergence to the desired state. Neither implies detection.
- Termination: a computation stops under an explicit condition; a
  threshold crossing is not evidence of exact zero or global closure.

The observer has no correction or security-authorization authority.

## 2. Pinned supplementary research and rights

Marc Brendecke, ORCID 0009-0009-4034-598X, Quantum Sphaera Companion,
concept DOI 10.5281/zenodo.19210728. Source-only round v5-r30, commit
`83cf83c7033da8624f91e15d656455264ded70fe`, tree
`f4fe835b4f24210d98a3625951458aed36e4fb3f`.
This does not replace the original QADA-200 manifest or the v5.11.0
published register. The following paths and Git blob identities were
inspected at that snapshot; independent donor checkout and SHA-256
admission of these supplementary references remain future work.

| Path at pinned snapshot | Git blob SHA-1 |
| --- | --- |
| [H496 result](https://github.com/Moriarty1982/QuantumSphere-Unfold/blob/83cf83c7033da8624f91e15d656455264ded70fe/notes/research/hilbert_shift_felder_2026_11_24/rho_folge_oder_fit_h496/Ergebnis_H496.md) | `91026ce50864d983d22c1732bfa6964638528fef` |
| [H416 result](https://github.com/Moriarty1982/QuantumSphere-Unfold/blob/83cf83c7033da8624f91e15d656455264ded70fe/notes/research/hilbert_shift_felder_2026_11_24/selbststabilisierung_h416/Ergebnis_H416.md) | `06d8d53c45926f825ef9c5f815ab0cdf49deb937` |
| [v5-r30 summary](https://github.com/Moriarty1982/QuantumSphere-Unfold/blob/83cf83c7033da8624f91e15d656455264ded70fe/notes/research/v5_r30_zwei_lesarten_tau_volles_modell/README.md) | `60e29c2a0cdf49d1e72e1600e6d5d97210cc3f87` |

H496 is partially supported in its own model; H416 is a recorded negative
result, not a proof that every possible stabilizing mechanism fails.
The source-only round adds no new computation and closes no major OP.
Donor execution and software redistribution remain separately gated by
owner approval and licensing. Independently author mathematical
implementations; no physical mass or cosmological predictions imported.

Open issue references below describe donor status at inspection, not
QEC-ADA tasks whose completion closes those issues.

## 3. Exact perturbation mathematics

For square matrices M = C + P over a commutative field, cyclicity of trace
gives tr(M²) - tr(C²) = 2 tr(CP) + tr(P²). If tr(P)=0 and tr(CP)=0,
the ordinary trace misses P, while the second trace moment changes by
tr(P²). H496 uses specific model premises of this type.

In the real symmetric case, tr(P²) = sum of squared entries and is
strictly positive for nonzero P. Neither implication is universal:
a nonzero nilpotent P can have tr(P²)=0; isospectral changes can preserve
all trace moments; finite-field cancellation can make even sums of
squares vanish. Over GF(3), the sum of the squares of three nonzero
unit trits is zero modulo three. Do not import real positivity into GF(3).

Use separate, documented domains: bounded signed integer/rational
arithmetic; GF(3) exact checks; and later verified numerical enclosures.
An integer-lift squared norm of a fully known residual is zero exactly
when that residual is zero, but computing it from complete expected
bytes is not an independent cheap detection algorithm.

### Initial finite-field signature candidate

For residual d in GF(3)^n, construct a check matrix H with one all-ones
row followed by the base-three digits of each distinct channel index.
For n=64, four index-digit rows suffice; five trits total in H*d.
Any single nonzero residual produces nonzero signature. A weight-two
residual with nonzero sum is detected by the first row. If its sum is
zero, the two nonzero entries are opposites and distinct index columns
make at least one other row nonzero.

This establishes a design hypothesis with an elementary proof outline,
not an executed SPARK theorem. It detects weight one and two in this
declared model; it does not uniquely locate general two-fault patterns,
detect all higher-weight errors or correct arbitrary states. The
signature identifies a single changed position and value under the
single-error premise. Exhaustive small-domain oracle and executing
bounded SPARK contract required before promotion. Measure actual cost
including predicted signatures, checking and final verification.

For 64 channels the single/paired changed-coordinate domain contains
128 weight-one and 8,064 weight-two nonzero GF(3) vectors. Include all
in the bounded parity experiment. Also find explicit weight-three or
higher kernel collisions, and compare conventional coding-theoretic
checks of equivalent signature width. This is ordinary parity-check
design inspired by the perturbation question, not a new donor theorem.

## 4. Persistent perturbations and observability (H416)

In a real linear flow x'=Ax with A skew-symmetric, squared norm is
constant. A disturbance e obeying e'=Ae keeps its norm; neutral
stability is not attraction. If y=B x is a linear readout, a perturbation
can remain detectable, or be invisible to B. In a discrete bounded
linear model x_(k+1)=T x_k, test the stacked observation matrix
[B; BT; ...; BT^(m-1)] over the explicitly selected field. Rank and kernel
witnesses establish whether the chosen observations distinguish states
in that finite model. A scalar invariant alone cannot separate two
states on the same symmetry orbit.

Mandatory controls: norm-preserving signed permutations over integers,
a nontrivial GF(3) periodic map, same-norm distinct states, unobservable
subspace, symmetry-equivalent configurations and a deliberately
contractive rational model. Distinguish persistent detectable oscillation,
persistent invisible perturbation, actual decay, and a separately
verified checkpoint repair. Never infer a recovery mechanism from a
diagnostic periodicity or choose a symmetry-breaking rule without
stating its independent input.

## 5. Relevant open problem transfers

| Donor topic | QEC-ADA research interpretation | Explicit limit |
| --- | --- | --- |
| [OP5 #12](https://github.com/Moriarty1982/QuantumSphere-Unfold/issues/12) | Finite graph route coverage, blocked/unreachable/leakage/debt witnesses; typed local closure | No global/all-readout closure or safe routing inferred from zero registers |
| [C5 #13](https://github.com/Moriarty1982/QuantumSphere-Unfold/issues/13) | Separate exact zero, certified bounded residual, unresolved and refused | No tolerance-based exact recovery claim |
| [OP3 #131](https://github.com/Moriarty1982/QuantumSphere-Unfold/issues/131) | Triality, signed permutations, independent projector/subspace diagnostics | No three-generation physical derivation |
| [C6/T2 #14](https://github.com/Moriarty1982/QuantumSphere-Unfold/issues/14) | Composition/coverage audit, missing witness and unobserved fault-space inventory | Finite tested witnesses do not establish universal completeness |
| [OP2 #189](https://github.com/Moriarty1982/QuantumSphere-Unfold/issues/189) | Optional bounded spectral/adjoint checks, exact finite operator invariants | No physical Dirac existence or self-adjointness claim |
| [OP1 #10](https://github.com/Moriarty1982/QuantumSphere-Unfold/issues/10) | Exploratory mathematical reference, conditional rational/analytic comparisons | Remains separate from native admission and physical derivation |

C5 example: for positive rational r_0 and 0<q<1, r_n=q^n*r_0 stays
positive at every finite n. For r_0=1 and q=3/4 the detector threshold
1/256 is first reached at n=20, not an exact zero. Retain exact rational
counterexamples. A bounded residual needs a justified enclosure, not
merely a floating-point value close to zero.

## 6. Experimental design (to freeze before new evaluation)

Preserve QADA-201's preregistered protocol and evidence, including its
weak-check cancellation and index-swap counterexamples. Analyze the
already observed 1,200-trial cohort only retrospectively; do not relabel
it as blind. Establish a separate, prespecified prospective cohort with
at least 1,000 deterministic held-out trials, whole fault-family or
topology holdout where generalization is claimed, and evaluator-only
fault labels. Include clean, single, paired cancellation, swap,
norm-preserving, isospectral, stale, periodic, burst, multi-lane,
persistent and damaged-checkpoint cases. Retain ineffective injections
and all refusals. Unsupported common-mode corruption is not covered.

Compare equivalent fault tapes with:

1. Existing scalar GF(3) checksum and fixed exact inspection order.
2. Simple nonzero-residual ranking (no cryptanalysis).
3. Conventional parity checks, positional moments and coding-theoretic
   signatures of comparable width and cost.
4. Quadratic/trace, signed algebra, projector and associator signatures
   with explicit domain and hypotheses.
5. Annihilation and topology-informed localization.
6. Temporal diagnostics (frequency, IC, Kasiski/Friedman, Markov, runs,
   spectral) alone and incrementally on top of the simpler ranking.
7. Independent full-output verification as the reference admission gate.

A signature generated using the full exact reference is not a proof of
reduced recomputation. Distinguish reference-aided observations from
predictable cheap invariants and account for generating both.

Freeze seeds, symbolization, signature order/width, fault domains,
cost model, null models, window lengths, multiple-testing corrections
and primary metric before prospective evaluation. Proposed primary
endpoint: reduce missed corruptions relative to scalar checksum under
the same tape, with no increased incorrect admission; secondary
endpoints are localization/ambiguity and end-to-end cost. Set exact
promotion margins before execution. Require a separate ablation for
any claimed incremental benefit from statistical diagnostics. Retain
null/negative results.

## 7. Evidence and acceptance

- Count trial/fault denominators, effective injections, detected/missed,
  false alarm/refusal, recovered, rejected and incorrectly accepted
  separately. Distinguish exact versus signature-only results.
- Report fault-signature collision classes, ambiguous candidate sets,
  observation-matrix ranks and explicit invisible perturbations;
  no zero signature may authorize recovery.
- Require an independent expected-state oracle, immutable input identity,
  checked bounded retry and full verified admission. No changes to
  QADA-105 authority, trust quota or ledger semantics.
- Run exhaustive single/paired finite-domain checks and independent
  counterexamples, at least 1,000 prospective held-out trials and
  semantic replay. Any wrong acceptance blocks admission for that domain.
- Record raw balanced equivalent-workload timing, observation setup,
  signature calculation/storage, localization, checkpoint and final
  verification overhead. Fewer inspections do not imply faster execution.
- Native bounded arithmetic and gate properties belong in Ada/SPARK;
  general trace identities, real analysis and abstract observability
  statements may remain in Lean. Record actual proof status, assumptions,
  independently verified refinement and tests separately.
- Retain the original protocol, exact commit/tree and source/binary
  identities, deterministic receipts, separate timing observations and
  explicit QUALIFIED/EXPERIMENTAL/NEGATIVE/BLOCKED/DEFERRED dispositions.

Integration targets QADA-202 through QADA-206; no new release commitment.
The result may be a negative observability theorem or an inexpensive
diagnostic, not necessarily a new recovery algorithm.

**A perturbation is information only when the observation distinguishes it.
A stable state is not necessarily a correct state.**
