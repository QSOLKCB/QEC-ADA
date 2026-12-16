# SPDX-License-Identifier: MPL-2.0
"""Paired, delayed feedforward study with separate spectator and evaluator."""
import argparse
from collections import Counter
from hashlib import sha256
import math
from pathlib import Path
from random import Random
import sys

from dec import e8, harmonic as h
from scripts import qada703_lab as base

SOURCES = base.SOURCES + ("dec/harmonic.py", "dec/qec_shield.ads",
                          "dec/qec_shield.adb", "dec/qec_shield_cli.adb",
                          "qada706.gpr", "scripts/qada706_lab.py")
SENSOR_SD = 0.05
OBLIQUE = (3, 2, 1, 0, 1, -1, 0, 1)
ARMS = ("off", "counter", "shield")


def digest(data):
    return sha256(base.canonical(data)).hexdigest()


def ticks(values):
    return tuple(round(v*math.sqrt(2)*e8.SCALE) for v in values)


def sources(seed, frames):
    """Simulate the physical and sensor branches of a common source.

    Rebuild classical latents in QADA-703 draw order. No controller has
    access to the generator state, family, planted phase or private noise.
    """
    tapes = base.tapes(seed, frames)
    p = base.PARAMETERS
    source = Random(seed)
    sensor = Random(seed ^ 0x704)
    companion = Random(seed ^ 0x706)
    phase = source.random()*math.tau
    names = (*tapes, "oblique", "late90", "dropout", "false_tone")
    sensors = {key: [] for key in names}
    tapes.update(oblique=[], late90=tapes["periodic_diagonal"],
                 dropout=tapes["periodic_axis"], false_tone=tapes["gaussian"])
    for t in range(frames):
        noise = [source.gauss(0, p["sigma"]) for _ in range(8)]
        common = source.gauss(0, p["sigma"])
        eps = [sensor.gauss(0, SENSOR_SD) for _ in range(8)]
        theta = phase + math.tau*(t % p["period"])/p["period"]
        tone = p["peak"]*math.sin(theta)
        axis = [tone]+[0]*7
        diag = [tone/math.sqrt(8)]*8
        oblique = [tone*k/math.sqrt(h.norm2(OBLIQUE)) for k in OBLIQUE]
        tapes["oblique"].append(ticks(h.add(noise, oblique)))
        # A second AR process shares half the innovation variance.
        innovation = [(v+companion.gauss(0, p["sigma"]))/math.sqrt(2) for v in noise]
        rho = p["temporal"]
        ar = innovation if not t else [
            rho*u+math.sqrt(1-rho*rho)*v for u, v in zip(ar, innovation, strict=True)]
        latent = dict(gaussian=h.ZERO, periodic_axis=axis, periodic_diagonal=diag,
                      spatial=[math.sqrt(p["spatial"])*common]*8, temporal=ar,
                      oblique=oblique, late90=[-p["peak"]*math.cos(theta)/math.sqrt(8)]*8,
                      dropout=axis, false_tone=diag)
        for key, reading in latent.items():
            v = None if key == "dropout" and t % 96 == 63 else ticks(h.add(reading, eps))
            sensors[key].append(v)
    return tapes, sensors


def paired(old, new):
    a, b = (bytes.fromhex(item["logical_paulis_hex"]) for item in (old, new))
    return dict(improved=sum(bool(x) and not y for x, y in zip(a, b, strict=True)),
                regressed=sum(not x and bool(y) for x, y in zip(a, b, strict=True)))


def applied(commands, delay, arm):
    """Already issued drives remain in flight through a later sensor gap."""
    h.check(delay, 1, h.W)
    if arm not in ARMS:
        raise ValueError("unknown controller")
    return [h.ZERO if t < delay or arm == "off" else getattr(commands[t-delay], arm)
            for t in range(len(commands))]


def study(tape, samples, delay, budget, controller, decoder):
    if len(tape) != len(samples):
        raise ValueError("unpaired tape and sensor")
    commands = h.decisions(samples, delay, budget, controller)
    issued = commands[:max(0, len(commands)-delay)]
    scores = {}
    for arm in ARMS:
        drive = applied(commands, delay, arm)
        shifted = [h.add(x, u) for x, u in zip(tape, drive, strict=True)]
        scores[arm] = dict(energy=sum(map(h.norm2, drive)),
                           applied_sha256=digest(drive),
                           square=base.evaluate("square", shifted, None),
                           e8=base.evaluate("e8", shifted, decoder))
    contrasts = {
        f"{a}_to_{b}": {code: paired(scores[a][code], scores[b][code])
                       for code in ("square", "e8")}
        for a, b in (("off", "counter"), ("off", "shield"), ("counter", "shield"))
    }
    return dict(tape_sha256=digest(tape), sensor_sha256=digest(samples),
                decisions_sha256=digest([c.wire() for c in commands]),
                status_counts=dict(Counter(c.status for c in commands)),
                locked_bins=dict(Counter(str(c.frequency) for c in commands if c.status == "LOCK")),
                redirected=sum(c.choice != 0 for c in issued),
                margin_improvements=sum(h.pressure(h.add(c.prediction, c.shield)) <
                                        h.pressure(h.add(c.prediction, c.counter)) for c in issued),
                arms=scores, contrasts=contrasts)


def run(seed=706, frames=1024, delay=2, budget=1100, controller=None, decoder=None):
    h.check(seed, 0, 2**64-1)
    h.check(delay, 1, h.W)
    h.check(frames, h.W+delay, 20_000)
    h.check(budget, 0, 4096)
    if (controller is None) != (decoder is None):
        raise ValueError("supply both native binaries or neither")
    binaries = None if controller is None else {
        key: sha256(Path(path).read_bytes()).hexdigest()
        for key, path in (("controller", controller), ("decoder", decoder))}
    tapes, sensors = sources(seed, frames)
    families = {name: study(tape, sensors[name], delay, budget, controller, decoder)
                for name, tape in tapes.items()}
    return dict(schema="qada706.causal.v1", seed=seed, frames_per_family=frames,
                delay=delay, budget=budget, sensor_sd=SENSOR_SD, oblique=OBLIQUE,
                displacement=dict(base.PARAMETERS), scale=e8.SCALE,
                sources={p: sha256((base.ROOT/p).read_bytes()).hexdigest() for p in SOURCES},
                native=binaries, families=families)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=706)
    parser.add_argument("--frames", type=int, default=1024)
    parser.add_argument("--delay", type=int, default=2)
    parser.add_argument("--budget", type=int, default=1100)
    parser.add_argument("--controller", type=Path)
    parser.add_argument("--decoder", type=Path)
    parser.add_argument("--verify", type=Path)
    args = parser.parse_args()
    try:
        data = base.canonical(run(args.seed, args.frames, args.delay, args.budget,
                                  args.controller, args.decoder))
    except ValueError as exc:
        parser.error(str(exc))
    if args.verify is None:
        sys.stdout.buffer.write(data)
    elif args.verify.read_bytes() != data:
        parser.error("receipt differs from replay")
    else:
        print("verified", sha256(data).hexdigest())


if __name__ == "__main__":
    main()
