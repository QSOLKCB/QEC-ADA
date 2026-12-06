# SPDX-License-Identifier: MPL-2.0
"""Finite binary diagnostic analogues; no correction or admission authority."""
from functools import lru_cache
from fractions import Fraction
from itertools import combinations

METRICS = ("frequency", "IC", "Kasiski", "Friedman", "runs", "Markov", "spectral")


def statistics(bits):
    n = len(bits)
    ones = sum(bits)
    positions = [i for i, b in enumerate(bits) if b]
    gaps = [b-a for a, b in zip(positions, positions[1:])]
    kasiski = max(sum(g % lag == 0 for g in gaps) for lag in (2, 3, 4))
    friedman = max(sum(a == b for a, b in zip(bits, bits[lag:]))
                   for lag in (2, 3, 4))
    changes = sum(a != b for a, b in zip(bits, bits[1:]))
    transitions = [sum((a, b) == (x, y) for a, b in zip(bits, bits[1:]))
                   for x in (0, 1) for y in (0, 1)]
    # Integer projections at periods 2 and 4; no floating-point roundoff.
    p2 = sum(b * (-1)**i for i, b in enumerate(bits))**2
    p4 = (sum(b * (1, 0, -1, 0)[i % 4] for i, b in enumerate(bits))**2
          + sum(b * (0, 1, 0, -1)[i % 4] for i, b in enumerate(bits))**2)
    return (ones, ones*(ones-1)+(n-ones)*(n-ones-1), kasiski,
            friedman, abs(n*changes-2*ones*(n-ones)),
            sum(t*t for t in transitions), max(p2, p4)), changes


@lru_cache(maxsize=9)
def null_distribution(ones):
    samples = []
    for positions in combinations(range(8), ones):
        selected = set(positions)
        samples.append(statistics(tuple(int(i in selected) for i in range(8))))
    return tuple(samples)


@lru_cache(maxsize=256)
def diagnose(bits):
    if len(bits) != 8 or any(type(b) is not int or b not in (0, 1) for b in bits):
        raise ValueError("expected eight binary residual symbols")
    observed, changes = statistics(bits)
    null = null_distribution(sum(bits))
    counts = tuple(sum(s[i] >= observed[i] for s, _ in null)
                   for i in range(len(METRICS)))
    conditioned = [s[-1] for s, c in null if c == changes]
    conditional = (sum(s >= observed[-1] for s in conditioned), len(conditioned))
    return observed, counts, len(null), conditional


def rank_lanes(streams):
    if len(streams) != 5:
        raise ValueError("expected five lanes")
    reports = []
    for lane, stream in enumerate(streams):
        bits = tuple(int(v != 0) for v in stream)
        values, counts, size, conditioned = diagnose(bits)
        # Bonferroni is explicit; ranking is not an admission threshold.
        reports.append({"lane": lane, "symbols": list(bits),
                        "statistics": dict(zip(METRICS, values)),
                        "p_numerators": dict(zip(METRICS, counts)),
                        "p_denominator": size,
                        "spectral_transition_conditioned": list(conditioned),
                        "significant": min(counts)*35*20 <= size})
    order = sorted(range(5), key=lambda i: (
        Fraction(min(reports[i]["p_numerators"].values()),
                 reports[i]["p_denominator"]),
        -sum(reports[i]["symbols"]), i))
    return order, reports
