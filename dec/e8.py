# SPDX-License-Identifier: MPL-2.0
"""QADA-700/701. Integer coordinates, SCALE ticks per lattice unit."""
from itertools import combinations, product
from pathlib import Path
import subprocess

SCALE = 4096
HALF = SCALE // 2
LIMIT = 1_000_000_000
ZERO = (0,) * 8
BASIS = ((HALF,) * 8,) + tuple(
    tuple(SCALE * ((i == j) - (i == j + 1)) for i in range(8))
    for j in range(1, 7)
) + ((0,) * 6 + (SCALE, SCALE),)


def vector(x):
    if type(x) is not tuple or len(x) != 8 or any(type(k) is not int for k in x):
        raise ValueError("expected eight integer ticks")
    return x


def bounded(x):
    if max(map(abs, vector(x))) > LIMIT:
        raise ValueError("coordinate out of range")
    return x


def member(x):
    offset = vector(x)[0] % SCALE
    return (offset in (0, HALF) and all(k % SCALE == offset for k in x)
            and sum(x) % (2 * SCALE) == 0)


def dot(x, y):
    return sum(a*b for a, b in zip(x, y, strict=True))


def roots():
    for i, j in combinations(range(8), 2):
        for a, b in product((-SCALE, SCALE), repeat=2):
            v = list(ZERO)
            v[i], v[j] = a, b
            yield tuple(v)
    for v in product((-HALF, HALF), repeat=8):
        if sum(v) % (2 * SCALE) == 0:
            yield v


def determinant(rows):
    """Fraction-free elimination with row pivoting."""
    a = [list(row) for row in rows]
    previous = sign = 1
    for i in range(len(a)-1):
        j = next((j for j in range(i, len(a)) if a[j][i]), None)
        if j is None:
            return 0
        if i != j:
            a[i], a[j] = a[j], a[i]
            sign *= -1
        for row in a[i+1:]:
            for k in range(i+1, len(a)):
                row[k] = (row[k]*a[i][i] - row[i]*a[i][k]) // previous
        previous = a[i][i]
    return sign*a[-1][-1]


def verify():
    shell = set(roots())
    if (abs(determinant(BASIS)) != SCALE**8 or not all(map(member, BASIS))
            or any(dot(a, b) % SCALE**2 for a in BASIS for b in BASIS)
            or any(dot(a, a) % (2*SCALE**2) for a in BASIS)
            or len(shell) != 240
            or any(not member(r) or dot(r, r) != 2*SCALE**2 for r in shell)):
        raise ArithmeticError("invalid E8 basis or shell")
    return {"roots": len(shell), "minimum_squared": 2, "covolume": 1}


def nearest(x):
    """Independent oracle. Minimise (cost, point) by prefix parity."""
    bounded(x)
    candidates = []
    for offset in (0, HALF):
        states = {0: (0, ())}
        for value in x:
            nxt = {}
            for parity in (0, 1):
                # Nearest coordinate of this parity, lower on equality.
                r = (value - offset - parity*SCALE) % (2*SCALE)
                k = value - r + (2*SCALE if r > SCALE else 0)
                for old, (cost, prefix) in states.items():
                    key = old ^ parity
                    candidate = (cost + (value-k)**2, prefix+(k,))
                    if key not in nxt or candidate < nxt[key]:
                        nxt[key] = candidate
            states = nxt
        candidates.append(states[0])
    return min(candidates)


def native_batch(binary, points):
    """Require a complete ordered batch, including exact squared distances."""
    lines = [" ".join(map(str, bounded(p))) + "\n" for p in points]
    result = subprocess.run([str(Path(binary).resolve())], input="".join(lines),
                            text=True, capture_output=True, check=True, timeout=60)
    rows = result.stdout.splitlines()
    if len(rows) != len(lines) or result.stderr:
        raise ValueError("incomplete or noisy native batch")
    answers = []
    for row in rows:
        cost, *coords = map(int, row.split())
        answers.append((cost, vector(tuple(coords))))
    return answers
