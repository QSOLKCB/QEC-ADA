# MISSION QEC-ADA IV — THE ADAPTIVE QUANTUM DECODER

**Active programme; target v4.0.0.** Candidate milestones are not releases.
Owner released v3.0.0 at 8aa48f823e0f17e09e420c822f228213495bc657.
New decoder implementations live in [dec/](dec/); preserve historical decode/.
QADA-400 is the initial v3.1.0 implementation candidate; see its [protocol](research/QADA400_PROTOCOL.md) and [guide](docs/QADA400_DECODER_INTERFACE.md).
Preserve conventional decoder research and negative persistence evidence.

| Milestone | Candidate | Scope |
| --- | --- | --- |
| QADA-400 | v3.1.0 | Common syndrome-only decoder interface; exact small-code oracle and frozen baselines |
| QADA-401 | v3.2.0 | Scalable native GF(2)/GF(3) BP, bounded iterations, degeneracy and exact classification |
| QADA-402 | v3.3.0 | Beyond-radius-one candidate search, ambiguity/refusal, CSS Pauli X/Z/Y joint priors |
| QADA-403 | v3.4.0 | Phase 1J repeated/noisy syndrome decoding with explicit spacetime error model |
| QADA-404 | v3.5.0 | Geometry-aware correlations, independent code-family holdouts and source-pinned comparisons |
| QADA-405 | v3.6.0 | Qualified persistence-assisted inference as a separate experimental comparator |
| QADA-406 | v4.0.0 | Logical-outcome, performance, proof and release qualification |

Preserve the [decoder inventory](decode/README.md), all native radius-one
kernels, the v1.0.0 and v2.0.0 baselines, and the unpromoted QADA-104 finding.
Before each trial freeze code, syndrome/noise model, prior, training/held-out
families, logical outcome definitions and improvement criterion. Decoders
receive only admitted code, measured syndromes and allowed priors, never
planted error or evaluator logical labels. Classify residuals independently
against stabilizer row spaces and distinguish logical failure from unresolved
syndrome. A zero syndrome does not establish correct logical recovery.
Report logical error rates, unresolved rates, coverage, latency, memory,
and matched uncertainty; no tuning against holdouts. Compare classical
computational faults separately from quantum error models. Distinguish
ideal syndrome, phenomenological repeated measurement and circuit-level
models; no threshold or hardware claim without separately qualified evidence.
Persistence may rank proposals, never grant correctness. Do not hide
negative results or promote a candidate just because it reduces refusals.
No automatic merge, tag or publication.

## QADA-MINE-001 — THE QEC KNOWLEDGE EXCAVATION

Permanent companion across QADA-400–406; see [the pinned catalogue and offline workflow](research/mine/README.md).
Use a milestone dossier before implementation, distinguish advisory and
static evidence from actual executing equivalence, and preserve source
pins, negative controls and independent logical-outcome qualification.
No additional release number or decoder authority is conferred.

### QADA-401 pre-implementation research gate

Review [QADA-MINE-002 — The Five Excavations](research/mine/QADA401_EXCAVATION.md)
before freezing the BP protocol. Keep exact finite-field construction,
conventional sparse message passing, marginal versus joint inference,
dependency-complete reuse and logical-outcome qualification distinct.
Do not claim that the excavation itself implements or qualifies native BP.

QADA-401 v3.2.0 implementation candidate: [protocol](research/QADA401_PROTOCOL.md)
and [guide](docs/QADA401_BELIEF_PROPAGATION.md). Fixed sparse split-CSS
flooding and separate exact-dependency reuse; qualification pending.

QADA-402 v3.3.0 candidate: [joint Pauli protocol](research/QADA402_PROTOCOL.md)
and [implementation guide](docs/QADA402_JOINT_DECODER.md). Preserve
[QADA-401 owner results](research/QADA401_OWNER_RESULTS.md); qualify
bounded search and ambiguity independently. No promotion.

## QADA-OPT-001 — The Toolchain Revolution

Independent tooling companion before QADA-403: [protocol](research/QADA_OPT001_PROTOCOL.md)
and [guide](docs/QADA_OPT001_TOOLCHAIN.md). Bun 1.4.5, finite Ada batch
workers and five-mode matched performance qualification; adoption deferred.

## QADA-403 — The Spacetime Decoder

Phase 1J v3.4.0 candidate: [protocol](research/QADA403_PROTOCOL.md) and
[guide](docs/QADA403_SPACETIME_DECODER.md). Explicit data/readout histories,
perfect terminal boundary, bounded joint BP and affine search; exact tiny
history oracle and Python/Bun batch parity. Qualification pending.

## QADA-404 — The Correlation Engine

v3.5.0 candidate: [protocol](research/QADA404_PROTOCOL.md),
[guide](docs/QADA404_CORRELATION_ENGINE.md) and preserved
[QADA-403 owner results](research/QADA403_OWNER_RESULTS.md).
Geometry-aware candidate cost ablations, independent code-family holdouts,
QEC/INVARIANT source pins and native batch parity. Qualification pending.

## QADA-405 — The Persistent Decoder

v3.6.0 candidate: [protocol](research/QADA405_PROTOCOL.md) and
[guide](docs/QADA405_PERSISTENT_DECODER.md). Frozen observation archive,
conditional and shuffled ranking ablations, guarded coset preservation,
family holdouts and independent native batch qualification. No promotion.

## QADA-406 — The Adaptive Quantum Decoder

v4.0.0 release candidate: [frozen protocol](research/QADA406_PROTOCOL.md),
[guide and release checklist](docs/QADA406_ADAPTIVE_DECODER.md), and
[QADA-405 owner results](research/QADA405_OWNER_RESULTS.md). Exact
geometry-equivalent zero-history routing and separate consensus refusal,
final matched logical outcomes, paired native timing, cost probe and
scoped SPARK proof gate. Owner qualification and release pending.

## QADA-OPT-002 — Qualification Acceleration

Pre-release tooling companion: [protocol](research/QADA_OPT002_PROTOCOL.md)
and [guide](docs/QADA_OPT002_QUALIFICATION.md). Exact seven-policy
materialization, archive indexes, complete original/optimized comparison,
progress and separate receipt replay. No change to the released decoder
semantics or proof scope; owner qualification pending.
