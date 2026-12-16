# SPDX-License-Identifier: MPL-2.0
"""Independent evaluator for QADA-708/709. No decoder or controller imports."""
from functools import lru_cache
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

CHECKS = ("XZZXI", "IXZZX", "XIXZZ", "ZXIXZ")
SYMBOLS = "IXZY"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def lane(word):
    """Five low-first Pauli digits to syndrome. No packed bit masks."""
    return sum((sum(a != b and a != "I" and b != "I" for a, b in zip(word, check)) % 2)
               << k for k, check in enumerate(CHECKS))


def plus(a, b):
    return "".join(SYMBOLS[SYMBOLS.index(x) ^ SYMBOLS.index(y)]
                   for x, y in zip(a, b, strict=True))


def _tables():
    cosets = {}
    reps = {}
    for bits in product((0, 1), repeat=4):
        v = "IIIII"
        for use, g in zip(bits, CHECKS):
            if use:
                v = plus(v, g)
        for j, symbol in enumerate(SYMBOLS):
            p = plus(v, symbol*5)
            require(lane(p) == 0 and p not in cosets, "dependent checks or logicals")
            cosets[p] = j
    for i in range(5):
        for j in range(1, 4):
            p = "I"*i+SYMBOLS[j]+"I"*(4-i)
            reps[lane(p)] = (i, j)
    require(len(reps) == 15 and 0 not in reps, "invalid perfect lane table")
    return cosets, reps


COSETS, REPS = _tables()


def frame(measured):
    """Each nonzero lane names a site. Both lanes of a word must agree."""
    out = bytearray(5)
    for w, v in enumerate(measured):
        used = set()
        for i, s in enumerate((v % 16, v//16)):
            if s:
                site, pauli = REPS[s]
                used.add(site)
                out[site] |= pauli << (4*w+2*i)
        if len(used) > 1:
            return None
    return bytes(out)


@lru_cache(maxsize=8192)
def outcome(labels):
    lanes = ["".join(SYMBOLS[(v >> k) & 3] for v in labels) for k in (0, 2, 4, 6)]
    a, b, c, d = map(lane, lanes)
    measured = bytes((a + 16*b, c + 16*d))
    correction = frame(measured)
    if correction is None:
        return measured, None, None
    result = 0
    for k, p in enumerate(lanes):
        fix = "".join(SYMBOLS[(v >> (2*k)) & 3] for v in correction)
        result += COSETS[plus(p, fix)] << (2*k)
    return measured, correction, result


def _load():
    raw = (Path(__file__).resolve().parents[1]/"fixtures/qada700-703.json").read_bytes()
    require(sha256(raw).hexdigest() ==
            "0a87ad429538b3562c5be5100ee2ee5a56f751acd6875099a4f89f033091a83a", "basis pin")
    return json.loads(raw)["darboux"]


BASIS = _load()


def direct(x):
    """Nearest E8 point from raw ticks by independent two-coset rounding."""
    options = []
    for offset in (0, 2048):
        p = [offset+4096*((v-offset+2047)//4096) for v in x]
        if sum(p) % 8192:
            # Try each signed parity repair. Order by added cost, then point.
            def choices():
                for i, d in enumerate(p):
                    for step in (-4096, 4096):
                        candidate = p.copy()
                        candidate[i] += step
                        yield (2*step*(d-x[i]), candidate)
            p = min(choices())[1]
        options.append((sum((u-v)**2 for u, v in zip(p, x)), tuple(p)))
    return min(options)[1]


def check_inner(code, raw, label):
    """Test direct raw-space answer minus pinned Pauli in 2L."""
    require(type(label) is int and 0 <= label < 256, "invalid inner label")
    if code == "square":
        want = sum((((k+2047)//4096) % 2) << i for i, k in enumerate(raw))
        require(label == want, "square coset disagreement")
        return
    require(code == "e8", "grid")
    y = direct(raw)
    diff = [k-sum(BASIS[j][i] for j in range(8) if label & (1 << j))
            for i, k in enumerate(y)]
    require(sum(diff) % 16384 == 0 and
            (all(k % 8192 == 0 for k in diff) or all(k % 8192 == 4096 for k in diff)),
            "E8 coset disagreement")
