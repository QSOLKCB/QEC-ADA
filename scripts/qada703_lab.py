# SPDX-License-Identifier: MPL-2.0
"""QADA-703 paired ideal GKP displacement laboratory, Python stdlib."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
from random import Random
import sys

from dec import e8, gkp

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ("dec/e8.py", "dec/gkp.py", "dec/qec_e8.ads", "dec/qec_e8.adb",
           "dec/qec_e8_cli.adb", "qada701.gpr", "scripts/qada703_lab.py")
PARAMETERS = dict(sigma=0.125, peak=0.6, period=32, spatial=0.75, temporal=0.9)


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"),
                       allow_nan=False) + "\n").encode("ascii")


def tapes(seed, trials):
    """Paired Gaussian innovations. Fresh state for each invocation."""
    if type(seed) is not int or not 0 <= seed < 2**64:
        raise ValueError("expected uint64 seed")
    if type(trials) is not int or not 1 <= trials <= 20_000:
        raise ValueError("expected 1..20000 trials")
    rng = Random(seed)
    p = PARAMETERS
    phase = rng.random()*math.tau
    spatial, temporal = p["spatial"], p["temporal"]
    streams = {k: [] for k in ("gaussian", "periodic_axis", "periodic_diagonal",
                               "spatial", "temporal")}
    # Freeze the observable ticks before either decoder sees a syndrome.
    def record(name, x):
        streams[name].append(tuple(round(v*math.sqrt(2)*e8.SCALE) for v in x))

    for t in range(trials):
        noise = [rng.gauss(0, p["sigma"]) for _ in range(8)]
        common = rng.gauss(0, p["sigma"])
        tone = p["peak"]*math.sin(phase + math.tau*(t % p["period"])/p["period"])
        record("gaussian", noise)
        record("periodic_axis", [noise[0]+tone, *noise[1:]])
        record("periodic_diagonal", [v+tone/math.sqrt(8) for v in noise])
        record("spatial", [math.sqrt(1-spatial)*v + math.sqrt(spatial)*common
                           for v in noise])
        state = noise if t == 0 else [
            temporal*old + math.sqrt(1-temporal**2)*v
            for old, v in zip(state, noise, strict=True)]
        record("temporal", state)
    return streams


def evaluate(code, tape, native):
    measurements = [gkp.syndrome(code, point) for point in tape]
    corrections = gkp.recover(code, measurements, native)
    labels = []
    trace = sha256()
    for x, m, c in zip(tape, measurements, corrections, strict=True):
        residual = gkp.add(x, c)
        label = gkp.classify(code, residual)
        if label is None:
            raise ArithmeticError("correction left a nonzero syndrome")
        # Independent membership gate, without the Darboux inverse.
        if code == "e8":
            success = all(k % 2 == 0 for k in residual) and e8.member(
                tuple(k//2 for k in residual))
        else:
            success = all(k % (2*e8.SCALE) == 0 for k in residual)
        if (label == 0) != success:
            raise ArithmeticError("stabilizer classification mismatch")
        labels.append(label)
        trace.update(canonical([x, m, c, label]))
    return {"logical_paulis_hex": bytes(labels).hex(),
            "failures": sum(bool(v) for v in labels), "trace_sha256": trace.hexdigest()}


def run(seed, trials, native=None):
    streams = tapes(seed, trials)
    binary = None if native is None else sha256(Path(native).read_bytes()).hexdigest()
    results = {}
    for family, tape in streams.items():
        square = evaluate("square", tape, None)
        lattice = evaluate("e8", tape, native)
        pairs = [0]*4
        for a, b in zip(bytes.fromhex(square["logical_paulis_hex"]),
                        bytes.fromhex(lattice["logical_paulis_hex"]), strict=True):
            pairs[2*bool(a)+bool(b)] += 1
        results[family] = dict(tape_sha256=sha256(canonical(tape)).hexdigest(),
                               square=square, e8=lattice, paired=dict(zip(
                                   ("neither", "e8_only", "square_only", "both"), pairs)))
    return dict(schema="qada703.ideal.v1", geometry=e8.verify(), seed=seed,
                trials_per_family=trials, parameters=dict(PARAMETERS), scale=e8.SCALE,
                sources={f: sha256((ROOT/f).read_bytes()).hexdigest() for f in SOURCES},
                native_sha256=binary, families=results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=703)
    parser.add_argument("--trials", type=int, default=1024)
    parser.add_argument("--native", type=Path)
    parser.add_argument("--verify", type=Path, help="recompute and compare exact bytes")
    args = parser.parse_args()
    data = canonical(run(args.seed, args.trials, args.native))
    if args.verify is None:
        sys.stdout.buffer.write(data)
    elif args.verify.read_bytes() != data:
        parser.error("receipt differs from replay")
    else:
        print("verified", sha256(data).hexdigest())


if __name__ == "__main__":
    main()
