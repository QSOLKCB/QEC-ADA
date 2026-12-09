# SPDX-License-Identifier: MPL-2.0
"""Immutable packed observational lattices; no decoder or routing dependency."""
from dataclasses import dataclass
from hashlib import sha256
from itertools import permutations
import json

SIDES = (3, 5, 8)
ORDERS = tuple(permutations(range(3)))
U64 = (1 << 64) - 1
SCHEMA = "qada603.lattice.v1"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def dimensions(n, bits):
    require(type(n) is int and n in SIDES and type(bits) is int and bits in (2, 4),
            "invalid geometry or encoding")
    return ((n**3 * bits + 63) // 64, (n**3 + 63) // 64)


def index(n, x, y, z):
    dimensions(n, 2)
    require(all(type(v) is int and 0 <= v < n for v in (x, y, z)), "invalid coordinate")
    return (z << 6) | (y << 3) | x if n == 8 else x + n*y + n*n*z


def coordinate(n, i):
    dimensions(n, 2)
    require(type(i) is int and 0 <= i < n**3, "invalid index")
    return i % n, (i // n) % n, i // (n*n)


def word_bytes(words):
    return b"".join(w.to_bytes(8, "little") for w in words)


def canonical(record):
    return (json.dumps(record, sort_keys=True, separators=(",", ":"), allow_nan=False)
            + "\n").encode("ascii")


@dataclass(frozen=True, slots=True)
class Lattice:
    n: int
    bits: int
    payload: tuple
    mask: tuple

    def __post_init__(self):
        p, m = dimensions(self.n, self.bits)
        for words, count in ((self.payload, p), (self.mask, m)):
            require(type(words) is tuple and len(words) == count
                    and all(type(w) is int and 0 <= w <= U64 for w in words),
                    "invalid word array")
        for words, used in ((self.payload, self.n**3*self.bits), (self.mask, self.n**3)):
            if used % 64:
                require(words[-1] >> (used % 64) == 0, "nonzero padding")
        for i in range(self.n**3):
            if not self.present(i):
                require(self.raw_value(i) == 0, "nonzero absent cell")

    def present(self, i):
        coordinate(self.n, i)
        return bool((self.mask[i//64] >> (i%64)) & 1)

    def raw_value(self, i):
        coordinate(self.n, i)
        lanes = 64 // self.bits
        return (self.payload[i//lanes] >> (self.bits*(i%lanes))) & ((1 << self.bits)-1)

    def get(self, i):
        return self.raw_value(i) if self.present(i) else None

    def record(self):
        return {"schema": SCHEMA, "side": self.n, "bits": self.bits,
                "payload_hex": word_bytes(self.payload).hex(),
                "mask_hex": word_bytes(self.mask).hex()}

    def identity(self):
        return sha256(canonical(self.record())).hexdigest()


def pack(n, bits, values):
    p, m = dimensions(n, bits)
    require(type(values) in (list, tuple) and len(values) == n**3, "invalid cell array")
    payload, mask = [0]*p, [0]*m
    lanes = 64 // bits
    for i, v in enumerate(values):
        if v is None:
            continue
        require(type(v) is int and 0 <= v < 1 << bits, "invalid symbol")
        payload[i//lanes] |= v << (bits*(i%lanes))
        mask[i//64] |= 1 << (i%64)
    return Lattice(n, bits, tuple(payload), tuple(mask))


def decode(raw):
    require(type(raw) is bytes and 0 < len(raw) <= 2048, "record byte bound")
    obj = json.loads(raw.decode("ascii"))
    require(type(obj) is dict and set(obj) == {"schema", "side", "bits", "payload_hex", "mask_hex"}
            and obj["schema"] == SCHEMA, "invalid lattice schema")
    p, m = dimensions(obj["side"], obj["bits"])

    def words(key, count):
        text = obj[key]
        require(type(text) is str and len(text) == count*16
                and all(c in "0123456789abcdef" for c in text), "invalid hex encoding")
        data = bytes.fromhex(text)
        return tuple(int.from_bytes(data[i:i+8], "little") for i in range(0, len(data), 8))

    result = Lattice(obj["side"], obj["bits"], words("payload_hex", p), words("mask_hex", m))
    require(canonical(result.record()) == raw, "noncanonical record")
    return result


def transform(source, t):
    require(type(source) is Lattice and type(t) is int and 0 <= t < 48, "invalid transform")
    result = [None]*source.n**3
    for i in range(len(result)):
        c = coordinate(source.n, i)
        d = tuple(source.n-1-c[a] if (t%8) & (1 << k) else c[a]
                  for k, a in enumerate(ORDERS[t//8]))
        result[index(source.n, *d)] = source.get(i)
    return pack(source.n, source.bits, result)


def inverse(t):
    require(type(t) is int and 0 <= t < 48, "invalid transform")
    order = ORDERS[t//8]
    back = tuple(order.index(k) for k in range(3))
    flips = sum(((t%8 >> a) & 1) << k for k, a in enumerate(back))
    return 8*ORDERS.index(back) + flips


def project(source, n):
    require(type(source) is Lattice and source.n == 8
            and type(n) is int and n in (3, 5), "invalid projection")
    samples = []
    for i in range(n**3):
        x, y, z = coordinate(n, i)
        samples.append(source.get(index(8, 7*x//(n-1), 7*y//(n-1), 7*z//(n-1))))
    return pack(n, source.bits, samples)


def projection_receipt(source, n):
    target = project(source, n)
    payload = {"schema": "qada603.projection.v1", "map": "endpoint-floor.v1",
               "source_sha256": source.identity(), "target": target.record(),
               "target_sha256": target.identity(), "retained_cells": n**3,
               "discarded_cells": 512-n**3, "lossless": False,
               "scope": "observation-only", "proof": "NOT_RUN"}
    return {**payload, "receipt_sha256": sha256(canonical(payload)).hexdigest()}


def verify_projection(source, n, raw):
    require(type(raw) is bytes and len(raw) <= 4096, "receipt byte bound")
    require(raw == canonical(projection_receipt(source, n)), "projection replay mismatch")
    return True
