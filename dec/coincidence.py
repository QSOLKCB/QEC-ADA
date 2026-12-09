# SPDX-License-Identifier: MPL-2.0
"""Exact categorical recurrence diagnostics; never a correction policy."""
from collections import Counter, defaultdict
from fractions import Fraction
from hashlib import sha256
import json
import random

MAX_SLOTS = 512
PERIODS = tuple(range(2, 25))
DRAWS = 19
ALPHA = Fraction(1, 20)
METHODS = ("friedman", "kasiski")
SCHEMA = "qada605.diagnostic.v1"


def canonical(obj):
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                       allow_nan=False) + "\n").encode("ascii")


def digest(raw):
    return sha256(raw).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def checked(values, q):
    require(type(q) is int and q in (4, 16, 256), "unsupported alphabet")
    require(type(values) is tuple and len(values) <= MAX_SLOTS, "immutable bounded slots required")
    require(all(v is None or (type(v) is int and 0 <= v < q) for v in values), "invalid symbol")
    return values


def pairs(n):
    return n * (n - 1) // 2


def ratio(a, b):
    return Fraction(a, b) if b else None


def fmt(value):
    return str(value) if value is not None else None


def scan(values, q):
    """Counts use original slot indices. Missing is never a symbol."""
    checked(values, q)
    present = [(i, v) for i, v in enumerate(values) if v is not None]
    global_pairs = pairs(len(present))
    global_equal = sum(pairs(c) for c in Counter(v for _, v in present).values())
    global_ic = ratio(global_equal, global_pairs)
    # Overlapping complete trigrams, all unordered pairs of matching starts.
    groups = defaultdict(list)
    for i in range(len(values) - 2):
        word = values[i:i+3]
        if None not in word:
            groups[word].append(i)
    groups = [g for g in groups.values() if len(g) >= 2]
    repeats = sum(pairs(len(g)) for g in groups)
    rows = []
    for p in PERIODS:
        columns = [Counter() for _ in range(p)]
        for i, v in present:
            columns[i % p][v] += 1
        supports = [pairs(sum(c.values())) for c in columns]
        equals = [sum(pairs(n) for n in c.values()) for c in columns]
        comparable, equal = sum(supports), sum(equals)
        ic = ratio(equal, comparable)
        means = [Fraction(e, d) for e, d in zip(equals, supports) if d]
        mean = sum(means, Fraction()) / len(means) if means else None
        fscore = ic - global_ic if comparable >= 8 and global_ic is not None else None
        divisible = sum(sum(pairs(n) for n in Counter(i % p for i in g).values()) for g in groups)
        kscore = Fraction(p * divisible, repeats) - 1 if repeats >= 3 else None
        rows.append({"period": p, "column_pairs": comparable, "column_equal": equal,
                     "eligible_columns": len(means), "pooled_ic": fmt(ic), "mean_column_ic": fmt(mean),
                     "friedman": fmt(fscore), "repeat_divisible": divisible, "kasiski": fmt(kscore)})
    return {"slots": len(values), "observed": len(present), "global_pairs": global_pairs,
            "global_equal": global_equal, "global_ic": fmt(global_ic),
            "repeat_pairs": repeats, "rows": rows}


def peak(result, method):
    candidates = [(Fraction(row[method]), row["period"]) for row in result["rows"]
                  if row[method] is not None]
    return max((score for score, _ in candidates), default=None)


def permutation(values, rng):
    observed = [v for v in values if v is not None]
    rng.shuffle(observed)
    stream = iter(observed)
    return tuple(None if v is None else next(stream) for v in values)


def markov_fit(values):
    marginal = tuple(v for v in values if v is not None)
    transitions = defaultdict(list)
    for a, b in zip(values, values[1:]):
        if a is not None and b is not None:
            transitions[a].append(b)
    return marginal, {a: tuple(bs) for a, bs in transitions.items()}


def markov_sample(values, fit, rng):
    marginal, transitions = fit
    result = []
    previous = None
    for v in values:
        if v is None:
            result.append(None)
            previous = None
        else:
            # Restart independently at each observed run; no invented transitions across gaps.
            pool = transitions.get(previous, marginal)
            previous = pool[rng.randrange(len(pool))]
            result.append(previous)
    return tuple(result)


