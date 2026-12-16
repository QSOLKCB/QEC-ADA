# SPDX-License-Identifier: MPL-2.0
"""QADA-708. Exact finite checks and causal adversarial controls."""
from collections import Counter
from hashlib import sha256
from itertools import combinations, product
from pathlib import Path
import subprocess
import tempfile

from dec import e8, gkp, harmonic, nested as n, nested_reference as ref
from dec.nested_reference import require
from scripts import qada706_lab as lab

WITNESSES = {
    "clean": "0000000000",
    "stabilizer": "0102020100",
    "logical_alias": "0101010101",
    "miscorrection": "0101000000",
    "word_a_refused": "0104000000",
    "word_b_refused": "1040000000",
    "both_refused": "1144000000",
    "split_sites": "0110000000",
}


def validate(rows, actual):
    for row, answer in zip(rows, actual, strict=True):
        require((answer.measured, answer.frame, answer.logical) == ref.outcome(row),
                "independent outer disagreement")


def bridge(native):
    rows = [bytes(i)+bytes([v])+bytes(4-i) for i in range(5) for v in range(256)]
    answers = n.simulate(rows, native)
    validate(rows, answers)
    require(all(a.frame == row and a.logical == 0 for a, row in zip(answers, rows)),
            "single-site completeness")
    pairs = [bytes(pair) for pair in product(range(256), repeat=2)]
    frames = n.recover(pairs, native)
    require(frames == list(map(ref.frame, pairs)), "joint syndrome policy")
    allowed = sum(v is not None for v in frames)
    require(allowed == 76**2, "joint domain")
    digest = sha256()
    for row, value in zip(pairs, frames):
        digest.update(row+(b"-" if value is None else b"+"+value))
    return dict(single_site=len(rows), accepted=allowed, refused=len(pairs)-allowed,
                decisions_sha256=digest.hexdigest())


def algebra():
    # Compare the GKP symplectic product with the actual packed site map.
    ops = [gkp.logical("e8", i) for i in range(256)]
    words = [n.pack(bytes([i])+bytes(4)) for i in range(256)]
    def pairing(x, y):
        return sum((((v & (w >> 5)) ^ (w & (v >> 5))) & (31 | (31 << 10))).bit_count()
                   for v, w in zip(x, y)) % 2
    for i, x in enumerate(ops):
        for j, y in enumerate(ops):
            require(gkp.omega(x, y) % (2*e8.SCALE**2) ==
                    pairing(words[i], words[j])*e8.SCALE**2, "Pauli pairing")
    for grid in ("square", "e8"):
        checks, logicals = n.generators(grid)
        vectors = checks+logicals
        pivots = {}
        for i, v in enumerate(vectors):
            packed = int.from_bytes(bytes(gkp.classify(grid, p) for p in v), "little")
            while packed and packed.bit_length() in pivots:
                packed ^= pivots[packed.bit_length()]
            require(packed, "dependent lifted operators")
            pivots[packed.bit_length()] = packed
            for j, w in enumerate(vectors):
                phase = sum(gkp.omega(a, b) for a, b in zip(v, w))
                want = i >= 16 and j == (i ^ 1)
                require(phase % (2*e8.SCALE**2) == int(want)*e8.SCALE**2,
                        "lifted commutation")
    return dict(local_pairs=65536, check_rank=16, logical_pairs=4, modes=20)


def _bits(word):
    return sum((c in "XY") << i | (c in "ZY") << (5+i) for i, c in enumerate(word))


