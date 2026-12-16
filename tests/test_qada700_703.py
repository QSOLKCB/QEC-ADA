# SPDX-License-Identifier: MPL-2.0
from hashlib import sha256
from itertools import product
import json
import math
import os
from pathlib import Path
from random import Random
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from dec import e8, gkp
from scripts import qada703_lab as lab

S = 4096
NATIVE = os.environ.get("QADA701_NATIVE")
FIXTURE = (lab.ROOT / "fixtures/qada700-703.json").read_bytes()
PIN = json.loads(FIXTURE)


def exhaustive(x):
    # For each coordinate parity choose the closest progression member,
    # then enumerate all even binary patterns (no prefix or repair logic).
    candidates = []
    for offset in (0, S//2):
        choices = []
        for v in x:
            lo = (v-offset)//S
            values = [offset+i*S for i in range(lo-1, lo+3)]
            choices.append([min(values[k::2], key=lambda a: (abs(v-a), a))
                            for k in (0, 1)])
        for p in product(*choices):
            if sum(p) % (2*S) == 0:
                candidates.append((sum((a-b)**2 for a, b in zip(p, x)), p))
    return min(candidates)


def corpus():
    rng = Random(701)
    yield e8.ZERO
    for r in e8.roots():
        for sign in (-1, 0, 1):
            yield tuple(k//2 + sign*((k > 0)-(k < 0)) for k in r)
    for _ in range(1024):
        yield tuple(rng.randint(-e8.LIMIT, e8.LIMIT) for _ in range(8))
        yield tuple(rng.randint(-8, 8)*1024 for _ in range(8))
    for s in (1, -1):
        yield (s*e8.LIMIT,)*8
        yield (s*e8.LIMIT,)+(0,)*7


class ExceptionalGeometry(unittest.TestCase):
    def test_basis_and_shell(self):
        self.assertEqual(sha256(FIXTURE).hexdigest(),
                         "0a87ad429538b3562c5be5100ee2ee5a56f751acd6875099a4f89f033091a83a")
        self.assertEqual(e8.verify(), dict(roots=240, minimum_squared=2, covolume=1))
        roots = set(e8.roots())
        self.assertEqual(sha256(lab.canonical(sorted(roots))).hexdigest(), PIN["roots_sha256"])
        # Exhaust both cosets inside the ball in doubled coordinates.
        shell = set()
        for alphabet in ((-2, 0, 2), (-1, 1)):
            for p in product(alphabet, repeat=8):
                if 0 < sum(k*k for k in p) <= 8 and sum(p) % 4 == 0:
                    shell.add(tuple(k*2048 for k in p))
        self.assertEqual(shell, roots)
        for a in roots:
            for b in roots:
                q, r = divmod(e8.dot(a, b), S*S)
                self.assertEqual(r, 0)
                self.assertIn(gkp.add(a, gkp.times(-q, b)), roots)

    def test_boundaries_and_independent_search(self):
        for r in e8.roots():
            mid = tuple(k//2 for k in r)
            step = tuple((k > 0)-(k < 0) for k in r)
            self.assertEqual(e8.nearest(mid), (S*S//2, min(e8.ZERO, r)))
            self.assertEqual(e8.nearest(gkp.add(mid, step))[1], r)
            self.assertEqual(e8.nearest(gkp.add(mid, gkp.times(-1, step)))[1], e8.ZERO)
        for i, x in enumerate(corpus()):
            if i % 16 == 0 or i >= 2769:
                self.assertEqual(e8.nearest(x), exhaustive(x))

    def test_bad_vectors(self):
        for x in ((), [0]*8, (False,)*8, (0.0,)*8, (e8.LIMIT+1,)*8):
            with self.assertRaises(ValueError):
                e8.nearest(x)
        self.assertFalse(e8.member((S,)+(0,)*7))
        self.assertFalse(e8.member((2048,)*4+(0,)*4))

    @unittest.skipUnless(NATIVE, "set QADA701_NATIVE to the Ada executable")
    def test_native_parity(self):
        batch = list(corpus())
        self.assertEqual(e8.native_batch(NATIVE, batch), list(map(e8.nearest, batch)))

    @unittest.skipUnless(NATIVE, "set QADA701_NATIVE to the Ada executable")
    def test_native_invalid(self):
        for text in ("", "0 "*6+"0", "0 "*8+"0", "0 "*7+"1.0",
                     "0 "*7+"1_0", "0 "*7+"1000000001", "0 "*7+"-1000000001",
                     "0 "*7+"+1", "1"*200):
            p = subprocess.run([NATIVE], input=text+"\n", text=True, capture_output=True)
            self.assertNotEqual(p.returncode, 0)
            self.assertEqual(p.stdout, "")
        p = subprocess.run([NATIVE], input="0 0 0 0 0 0 0 0\n\n", text=True, capture_output=True)
        self.assertNotEqual(p.returncode, 0)


class QuantumCrystal(unittest.TestCase):
    def test_symplectic_encoder_and_signed_kets(self):
        self.assertEqual(list(map(list, gkp.E8)), PIN["darboux"])
        self.assertEqual(abs(e8.determinant(gkp.E8)), S**8)
        self.assertTrue(all(e8.member(v) for v in gkp.E8))
        for code in ("square", "e8"):
            for i, a in enumerate(gkp.basis(code)):
                self.assertEqual(gkp.encode(code, gkp.SQUARE[i]), a)
                for j, b in enumerate(gkp.basis(code)):
                    self.assertEqual(gkp.omega(a, b),
                                     (1 if i % 2 == 0 else -1)*S*S if j == (i ^ 1) else 0)
            for k in range(16):
                generators = gkp.ket(code, k)
                self.assertEqual(abs(e8.determinant([v for v, _ in generators])), 16*S**8)
                for v, sign in generators:
                    for w, _ in generators:
                        self.assertEqual(gkp.omega(v, w) % (2*S*S), 0)
                    shift = gkp.logical(code, sum(((k >> i) & 1) << (2*i) for i in range(4)))
                    self.assertEqual(sign, (-1)**(gkp.omega(shift, v)//(S*S)))

    def test_all_logical_aliases(self):
        for code in ("square", "e8"):
            for label in range(256):
                p = gkp.logical(code, label)
                self.assertEqual(gkp.syndrome(code, p), e8.ZERO)
                self.assertEqual(gkp.classify(code, p), label)
                for b in gkp.basis(code):
                    self.assertEqual(gkp.classify(code, gkp.add(p, gkp.times(2, b))), label)
            self.assertIsNone(gkp.classify(code, (1,)+(0,)*7))
            self.assertEqual(gkp.recover(code, [e8.ZERO]), [e8.ZERO])

    def test_recovery_matches_direct_scoring_including_ties(self):
        batch = list(corpus())
        measurements = [gkp.syndrome("e8", x) for x in batch]
        corrections = gkp.recover("e8", measurements, NATIVE)
        for x, c in zip(batch, corrections, strict=True):
            self.assertEqual(gkp.add(x, c), e8.nearest(x)[1])

    def test_invalid_and_disagreement(self):
        for bad in ((-1,)*8, (2*S,)*8, (True,)*8, (1,)+(0,)*7):
            with self.assertRaises(ValueError):
                gkp.recover("e8", [bad])
        for arg in (True, -1, 256):
            with self.assertRaises(ValueError):
                gkp.logical("e8", arg)
        with patch.object(e8, "native_batch", return_value=[(1, e8.ZERO)]):
            with self.assertRaises(ArithmeticError):
                gkp.recover("e8", [e8.ZERO], "bad")


class ResonantField(unittest.TestCase):
    def test_frozen_paired_replay(self):
        record = lab.run(PIN["seed"], PIN["trials"], NATIVE)
        self.assertEqual(sha256(lab.canonical(record["families"])).hexdigest(),
                         PIN["families_sha256"])
        for row in record["families"].values():
            pairs = row["paired"]
            self.assertEqual(sum(pairs.values()), PIN["trials"])
            for code in ("square", "e8"):
                self.assertEqual(row[code]["failures"], pairs["both"]+pairs[code+"_only"])
        for seed, n in ((True, 1), (-1, 1), (1, 0), (1, 20001), (1, 1.5)):
            with self.assertRaises(ValueError):
                lab.tapes(seed, n)

    def test_noise_structure(self):
        tapes = lab.tapes(703, 4096)
        g = tapes["gaussian"]
        for t, (p, x) in enumerate(zip(tapes["periodic_axis"], g)):
            self.assertEqual(p[1:], x[1:])
            u = t % 32
            self.assertLessEqual(abs(p[0]-x[0]-tapes["periodic_axis"][u][0]+g[u][0]), 2)
        for family, lag, index, want in (("gaussian", 0, 1, 0), ("spatial", 0, 1, .75),
                                          ("temporal", 1, 0, .9)):
            rows = tapes[family]
            a = [x[0] for x in rows[:len(rows)-lag]]
            b = [x[index] for x in rows[lag:]]
            self.assertAlmostEqual(e8.dot(a, b)/math.sqrt(e8.dot(a, a)*e8.dot(b, b)),
                                   want, delta=.06)

    def test_replay_rejects_changed_total(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"run.json"
            record = lab.run(703, 8)
            record["families"]["spatial"]["e8"]["failures"] += 1
            path.write_bytes(lab.canonical(record))
            p = subprocess.run([sys.executable, "-m", "scripts.qada703_lab",
                                "--trials", "8", "--verify", str(path)],
                               capture_output=True, cwd=lab.ROOT)
            self.assertNotEqual(p.returncode, 0)
            self.assertIn(b"receipt differs", p.stderr)
