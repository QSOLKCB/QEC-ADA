# QADA-504 — frozen switching contract

Baseline a5ce31a775cf00b8951878afcdeb7c51b489338c, tree fca668e660965d4b094c749a688efa7a2010b097. QEC v176.5 source snapshot c514a4ecd2a9bd815558010e1b3f7821f3bce588 (MPL-2.0): pin and verify 13 docs/source/license anchors. Consult Strowger, Panel, Crossbar contention/continuity, ESS, digital TDM and packet contracts; derive a NEW bounded transport abstraction, not donor parity or historical hardware emulation. No donor execution, no prior decoder changes.

A batch is a closed logical-time schedule, not a network server. 4 ingress, 4 egress, two middle nodes, 28 possible named resources (8 ingress links, 8 egress links, 4 ingress ports, 4 egress ports, 2 middle locks, 2 sender locks). Two-edge routes are sparse; initial state empty; no persistent ownership. IDs 1..64 follow nondecreasing arrival tick and input position. Epoch 0..65535; ticks 0..4095; TTL 1..16; queue bound 0..4. Six numeric fields per request: tick, src, dst, kind (0 ideal, 1 imperfect), opaque syndrome byte, fault code (0 none, 1 drop, 2 duplicate, 3 delay+8, 4 flip bit zero, 5 late by TTL+1, 6 wrong destination). Input rejects noncanonical numeric syntax, malformed rows and extra input. Explicit resource reservation until finish, release before later allocation at same tick; future reservations conservatively block earlier gaps. No wall-clock latency claims.

Modes:
- Strowger: immediate first-free trunk, 3 ticks, middle lock.
- Panel: sealed endpoint selects preferred trunk floor(dst/2), fallback other; sender lock per source parity and middle lock; 4 ticks. Control plan implicit in immutable request + mode; not full historical sender-program schema.
- Crossbar: immediate first-free two-stage links, ingress/egress ownership, 2 ticks.
- ESS: same crossbar, destination-parity priority, one retry at +2 ticks, 2 ticks duration.
- TDM: fixed trunk dst mod 2, next eligible tick congruent dst mod 4, 1 tick, middle lock.
- Packet: earliest ordered available route within deadline, 2 ticks and middle lock; bound future-start reservations per source at arrival. One-byte packets, no fragmentation or real network.

Independent Python interval oracle compares every native allocation and wire observation, walks actual selected edges, verifies ownership nonoverlap and bounded release. Receiver sorts observations by logical arrival, checks full sealed envelope identity and byte, refuses duplicates/missing/late/misroute/corruption and both endpoints of per-stream inversions. Hashes identify canonical JSON, not authentication; this is a trusted-intake reference comparison, not real authenticated channel security. Do not pass planted faults into decoder. Keep ideal versus imperfect observation kind, with separate readout evaluator using QADA-502 syndrome-only table; transport correctness is not measurement correctness or logical recovery.

Freeze 168 batches: six modes, four 64-request clean byte sweeps each, six paired fault batches, contention and deadline controls, sixteen seeded 24-request pressure batches per mode. Preserve all outcomes, full inputs, allocations, continuity witnesses, wire records and receiver decisions. Exact replay rejects a rehashed forgery; no result promotion from digest alone. No timing or hardware claims. Owner qualification separate.