def decide(result, method, nulls):
    top = peak(result, method)
    pvalues = {}
    for name, maxima in nulls.items():
        pvalues[name] = (None if top is None else
                         Fraction(1 + sum(v is not None and v >= top for v in maxima), len(maxima)+1))
    near = [] if top is None or top <= 0 else [
        row["period"] for row in result["rows"] if row[method] is not None
        and Fraction(row[method]) >= top * Fraction(9, 10)]
    harmonic = bool(near) and all(p % near[0] == 0 for p in near)
    detected = top is not None and top > 0 and all(
        v is not None and v <= ALPHA for v in pvalues.values())
    return {"peak": fmt(top), "near_peak_periods": near, "harmonic_family": harmonic,
            "permutation_p": fmt(pvalues["permutation"]), "markov_p": fmt(pvalues["markov"]),
            "status": ("INSUFFICIENT" if top is None else "NO_DETECTION" if not detected else
                       "HARMONIC_CANDIDATE" if harmonic else "AMBIGUOUS"),
            "candidate": near[0] if detected and harmonic else None}


def diagnose(values, q):
    checked(values, q)
    observed = scan(values, q)
    # Seed solely from the admitted observation and frozen method identifier.
    input_record = {"alphabet": q, "slots": list(values)}
    seed = int(digest(canonical({"domain": "qada605.null.v1", **input_record})), 16)
    fit = markov_fit(values)
    nulls = {m: {"permutation": [], "markov": []} for m in METHODS}
    for kind, rng in (("permutation", random.Random(seed)), ("markov", random.Random(seed ^ 605))):
        for _ in range(DRAWS):
            sample = permutation(values, rng) if kind == "permutation" else markov_sample(values, fit, rng)
            result = scan(sample, q)
            for method in METHODS:
                nulls[method][kind].append(peak(result, method))
    decisions = {m: decide(observed, m, nulls[m]) for m in METHODS}
    payload = {"schema": SCHEMA, "input": input_record, "input_sha256": digest(canonical(input_record)),
               "scan": observed, "null_draws": DRAWS, "alpha": fmt(ALPHA),
               "null_maxima": {m: {k: [fmt(v) for v in vals] for k, vals in n.items()}
                               for m, n in nulls.items()},
               "decisions": decisions, "scope": "categorical-slot-recurrence",
               "correction_authority": False, "proof": "NOT_RUN"}
    return {**payload, "receipt_sha256": digest(canonical(payload))}


def verify(values, q, raw):
    require(type(raw) is bytes and 0 < len(raw) <= 65536, "diagnostic receipt bound")
    require(raw == canonical(diagnose(values, q)), "diagnostic replay mismatch")
    return True


def observe(sources, native, lane=None):
    """Replay-admit QADA-604 source history; analyze delivered planned-slot order only."""
    from dec import observatory
    require(lane is None or (type(lane) is int and 0 <= lane < 4), "invalid digit lane")
    history = observatory.observe(sources, native, ())
    slots = []
    boundaries = []
    for step in history["steps"]:
        state = step["observation"]
        boundaries.append({"epoch": state["epoch"], "start": len(slots), "count": len(state["rows"])})
        for row in state["rows"]:
            s = row["measured_syndrome"]
            slots.append(s if lane is None or s is None else (s >> (2*lane)) & 3)
    diagnostic = diagnose(tuple(slots), 256 if lane is None else 4)
    payload = {"schema": "qada605.observed.v1", "history_sha256": history["receipt_sha256"],
               "axis": "concatenated-planned-slot-ordinal", "digit_lane": lane,
               "boundaries": boundaries, "diagnostic": diagnostic, "correction_authority": False}
    return {**payload, "receipt_sha256": digest(canonical(payload))}


def verify_observed(sources, native, lane, raw):
    require(type(raw) is bytes and 0 < len(raw) <= 131072, "observed receipt bound")
    require(raw == canonical(observe(sources, native, lane)), "observed replay mismatch")
    return True