def census(binary):
    """Reconstruct every five-byte record using the independent lane code."""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder)/"outer.bin"
        p = subprocess.run([str(Path(binary).resolve()), "census", str(path)],
                           capture_output=True, timeout=60, check=True)
        require(not p.stdout and not p.stderr and path.stat().st_size == 5*(1 << 20),
                "bad native census")
        data = path.read_bytes()
    syndromes = [0]*1024
    for digits in product(ref.SYMBOLS, repeat=5):
        syndromes[_bits(digits)] = ref.lane(digits)
    span = {_bits(word) for word, value in ref.COSETS.items() if value == 0}
    fixes = []
    for s in range(256):
        row = ref.frame(bytes([s, 0]))
        if row is None:
            fixes.append(None)
        else:
            fixes.append(sum(_bits([ref.SYMBOLS[(v >> k) & 3] for v in row]) << (5*k)
                             for k in (0, 2)))
    counts = Counter()
    for x in range(1 << 20):
        s = syndromes[x & 1023] + 16*syndromes[x >> 10]
        c = fixes[s]
        if c is None:
            code = 1
            c = 0xffffff
        else:
            residual = x ^ c
            code = 0 if (residual & 1023) in span and residual >> 10 in span else 2
        value = s + (c << 8) + (code << 32)
        require(data[5*x:5*x+5] == value.to_bytes(5, "little"), "census mismatch")
        counts[("CORRECTED", "DETECTED_UNRESOLVED", "LOGICAL_FAILURE")[code]] += 1
    return dict(patterns=sum(counts.values()), counts=dict(counts),
                sha256=sha256(data).hexdigest())


def bursts(native):
    values = [bytes.fromhex(v) for v in WITNESSES.values()]
    answers = n.simulate(values, native)
    validate(values, answers)
    named = {key: dict(input=row.hex(), syndrome=a.measured.hex(),
                       correction=None if a.frame is None else a.frame.hex(),
                       logical=a.logical, outcome=a.status)
             for key, row, a in zip(WITNESSES, values, answers, strict=True)}
    require([a.logical for a in answers] == [0, 0, 1, 2, None, None, None, 0], "alias")
    # Every pair of distinct sites and all nonidentity Paulis of one word.
    rows = []
    for i, j in combinations(range(5), 2):
        for a, b in product(range(1, 16), repeat=2):
            row = bytearray(5)
            row[i], row[j] = a, b
            rows.append(bytes(row))
    out = n.simulate(rows, native)
    validate(rows, out)
    require(all(a.logical != 0 for a in out), "two-site error silently corrected")
    return dict(witnesses=named, two_sites=dict(Counter(a.status for a in out)))


def guardrails(controller, decoder):
    tapes, sensors = lab.sources(708, 160)
    axis = sensors["periodic_axis"]
    altered = axis[:80]+[None]+[tuple(-v for v in row) for row in axis[81:]]
    orig = harmonic.decisions(axis, 2, 1100, controller)
    changed = harmonic.decisions(altered, 2, 1100, controller)
    require(orig[:80] == changed[:80] and changed[80].status == "GAP" and
            all(c.status == "WARM" for c in changed[81:112]), "causality/reset")
    scores = {}
    for name, family, polarity in (("matched", "periodic_axis", 1),
                                    ("reversed", "periodic_axis", -1),
                                    ("false", "false_tone", 1), ("lag", "late90", 1)):
        cmds = harmonic.decisions(sensors[family], 2, 1100, controller)
        scores[name] = {}
        for arm in lab.ARMS:
            drive = lab.applied(cmds, 2, arm)
            shifted = [gkp.add(x, gkp.times(polarity, u))
                       for x, u in zip(tapes[family], drive, strict=True)]
            scores[name][arm] = lab.base.evaluate("e8", shifted, decoder)["failures"]
    require(scores["matched"]["counter"] < scores["matched"]["off"] <
            scores["reversed"]["counter"], "polarity control")
    return dict(prefix=80, reset=31, frames=160, failures=scores)


def qualify(bins):
    return dict(schema="qada708.v1", algebra=algebra(), bridge=bridge(bins["nested"]),
                census=census(bins["outer"]), bursts=bursts(bins["nested"]),
                controls=guardrails(bins["controller"], bins["e8"]))
