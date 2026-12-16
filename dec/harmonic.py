# SPDX-License-Identifier: MPL-2.0
"""QADA-704–706. Causal reference controller, integer y ticks throughout."""
from collections import deque
from dataclasses import dataclass
from math import isqrt
from pathlib import Path
import subprocess

from . import e8

W = 32
Q = 32768
COS = (32768, 32138, 30274, 27246, 23170, 18205, 12540, 6393,
       0, -6393, -12540, -18205, -23170, -27246, -30274, -32138,
       -32768, -32138, -30274, -27246, -23170, -18205, -12540, -6393,
       0, 6393, 12540, 18205, 23170, 27246, 30274, 32138)
BINS = (1, 2, 3, 4)
ZERO = e8.ZERO
ROOTS = tuple(sorted(tuple(k//e8.HALF for k in r) for r in e8.roots()))


def check(n, lo, hi):
    if type(n) is not int or not lo <= n <= hi:
        raise ValueError(f"expected integer in [{lo}, {hi}]")
    return n


def sample(v):
    if v is not None:
        for k in e8.vector(v):
            check(k, -16384, 16384)
    return v


def rounded(n, d):
    return (1 if n >= 0 else -1)*((abs(n)+d//2)//d)


def norm2(v):
    return sum(k*k for k in v)


def add(a, b):
    return tuple(x+y for x, y in zip(a, b, strict=True))


@dataclass(frozen=True)
class Decision:
    status: str
    frequency: int = 0
    energy: int = 0
    cosine: tuple = ZERO
    sine: tuple = ZERO
    prediction: tuple = ZERO
    counter: tuple = ZERO
    shield: tuple = ZERO
    choice: int = 0

    def wire(self):
        return (self.status, self.frequency, self.energy, *self.cosine, *self.sine,
                *self.prediction, *self.counter, *self.shield, self.choice)


def observe(window):
    """DFT coefficients relative to the oldest of 32 consecutive measurements."""
    if len(window) != W or any(sample(v) is None for v in window):
        raise ValueError("incomplete window")
    channels = tuple(zip(*window))
    best = None
    for b in BINS:
        def coefficient(shift):
            weights = tuple(COS[(b*t-shift) % W] for t in range(W))
            return tuple(rounded(e8.dot(c, weights), W*Q//2) for c in channels)
        a, s = coefficient(0), coefficient(W//4)
        power = norm2(a)+norm2(s)
        if best is None or power > best[0]:
            best = power, b, a, s
    power, b, a, s = best
    energy = sum(map(norm2, window))
    locked = power >= 512**2 and 5*W*power >= 6*energy
    return Decision("LOCK" if locked else "HOLD", b, energy, a, s)


def forecast(observation, delay):
    check(delay, 1, W)
    if observation.status != "LOCK":
        return ZERO
    j = observation.frequency*(W-1+delay)
    return tuple(rounded(a*COS[j % W]+s*COS[(j-W//4) % W], Q)
                 for a, s in zip(observation.cosine, observation.sine, strict=True))


def scale_to(v, energy):
    """Project along v to a given squared radius, rounding toward zero."""
    n = norm2(v)
    if not n:
        return ZERO
    return tuple((1 if k >= 0 else -1)*isqrt((k*k*energy)//n) for k in v)


def pressure(v):
    """Maximum inner product with a doubled E8 root in O(8 log 8)."""
    a = sorted(map(abs, v))
    half = sum(a) - 2*a[0]*(sum(k < 0 for k in v) % 2)
    return max(2*(a[-1]+a[-2]), half)


def drives(prediction, budget):
    """Choose from direct, facet and blended drives under the direct energy cap."""
    check(budget, 0, 4096)
    for k in e8.vector(prediction):
        check(k, -65536, 65536)
    inverse = tuple(-k for k in prediction)
    cap = budget**2
    if norm2(inverse) <= cap:
        return inverse, inverse, 0
    direct = scale_to(inverse, cap)
    energy = norm2(direct)
    # First maximum in lexicographic order of doubled roots.
    root = max(ROOTS, key=lambda r: e8.dot(r, prediction))
    facet = scale_to(tuple(-k for k in root), energy)
    blend = scale_to(add(direct, facet), energy)
    candidates = (direct, facet, blend)

    def rank(i):
        residual = add(prediction, candidates[i])
        return pressure(residual), norm2(residual), norm2(candidates[i]), i

    choice = min(range(3), key=rank)
    return direct, candidates[choice], choice


def controller(samples, delay, budget):
    """One decision per input. A missing reading discards all phase history."""
    check(delay, 1, W)
    check(budget, 0, 4096)
    window = deque(maxlen=W)
    for v in samples:
        if sample(v) is None:
            window.clear()
            yield Decision("GAP")
            continue
        window.append(v)
        if len(window) < W:
            yield Decision("WARM")
            continue
        obs = observe(window)
        prediction = forecast(obs, delay)
        yield Decision(obs.status, obs.frequency, obs.energy, obs.cosine, obs.sine,
                       prediction, *drives(prediction, budget))


def decisions(samples, delay, budget, native=None):
    """Compare all native fields before admitting any issued command."""
    data = tuple(samples)
    ref = list(controller(data, delay, budget))
    if native is None:
        return ref
    lines = ("-" if v is None else " ".join(map(str, v)) for v in data)
    result = subprocess.run([str(Path(native).resolve()), str(delay), str(budget)],
                            input="".join(row+"\n" for row in lines), capture_output=True,
                            text=True, check=True, timeout=90)
    rows = result.stdout.splitlines()
    if result.stderr or len(rows) != len(ref):
        raise ValueError("incomplete or noisy native controller")
    actual = []
    for i, (row, expected) in enumerate(zip(rows, ref, strict=True)):
        status, *numbers = row.split()
        wire = (status, *map(int, numbers))
        if wire != expected.wire():
            raise ArithmeticError(f"native controller mismatch at sample {i}")
        actual.append(Decision(*wire[:3], *(wire[k:k+8] for k in range(3, 43, 8)), wire[-1]))
    return actual
