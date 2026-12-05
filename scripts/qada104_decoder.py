# SPDX-License-Identifier: MPL-2.0
"""Bounded joint-support candidate search; no planted error or logical label input."""
from __future__ import annotations

import itertools
import phase1i_css_pauli as css

SWEEPS = 4
EXACT_LIMIT = 6


def solve(rows, target, n):
    """Deterministic GF(2) affine solution with free variables zero; None if inconsistent."""
    a = [[row, bit] for row, bit in zip(rows, target)]
    pivots = []
    r = 0
    for j in range(n):
        p = next((i for i in range(r, len(a)) if a[i][0] & (1 << j)), None)
        if p is None:
            continue
        a[r], a[p] = a[p], a[r]
        for i in range(len(a)):
            if i != r and a[i][0] & (1 << j):
                a[i][0] ^= a[r][0]
                a[i][1] ^= a[r][1]
        pivots.append(j)
        r += 1
    if any(not row and bit for row, bit in a):
        return None
    return sum(a[i][1] << j for i, j in enumerate(pivots))


def key(pair):
    x, z = pair
    return ((x | z).bit_count(), x, z)


def feasible(model, sz, sx, pair):
    x, z = pair
    return css.syndrome(model.zrows, x) == sz and css.syndrome(model.xrows, z) == sx


def component(model, rows, edges, target):
    d = css.decode_syndrome(model.n, rows, edges, target)
    return sum(1 << (v-1) for v in d["correction_sites"])


def descend(model, pair):
    # Adding stabilizers preserves both syndrome constraints and logical class.
    x, z = pair
    for _ in range(SWEEPS):
        before = key((x, z))
        for row in model.xrows:
            if key((x ^ row, z)) < key((x, z)):
                x ^= row
        for row in model.zrows:
            if key((x, z ^ row)) < key((x, z)):
                z ^= row
        if key((x, z)) == before:
            break
    return x, z


def decode(model, sz, sx):
    sz, sx = tuple(sz), tuple(sx)
    if (len(sz) != len(model.zrows) or len(sx) != len(model.xrows)
            or any(type(b) is not int or b not in (0, 1) for b in sz+sx)):
        raise ValueError("invalid joint syndrome")
    ax, az = solve(model.zrows, sz, model.n), solve(model.xrows, sx, model.n)
    bx = component(model, model.zrows, model.hz, sz)
    bz = component(model, model.xrows, model.hx, sx)
    if ax is None or az is None:
        return {"method": "INCONSISTENT", "x": 0, "z": 0, "solved": False}
    if model.n <= EXACT_LIMIT:
        # Exact minimum joint support on the bounded tiny-code domain.
        best = min(((x, z) for x, z in itertools.product(range(1 << model.n), repeat=2)
                    if feasible(model, sz, sx, (x, z))), key=key)
        method = "EXACT_SMALL"
    else:
        # Repair the BP candidate's mismatches by an affine solution;
        # cross both repaired and canonical components, then jointly score.
        rx = solve(model.zrows, tuple(a^b for a,b in zip(sz, css.syndrome(model.zrows, bx))), model.n)
        rz = solve(model.xrows, tuple(a^b for a,b in zip(sx, css.syndrome(model.xrows, bz))), model.n)
        if rx is None or rz is None:
            raise ArithmeticError("consistent syndrome repair unexpectedly failed")
        seeds = tuple(itertools.product((ax, bx ^ rx), (az, bz ^ rz)))
        if not all(feasible(model, sz, sx, p) for p in seeds):
            raise ArithmeticError("infeasible seed")
        best = min((descend(model, p) for p in seeds), key=key)
        method = "PAIRED_AFFINE_STABILIZER"
    if not feasible(model, sz, sx, best):
        raise ArithmeticError("infeasible joint correction")
    return {"method": method, "x": best[0], "z": best[1], "solved": True}
