# QEC-ADA architecture

## Principles

QEC-ADA develops native, bounded kernels against independently specified,
versioned test vectors. Decoding, observation and governance retain separate
trust boundaries. No reference documentation implies feature completeness.

~~~text
  pinned QEC documents / fixtures
                   |
                   v
        mathematical contracts
                   |
           +-------+-------+
           |               |
       codes/GF(3)     invariants/SPARK
           |               |
           v               v
       decode/native --> independent verification
           |
           v
     native CLI (Ada)          gui/ (read-only docs + demo)
           |                            |
           +--- canonical future receipts <--+
~~~

The diagram above describes the original bootstrap composition. Native
CLIs now also expose bounded fixed/configurable qutrit and periodic toric
decoders, binary CSS residual classification and separate Generation II
research executables. See the [decoder capability index](../decode/README.md)
for exact domains, the [completed Generation II roadmap](../ROADMAP-V2.md)
for classical fault observation, recovery, algebraic addressing and guarded
routing, and the [active Generation III roadmap](../ROADMAP-V3.md) for
persistence research. Advanced decoding is deferred to [Generation IV](../ROADMAP-V4.md).
The GUI remains a separate JavaScript demonstration and documentation
browser; it is not a general native decoder interface.

## Intended layers

1. `codes/` — exact algebraic types, field operations and bounded native decoder kernels.
2. `decode/` — syndrome operators and future stable decoder contracts.
3. `invariants/` — executable and formally dischargeable properties.
4. `fixtures/` — immutable reference vectors and checked source identity.
5. `research/` — candidate experiments, no automatic promotion.
6. `src/` — CLI front-end without mathematical state hidden in the UI.
7. `gui/` — optional offline presentation, never proof authority.

Keep source metadata and baseline hashes immutable. No wall-clock or ambient
randomness in mathematics. Optional benchmarks must identify hardware,
compiler, and measurement limitations.

## Historical Phase 1A — bounded native decoder + immutable routing extension

- `codes/qec_qutrit.*` contains the cyclic five-qutrit stabilizer checks,
  scalar and OPT-equivalent syndrome calculations, a fixed coset-leader
  table and independent stabilizer-span membership.
- `routing/qec_routing.*` implements first-free selection from explicit
  availability snapshots. It does not update state or create QEC receipts.
- Scalar parity, exhaustive optimization equivalence and negative-case
  checks are part of CI; reference identity is tied to the pinned QEC donor.
- In Phase 1A the CLI was the composition boundary. The offline GUI remains an
  educational document and GF(3) demonstration, not a native Ada decoder UI.

See [Phase 1A](PHASE1A_DECODER_ROUTING.md).
