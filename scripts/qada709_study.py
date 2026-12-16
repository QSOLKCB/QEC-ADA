# SPDX-License-Identifier: MPL-2.0
"""QADA-709 held-out comparison. The five site streams are never interleaved in time."""
from collections import Counter

from dec import gkp, harmonic, nested as n, nested_reference as ref
from dec.nested_reference import require
from scripts import qada706_lab as lab, qada708_inquisition as audit

SEEDS = (2709, 2710, 2711, 2712, 2713)
FRAMES, DELAY, BUDGET = 256, 2, 1100
GRIDS = ("e8", "square")
LAYOUTS = ("separate", "replicated")


def inner(grid, shifted, binary):
    scored = lab.base.evaluate(grid, shifted, binary)
    labels = bytes.fromhex(scored["logical_paulis_hex"])
    for x, label in zip(shifted, labels, strict=True):
        ref.check_inner(grid, x, label)
    return labels, scored["trace_sha256"]


def combine(grid, streams, native):
    if len(streams) != 5 or any(type(s) is not bytes for s in streams):
        raise ValueError("expected five site byte streams")
    rows = [bytes(row) for row in zip(*streams, strict=True)]
    require(rows, "empty experiment")
    outcomes = n.simulate(rows, native)
    audit.validate(rows, outcomes)
    counts = Counter(a.status for a in outcomes)
    records = []
    for row, a in zip(rows, outcomes, strict=True):
        if a.frame is not None:
            # Apply each outer frame in displacement space and remeasure its
            # Pauli class. No physical actuator is assumed for frame tracking.
            original = n.lift(grid, row)
            frame = n.lift(grid, a.frame)
            after = bytes(gkp.classify(grid, gkp.add(x, u))
                          for x, u in zip(original, frame, strict=True))
            require(after == bytes(x ^ u for x, u in zip(row, a.frame, strict=True)),
                    "lifted frame mismatch")
            require(ref.outcome(after) == (bytes(2), bytes(5), a.logical),
                    "post-frame logical mismatch")
        records.append([row.hex(), a.measured.hex(),
                        None if a.frame is None else a.frame.hex(), a.logical])
    return dict(counts={k: counts[k] for k in n.OUTCOMES}, records=records,
                block_zero_failures=sum(bool(r[0]) for r in rows))


def contrasts(results):
    def kind(row):
        return 2 if row[-1] is None else int(row[-1] != 0)
    out = {}
    for a, b in (("off", "counter"), ("off", "shield"), ("counter", "shield")):
        cells = [[0]*3 for _ in range(3)]
        for left, right in zip(results[a]["records"], results[b]["records"], strict=True):
            cells[kind(left)][kind(right)] += 1
        out[a+"_to_"+b] = cells
    return out


def experiment(bins):
    sites = [lab.sources(seed, FRAMES) for seed in SEEDS]
    results = {}
    for family in sites[0][0]:
        metadata = []
        inner_streams = {(g, arm): [] for g in GRIDS for arm in lab.ARMS}
        for tapes, sensors in sites:
            tape, sensor = tapes[family], sensors[family]
            commands = harmonic.decisions(sensor, DELAY, BUDGET, bins["controller"])
            info = dict(tape=lab.digest(tape), sensor=lab.digest(sensor),
                        commands=lab.digest([d.wire() for d in commands]), arms={})
            for arm in lab.ARMS:
                drive = lab.applied(commands, DELAY, arm)
                shifted = [gkp.add(x, u) for x, u in zip(tape, drive, strict=True)]
                info["arms"][arm] = dict(drive=lab.digest(drive))
                for grid in GRIDS:
                    labels, trace = inner(grid, shifted, bins["e8"] if grid == "e8" else None)
                    inner_streams[grid, arm].append(labels)
                    info["arms"][arm][grid] = trace
            metadata.append(info)
        family_record = {"sites": metadata}
        for layout in LAYOUTS:
            family_record[layout] = {}
            for grid in GRIDS:
                arms = {}
                for arm in lab.ARMS:
                    streams = inner_streams[grid, arm]
                    if layout == "replicated":
                        streams = [streams[0]]*5
                    result = combine(grid, streams, bins["nested"])
                    if layout == "replicated":
                        # Any repeated nonidentity error is a transversal logical.
                        require(all(r[1] == "0000" and r[3] == v for r, v in
                                    zip(result["records"], streams[0], strict=True)),
                                "common-mode witness lost")
                    arms[arm] = result
                family_record[layout][grid] = dict(arms=arms, paired=contrasts(arms))
        results[family] = family_record
    return dict(schema="qada709.study.v1", site_seeds=SEEDS, frames=FRAMES,
                delay=DELAY, budget=BUDGET, outcomes=n.OUTCOMES, families=results)
