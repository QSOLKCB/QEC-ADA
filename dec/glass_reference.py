# SPDX-License-Identifier: MPL-2.0
"""Independent fixed packed-ququart oracle; physical truth is evaluator-only."""
from itertools import product

GENERATORS = ("XZZXI", "IXZZX", "XIXZZ", "ZXIXZ")
PAULIS = "IXZY"


def bounded(value, limit):
    if type(value) is not int or not 0 <= value < limit:
        raise ValueError("out-of-domain integer")
    return value


def encode(word):
    return sum(((c in "XY") << i) | ((c in "ZY") << (i + 5))
               for i, c in enumerate(word))


def lane_measure(lane):
    word = tuple(PAULIS[((lane >> i) & 1) + 2 * ((lane >> (i + 5)) & 1)]
                 for i in range(5))
    return sum((sum(a != "I" and b != "I" and a != b
                    for a, b in zip(word, g)) % 2) << j
               for j, g in enumerate(GENERATORS))


def measure(pattern):
    bounded(pattern, 1 << 20)
    return lane_measure(pattern & 1023) | (lane_measure(pattern >> 10) << 4)


def representatives():
    table = {0: 0}
    for site in range(5):
        for a, b in product(PAULIS, repeat=2):
            if a == b == "I":
                continue
            lo = encode("I" * site + a + "I" * (4 - site))
            hi = encode("I" * site + b + "I" * (4 - site))
            pattern = lo | (hi << 10)
            s = measure(pattern)
            if s in table:
                raise RuntimeError("reference radius-one collision")
            table[s] = pattern
    if len(table) != 76:
        raise RuntimeError("reference table incomplete")
    return table


def stabilizers():
    span = {0}
    for word in GENERATORS:
        value = encode(word)
        if lane_measure(value) != 0:
            raise RuntimeError("reference noncommuting generator")
        span |= {e ^ value for e in span}
    if len(span) != 16:
        raise RuntimeError("reference dependent generators")
    return span


def evaluate(error, syndrome, correction):
    """Offline truth lane only; never called to select a correction."""
    bounded(error, 1 << 20)
    bounded(syndrome, 256)
    if measure(error) != syndrome:
        raise ValueError("error truth does not match observation")
    if correction is None:
        return "DETECTED_UNRESOLVED"
    bounded(correction, 1 << 20)
    if measure(correction) != syndrome:
        raise ValueError("correction does not cancel syndrome")
    residual = error ^ correction
    span = stabilizers()
    return ("CORRECTED" if (residual & 1023) in span and (residual >> 10) in span
            else "LOGICAL_FAILURE")
