# SPDX-License-Identifier: MPL-2.0
"""QADA-707. Two packed outer words striped across five GKP blocks."""
from dataclasses import dataclass
from pathlib import Path
import subprocess

from . import gkp, glass_reference as ref

SITES = 5
TABLE = ref.representatives()
SPAN = ref.stabilizers()
OUTCOMES = ("CORRECTED", "LOGICAL_FAILURE", "DETECTED_UNRESOLVED")


def packet(value, size):
    if type(value) is not bytes or len(value) != size:
        raise ValueError(f"expected {size} bytes")
    return value


def pack(labels):
    """Bytes are in site order. Within a byte, X0,Z0,...,X3,Z3."""
    packet(labels, SITES)
    return tuple(sum(((v >> (4*w+k)) & 1) << (5*k+i)
                     for i, v in enumerate(labels) for k in range(4))
                 for w in range(2))


def unpack(words):
    if type(words) is not tuple or len(words) != 2:
        raise ValueError("expected two packed words")
    for word in words:
        ref.bounded(word, 1 << 20)
    return bytes(sum(((word >> (5*k+i)) & 1) << (4*w+k)
                     for w, word in enumerate(words) for k in range(4))
                 for i in range(SITES))


def lift(code, frame):
    """Return five Pauli frame displacements in y ticks, modulo stabilizers."""
    return tuple(gkp.logical(code, v) for v in packet(frame, SITES))


def generators(code):
    """Sixteen lifted outer stabilizers and eight transversal logicals."""
    def operators(words):
        return tuple(lift(code, unpack((g << shift, 0) if w == 0 else (0, g << shift)))
                     for w in range(2) for shift in (0, 10) for g in words)
    return operators(tuple(map(ref.encode, ref.GENERATORS))), operators((31, 992))


def _native(binary, mode, rows, expected):
    wire = b"".join(v.hex().encode()+b"\n" for v in rows)
    p = subprocess.run([str(Path(binary).resolve()), mode], input=wire, check=True,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
    target = b"".join((b"-" if v is None else v.hex().encode())+b"\n" for v in expected)
    if p.stderr or p.stdout != target:
        raise ValueError(f"native {mode} disagreed with complete ordered reference")
    return [None if v == b"-" else bytes.fromhex(v.decode()) for v in p.stdout.splitlines()]


def measure(labels, native=None):
    """Simulation boundary. Compute ideal outer syndromes from inner residuals."""
    rows = list(labels)
    expected = [bytes(map(ref.measure, pack(row))) for row in rows]
    return expected if native is None else _native(native, "measure", rows, expected)


def recover(measurements, native=None):
    """Only measured pairs enter this API. No partial frames on refusal."""
    rows = list(measurements)
    frames = []
    for entry in rows:
        a, b = packet(entry, 2)
        frames.append(unpack((TABLE[a], TABLE[b])) if a in TABLE and b in TABLE else None)
    return frames if native is None else _native(native, "decode", rows, frames)


@dataclass(frozen=True)
class Outcome:
    measured: bytes
    frame: bytes | None
    logical: int | None

    @property
    def status(self):
        return OUTCOMES[2 if self.logical is None else int(self.logical != 0)]


def evaluate(labels, measured, frame):
    """Offline truth only. Classify by stabilizer membership and logical parity."""
    words = pack(labels)
    if packet(measured, 2) != bytes(map(ref.measure, words)):
        raise ValueError("truth and measurement mismatch")
    if frame is None:
        if all(s in TABLE for s in measured):
            raise ValueError("spurious refusal")
        return Outcome(measured, None, None)
    corrections = pack(frame)
    label = 0
    for w, (x, c, s) in enumerate(zip(words, corrections, measured, strict=True)):
        if TABLE.get(s) != c or ref.measure(x ^ c):
            raise ValueError("incorrect or unavailable representative")
        for lane in range(2):
            v = ((x ^ c) >> (10*lane)) & 1023
            bits = ((v & 31).bit_count() % 2) + 2*((v >> 5).bit_count() % 2)
            if (v in SPAN) != (bits == 0):
                raise ArithmeticError("logical parity disagrees with stabilizer span")
            label |= bits << (4*w+2*lane)
    return Outcome(measured, frame, label)


def simulate(rows, native=None):
    """Truth crosses into measurement and evaluation, never recovery."""
    rows = list(rows)
    measured = measure(rows, native)
    frames = recover(measured, native)
    return [evaluate(*row) for row in zip(rows, measured, frames, strict=True)]
