# SPDX-License-Identifier: MPL-2.0
import hashlib
import itertools
import json
import os
from pathlib import Path
import random
import subprocess
import unittest

from dec import triple_lattice as lat


def coords(n):
    # Explicit enumeration independent of candidate address arithmetic.
    return [(x, y, z) for z in range(n) for y in range(n) for x in range(n)]


def oracle_transform(n, values, t):
    cs = coords(n)
    by_coord = dict(zip(cs, values))
    order = list(itertools.permutations((0, 1, 2)))[t // 8]
    # Gather output via inverse coordinate relation, not candidate scatter.
    result = []
    for destination in cs:
        src = [0, 0, 0]
        for axis, old in enumerate(order):
            src[old] = n-1-destination[axis] if (t & (1 << axis)) else destination[axis]
        result.append(by_coord[tuple(src)])
    return result


def oracle_projection(n, values):
    by_coord = dict(zip(coords(8), values))
    anchors = {3: (0, 3, 7), 5: (0, 1, 3, 5, 7)}[n]
    return [by_coord[anchors[x], anchors[y], anchors[z]] for x, y, z in coords(n)]


def oracle_bytes(bits, values):
    # Serial bits, independent of word/lane implementation.
    payload = "".join(format(v or 0, f"0{bits}b")[::-1] for v in values)
    mask = "".join("1" if v is not None else "0" for v in values)
    def padded(s):
        s += "0" * (-len(s) % 64)
        return bytes(int(s[i:i+8][::-1], 2) for i in range(0, len(s), 8)).hex()
    return padded(payload), padded(mask)


def raw_pair(grid):
    r = grid.record()
    return r["payload_hex"], r["mask_hex"]


def cells(grid):
    return [grid.get(i) for i in range(grid.n**3)]


def patterns(n, bits):
    # Unique coordinate labels distributed across enough radix digits.
    # All cells present, including zeros; separate sparse occupancy controls.
    for shift in range(0, (n**3-1).bit_length(), bits):
        yield [(i >> shift) & ((1 << bits)-1) for i in range(n**3)]
    yield [None if i%3 == 0 else 0 if i%3 == 1 else (1 << bits)-1 for i in range(n**3)]
    yield [None]*n**3


class TripleLatticeTests(unittest.TestCase):
    def test_address_and_storage(self):
        for n, counts in ((3, (1, 2, 1)), (5, (4, 8, 2)), (8, (16, 32, 8))):
            for i, c in enumerate(coords(n)):
                self.assertEqual(lat.index(n, *c), i)
                self.assertEqual(lat.coordinate(n, i), c)
            for bits, count in zip((2, 4), counts[:2]):
                self.assertEqual(lat.dimensions(n, bits), (count, counts[2]))
                for vals in patterns(n, bits):
                    grid = lat.pack(n, bits, vals)
                    self.assertEqual(raw_pair(grid), oracle_bytes(bits, vals))
                    self.assertEqual(cells(grid), vals)
                    self.assertEqual(lat.decode(lat.canonical(grid.record())), grid)
        for args in ((3, -1, 0, 0), (5, 0, 5, 0), (8, True, 0, 0)):
            with self.assertRaises(ValueError):
                lat.index(*args)
        self.assertEqual(sum(lat.dimensions(n, 2)[0]*8 for n in lat.SIDES), 168)
        self.assertEqual(sum(lat.dimensions(n, 4)[0]*8 for n in lat.SIDES), 336)
        self.assertEqual(sum(lat.dimensions(n, 2)[1]*8 for n in lat.SIDES), 88)

    def test_all_symmetries_and_inverse(self):
        for n in lat.SIDES:
            for bits in (2, 4):
                for vals in patterns(n, bits):
                    source = lat.pack(n, bits, vals)
                    for t in range(48):
                        target = lat.transform(source, t)
                        self.assertEqual(raw_pair(target), oracle_bytes(bits, oracle_transform(n, vals, t)))
                        self.assertEqual(lat.transform(target, lat.inverse(t)), source)
                # Count distinct spatial permutations even on symmetric values.
                maps = {tuple(oracle_transform(n, list(range(n**3)), t)) for t in range(48)}
                self.assertEqual(len(maps), 48)

    def test_projection_collisions_and_replay(self):
        for bits in (2, 4):
            for n in (3, 5):
                base = [0]*512
                changed = base.copy()
                changed[2] = 1  # x=2,y=z=0 is omitted by both maps.
                a, b = lat.pack(8, bits, base), lat.pack(8, bits, changed)
                self.assertNotEqual(a.identity(), b.identity())
                self.assertEqual(lat.project(a, n), lat.project(b, n))
                self.assertEqual(lat.projection_receipt(a, n)["discarded_cells"], 512-n**3)
                self.assertFalse(lat.projection_receipt(a, n)["lossless"])
                receipt = lat.projection_receipt(a, n)
                self.assertTrue(lat.verify_projection(a, n, lat.canonical(receipt)))
                with self.assertRaises(ValueError):
                    lat.verify_projection(b, n, lat.canonical(receipt))
                forged = {**receipt, "lossless": True}
                forged.pop("receipt_sha256")
                forged["receipt_sha256"] = hashlib.sha256(lat.canonical(forged)).hexdigest()
                with self.assertRaises(ValueError):
                    lat.verify_projection(a, n, lat.canonical(forged))
                for vals in patterns(8, bits):
                    source = lat.pack(8, bits, vals)
                    self.assertEqual(raw_pair(lat.project(source, n)),
                                     oracle_bytes(bits, oracle_projection(n, vals)))

    def test_seeded_roundtrips(self):
        rng = random.Random(603)
        for case in range(1000):
            n = lat.SIDES[case % 3]
            bits = (2, 4)[case % 2]
            vals = [None if rng.randrange(4) == 0 else rng.randrange(1 << bits)
                    for _ in range(n**3)]
            grid = lat.pack(n, bits, vals)
            t = rng.randrange(48)
            target = lat.transform(grid, t)
            self.assertEqual(raw_pair(grid), oracle_bytes(bits, vals))
            self.assertEqual(raw_pair(target), oracle_bytes(bits, oracle_transform(n, vals, t)))
            self.assertEqual(lat.transform(target, lat.inverse(t)), grid)

    def test_refusals(self):
        for n in (3, 5):
            for bits in (2, 4):
                g = lat.pack(n, bits, [None]*n**3)
                p = list(g.payload)
                p[-1] |= 1 << (n**3*bits % 64)
                with self.assertRaises(ValueError):
                    lat.Lattice(n, bits, tuple(p), g.mask)
                m = list(g.mask)
                m[-1] |= 1 << (n**3 % 64)
                with self.assertRaises(ValueError):
                    lat.Lattice(n, bits, g.payload, tuple(m))
        g = lat.pack(3, 2, [None]*27)
        for p, m in (((1,), g.mask), ((True,), g.mask), ((), g.mask), (g.payload, (-1,))):
            with self.assertRaises(ValueError):
                lat.Lattice(3, 2, p, m)
        for v in (-1, 4, True, 1.0):
            with self.assertRaises(ValueError):
                lat.pack(3, 2, [v]+[None]*26)
        for t in (-1, 48, True):
            with self.assertRaises(ValueError):
                lat.transform(g, t)
        for update in ({"side": True}, {"bits": 3}, {"mask_hex": "FF"*8}, {"extra": 0}):
            with self.assertRaises(ValueError):
                lat.decode(lat.canonical({**g.record(), **update}))
        with self.assertRaises(ValueError):
            lat.decode(lat.canonical(g.record()) + b" ")
        with self.assertRaises(ValueError):
            lat.project(g, 5)

    @unittest.skipUnless(os.environ.get("QADA603_NATIVE"), "native gate requires executable")
    def test_native_parity(self):
        native = str(Path(os.environ["QADA603_NATIVE"]).resolve(strict=True))
        records = []
        for n in lat.SIDES:
            for bits in (2, 4):
                for vals in patterns(n, bits):
                    source = lat.pack(n, bits, vals)
                    p, m = raw_pair(source)
                    operations = [("transform", t, oracle_transform(n, vals, t)) for t in range(48)]
                    if n == 8:
                        operations += [("project", k, oracle_projection(k, vals)) for k in (3, 5)]
                    for op, t, expected in operations:
                        args = [op, str(n), str(bits), str(t), p, m]
                        run = subprocess.run([native, *args], capture_output=True, check=True, timeout=10)
                        pair = oracle_bytes(bits, expected)
                        self.assertEqual(run.stdout, (" ".join(pair)+"\n").encode("ascii"))
                        self.assertEqual(run.stderr, b"")
                        records.append({"args": args, "output": run.stdout.decode("ascii")})
        g = lat.pack(3, 2, [None]*27)
        p, m = raw_pair(g)
        bad = [
            ["transform", "3", "2", "48", p, m],
            ["transform", "3", "2", "00", p, m],
            ["transform", "4", "2", "0", p, m],
            ["transform", "3", "3", "0", p, m],
            ["transform", "3", "2", "0", p[:-2], m],
            ["transform", "3", "2", "0", p, m+"00"],
            ["transform", "3", "2", "0", "01"+p[2:], m],
            ["transform", "3", "2", "0", p[:-2]+"80", m],
            ["transform", "3", "2", "0", p, m[:-2]+"80"],
            ["transform", "3", "2", "0", "FF"+p[2:], m],
            ["project", "3", "2", "5", p, m],
        ]
        large = lat.pack(8, 2, [0]*512)
        lp, lm = raw_pair(large)
        bad.append(["project", "8", "2", "8", lp, lm])
        for args in bad:
            run = subprocess.run([native, *args], capture_output=True, timeout=10)
            self.assertNotEqual(run.returncode, 0)
            self.assertEqual(run.stdout, b"")
        if os.environ.get("QADA603_EVIDENCE"):
            with Path(os.environ["QADA603_EVIDENCE"]).open("xb") as out:
                out.write(lat.canonical({"schema": "qada603.qualification.v1",
                                         "native_cases": records, "negative_args": bad}))


if __name__ == "__main__":
    unittest.main()
