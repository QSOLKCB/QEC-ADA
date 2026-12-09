# SPDX-License-Identifier: MPL-2.0
"""Shared exact lag representation; no decoder or statistical authority."""
from collections import defaultdict
from fractions import Fraction
import math

from dec import coincidence as c

SCHEMA = "qada606.invariant.v1"
LIMIT = 131072


def groups(values):
    """Bit positions, not compacted symbols; zero is a valid category."""
    masks = defaultdict(int)
    observed = 0
    for i, v in enumerate(values):
        if v is not None:
            bit = 1 << i
            observed |= bit
            masks[v] |= bit
    trigrams = defaultdict(int)
    for i in range(len(values)-2):
        word = values[i:i+3]
        if None not in word:
            trigrams[word] |= 1 << i
    return observed, tuple(masks.values()), tuple(trigrams.values())


def linear(masks, n):
    """Nonnegative nonwrapping lag counts, including self at lag zero."""
    return [sum((m & (m >> d)).bit_count() for m in masks) for d in range(n)]


def fold(lags):
    """Circular coefficient vector, no duplicate self pairs at zero."""
    n = len(lags)
    return [lags[0]] + [lags[d] + lags[n-d] for d in range(1, n)] if n else []


def ratios(equal, support):
    return [c.fmt(Fraction(a, b)) if b else None for a, b in zip(equal, support)]


def reconstruct(values, q):
    """Exact sufficient representation for declared pooled statistics and power."""
    c.checked(values, q)
    n = len(values)
    observed, symbol_masks, trigram_masks = groups(values)
    support = linear((observed,), n)
    equal = linear(symbol_masks, n)
    repeated = linear(trigram_masks, n)
    circle = fold(equal)
    mask_circle = fold(support)
    # Linear pairs have positive lag exactly once; circular fold counts both.
    global_pairs = sum(support[1:])
    global_equal = sum(equal[1:])
    repeat_pairs = sum(repeated[1:])
    global_ic = c.ratio(global_equal, global_pairs)
    periods = []
    for p in c.PERIODS:
        comparable = sum(support[p::p])
        matches = sum(equal[p::p])
        divisible = sum(repeated[p::p])
        pooled = c.ratio(matches, comparable)
        periods.append({"period": p, "column_pairs": comparable, "column_equal": matches,
                        "pooled_ic": c.fmt(pooled),
                        "friedman": c.fmt(pooled - global_ic) if comparable >= 8 else None,
                        "repeat_divisible": divisible,
                        "kasiski": c.fmt(Fraction(p*divisible, repeat_pairs)-1)
                        if repeat_pairs >= 3 else None})
    return {"length": n, "observed": observed.bit_count(), "linear_equal": equal,
            "linear_support": support, "linear_trigram_equal": repeated,
            "cyclic_equal": circle, "cyclic_support": mask_circle,
            "linear_coincidence": ratios(equal, support),
            "cyclic_coincidence": ratios(circle, mask_circle),
            "global_pairs": global_pairs, "global_equal": global_equal,
            "global_ic": c.fmt(global_ic), "repeat_pairs": repeat_pairs, "periods": periods,
            "work": {"lag_mask_popcounts": n, "lag_symbol_popcounts": n*len(symbol_masks),
                     "lag_trigram_popcounts": n*len(trigram_masks),
                     "distinct_symbols": len(symbol_masks), "distinct_trigrams": len(trigram_masks),
                     "period_lag_terms": sum((n-1)//p for p in c.PERIODS) if n else 0}}


def power(coefficients):
    """Numerical evaluation of exact cyclic polynomial at roots of unity.
    Unnormalized DFT power. No rounding or clipping of negative roundoff.
    """
    n = len(coefficients)
    return tuple(math.fsum(v * math.cos(math.tau*((k*d) % n)/n)
                           for d, v in enumerate(coefficients)) for k in range(n))


def powers(values, q):
    """Evaluate both the categorical indicator and observation-mask spectra."""
    state = reconstruct(values, q)
    return power(state["cyclic_equal"]), power(state["cyclic_support"])


def diagnose(values, q):
    state = reconstruct(values, q)
    record = {"alphabet": q, "slots": list(values)}
    payload = {"schema": SCHEMA, "input": record, "input_sha256": c.digest(c.canonical(record)),
               "representation": state,
               "spectral": {"basis": "unnormalized-cyclic-root-polynomial.v1",
                            "categorical_coefficients": state["cyclic_equal"],
                            "mask_coefficients": state["cyclic_support"],
                            "numeric_power_in_identity": False,
                            "shared_evidence": True,
                            "independent_significance": False},
               "scope": "ordinal-categorical-observation",
               "correction_authority": False, "proof": "NOT_RUN"}
    return {**payload, "receipt_sha256": c.digest(c.canonical(payload))}


def verify(values, q, raw):
    c.require(type(raw) is bytes and 0 < len(raw) <= LIMIT, "spectral receipt bound")
    c.require(raw == c.canonical(diagnose(values, q)), "spectral replay mismatch")
    return True


def observe(sources, native, lane=None):
    # Reuse the exact QADA-605 admitted stream, not a lossy lattice or a caller summary.
    observed = c.observe(sources, native, lane)
    inp = observed["diagnostic"]["input"]
    spectral = diagnose(tuple(inp["slots"]), inp["alphabet"])
    payload = {"schema": "qada606.observed.v1", "coincidence": observed,
               "spectral": spectral, "axis": observed["axis"],
               "evidence_family": "same-categorical-slot-stream",
               "correction_authority": False}
    return {**payload, "receipt_sha256": c.digest(c.canonical(payload))}


def verify_observed(sources, native, lane, raw):
    c.require(type(raw) is bytes and 0 < len(raw) <= 262144, "observed receipt bound")
    c.require(raw == c.canonical(observe(sources, native, lane)), "observed spectral replay mismatch")
    return True
