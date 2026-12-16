# SPDX-License-Identifier: MPL-2.0
"""QADA-702. Ideal four-mode displacement tableaux and syndrome-only recovery.

Work in y = sqrt(2) x, where x is phase space in sqrt(2*pi) units.
In y units the dual is L and the stabilizer is 2L. All vectors use ticks.
"""
from . import e8

S = e8.SCALE
SQUARE = tuple(tuple(S * (i == j) for i in range(8)) for j in range(8))


def omega(a, b):
    return sum(a[i]*b[i+1] - a[i+1]*b[i] for i in range(0, 8, 2))


def exact(n, d):
    q, r = divmod(n, d)
    if r:
        raise ValueError("off tick grid or outside lattice")
    return q


def add(a, b):
    return tuple(x+y for x, y in zip(a, b, strict=True))


def times(c, a):
    return tuple(c*k for k in a)


def _darboux():
    # Integral symplectic Gram-Schmidt for this specific basis. Each
    # pivot is a unit pair, so projection preserves the integer span.
    rows = list(e8.BASIS)
    while rows:
        x, z = next((a, b) for a in rows for b in rows if omega(a, b) == S*S)
        yield x
        yield z
        rows.remove(x)
        rows.remove(z)
        rows = [add(add(v, times(exact(omega(z, v), S*S), x)),
                    times(exact(omega(v, x), S*S), z)) for v in rows]


E8 = tuple(_darboux())


def basis(code):
    if code == "e8":
        return E8
    if code == "square":
        return SQUARE
    raise ValueError("unknown grid")


def encode(code, coordinates):
    """Apply the symplectic encoder to a square-grid displacement in ticks."""
    rows = basis(code)
    vector = e8.vector(coordinates)
    return tuple(exact(e8.dot(vector, col), S) for col in zip(*rows))


def coordinates_of(code, point):
    """Inverse transform in half ticks, including off-lattice displacements."""
    rows = basis(code)
    e8.vector(point)
    return tuple(exact(omega(point, rows[i+1]) if i % 2 == 0 else
                       omega(rows[i-1], point), S//2) for i in range(8))


def logical(code, label):
    """Phase-free Pauli. Bits 0..7 are X0,Z0,...,X3,Z3."""
    if type(label) is not int or not 0 <= label < 256:
        raise ValueError("expected eight Pauli bits")
    return encode(code, tuple(S*((label >> i) & 1) for i in range(8)))


def ket(code, value):
    """Signed commuting displacement generators fixing ideal |value>."""
    if type(value) is not int or not 0 <= value < 16:
        raise ValueError("expected four computational bits")
    return tuple((times(2, row), 1) if i % 2 == 0 else
                 (row, (-1)**((value >> (i//2)) & 1))
                 for i, row in enumerate(basis(code)))


def syndrome(code, point):
    # Modular coordinates in the Darboux frame, equivalent by permutation
    # and sign to stabilizer phases in units of 1/(2*S) turns.
    return tuple(v % (2*S) for v in coordinates_of(code, point))


def lift(code, measured):
    """Choose a canonical representative using only measured residues."""
    if any(not 0 <= k < 2*S for k in e8.vector(measured)):
        raise ValueError("noncanonical syndrome")
    return tuple(exact(e8.dot(measured, col), 2*S) for col in zip(*basis(code)))


def recover(code, measurements, native=None):
    """Return additive corrections. Native E8 must match the reference."""
    basis(code)
    reps = [lift(code, m) for m in measurements]
    if code == "e8":
        reference = [e8.nearest(p) for p in reps]
        results = reference if native is None else e8.native_batch(native, reps)
        if results != reference:
            raise ArithmeticError("native E8 differential failed")
        points = [p for _, p in results]
    else:
        if native is not None:
            raise ValueError("native path is E8 only")
        points = [tuple(((v + S//2 - 1)//S)*S for v in p) for p in reps]
    return [add(p, times(-1, r)) for p, r in zip(points, reps, strict=True)]


def classify(code, residual):
    """Evaluator only. Nonzero syndrome is unresolved, never identity."""
    c = coordinates_of(code, residual)
    if any(k % (2*S) for k in c):
        return None
    return sum(((k // (2*S)) % 2) << i for i, k in enumerate(c))
