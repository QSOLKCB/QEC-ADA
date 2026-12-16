# SPDX-License-Identifier: MPL-2.0
import cmath
from hashlib import sha256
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

from dec import e8, harmonic as h
from scripts import qada703_lab as base, qada706_lab as lab

NATIVE = os.environ.get("QADA706_NATIVE")
DECODER = os.environ.get("QADA701_NATIVE")
PIN = (base.ROOT/"fixtures/qada704-706.json").read_bytes()


def tone(t, frequency=1):
    a = math.tau*frequency*t/32
    return (round(3000*math.sin(a)), round(2000*math.cos(a)),
            round(-1234*math.sin(a+.7)), 0, 0, 0, 0, 0)


def support(x):
    return max(e8.dot(x, root) for root in e8.roots())//2048


class HarmonicObserver(unittest.TestCase):
    def test_phase_and_independent_complex_dft(self):
        for b in range(1, 5):
            for origin in (0, 3, 23):
                rows = [tone(origin+i, b) for i in range(32)]
                d = h.observe(rows)
                self.assertEqual((d.status, d.frequency), ("LOCK", b))
                for a, s, values in zip(d.cosine, d.sine, zip(*rows)):
                    z = sum(v*cmath.exp(-1j*math.tau*b*t/32)
                            for t, v in enumerate(values))/16
                    self.assertAlmostEqual(z.real, a, delta=.7)
                    self.assertAlmostEqual(z.imag, -s, delta=.7)
                for ahead in (1, 2, 8, 17, 32):
                    want = tone(origin+31+ahead, b)
                    for u, v in zip(h.forecast(d, ahead), want):
                        self.assertLessEqual(abs(u-v), 2)

    def test_equal_power_opposite_phase(self):
        a, b = [h.observe([tone(i+offset) for i in range(32)]) for offset in (0, 16)]
        self.assertEqual(a.energy, b.energy)
        self.assertNotEqual(a.sine, b.sine)
        self.assertEqual(h.add(h.forecast(a, 2), h.forecast(b, 2)), h.ZERO)

    def test_silence_dc_out_of_band_and_mixed_bins(self):
        for samples in ([h.ZERO]*32, [(16384,)*8]*32, [tone(i, 5) for i in range(32)],
                        [h.add(tone(i), tone(i, 2)) for i in range(32)]):
            d = list(h.controller(samples, 2, 1100))[-1]
            self.assertEqual((d.status, d.counter, d.shield), ("HOLD", h.ZERO, h.ZERO))
        self.assertEqual(h.observe([h.ZERO]*32).frequency, 1)

    def test_gap_reset_and_prefix_invariance(self):
        prefix = [tone(i) for i in range(55)]
        a = list(h.controller(prefix+[None]+prefix, 3, 1100))
        b = list(h.controller(prefix+[(1234,)*8]*30, 3, 1100))
        self.assertEqual(a[:55], b[:55])
        self.assertEqual(a[55].status, "GAP")
        self.assertEqual(a[:55], a[56:])
        self.assertEqual([x.status for x in a[:32]], ["WARM"]*31+["LOCK"])
        self.assertEqual(lab.applied(a, 3, "shield")[:58], lab.applied(b, 3, "shield")[:58])

    def test_bad_windows_and_controls(self):
        for w in ([h.ZERO]*31, [h.ZERO]*31+[None], [(True,)*8]*32,
                  [(16385,)*8]*32, [(0,)*7]*32):
            with self.assertRaises(ValueError):
                h.observe(w)
        for d, b in ((0, 0), (33, 0), (True, 100), (1, 4097), (2, -1), (1, .5)):
            with self.assertRaises(ValueError):
                h.decisions([h.ZERO], d, b)


class Counterwave(unittest.TestCase):
    def test_arrival_and_inflight_commands(self):
        rows = [tone(i) for i in range(32)]+[None]*8
        commands = h.decisions(rows, 3, 4096)
        for arm in ("counter", "shield"):
            drives = lab.applied(commands, 3, arm)
            self.assertEqual(drives[:34], [h.ZERO]*34)
            self.assertLessEqual(h.norm2(h.add(drives[34], tone(34))), 12)
            self.assertEqual(drives[35:], [h.ZERO]*5)

    def test_bounded_and_exact_when_unsaturated(self):
        v = (401, -377, 102, -5, 111, 304, 3, 200)
        for budget in (0, 1, 75, 1000):
            c, s, _ = h.drives(v, budget)
            self.assertLessEqual(h.norm2(c), budget**2)
            self.assertLessEqual(h.norm2(s), h.norm2(c))
            if budget == 1000:
                self.assertEqual(h.add(c, v), h.ZERO)
                self.assertEqual(s, c)

    def test_late_and_false_reference_can_harm(self):
        tapes, sensors = lab.sources(706, 160)
        for name in ("late90", "false_tone"):
            cmd = h.decisions(sensors[name], 2, 1100)
            u = lab.applied(cmd, 2, "counter")
            before = sum(map(h.norm2, tapes[name]))
            after = sum(h.norm2(h.add(a, b)) for a, b in zip(tapes[name], u))
            self.assertGreater(after, before)


class GeometricShield(unittest.TestCase):
    def test_pressure_against_all_roots_and_energy(self):
        rng = Random(706)
        for _ in range(300):
            v = tuple(rng.randint(-65536, 65536) for _ in range(8))
            budget = rng.randint(0, 4096)
            c, s, _ = h.drives(v, budget)
            self.assertEqual(h.pressure(v), support(v))
            self.assertLessEqual(support(h.add(v, s)), support(h.add(v, c)))
            self.assertLessEqual(h.norm2(s), h.norm2(c))
            self.assertLessEqual(h.norm2(c), budget*budget)

    def test_root_boundary_and_nonradial_witness(self):
        for root in e8.roots():
            self.assertEqual(h.pressure(tuple(k//2 for k in root)), 8192)
        v = (3500, 700, 200, 10, 0, 0, 0, 0)
        c, s, choice = h.drives(v, 1100)
        self.assertEqual((choice, support(h.add(v, c)), support(h.add(v, s))),
                         (2, 5818, 5428))

    @unittest.skipUnless(NATIVE, "set QADA706_NATIVE for Ada controller")
    def test_native_full_stream(self):
        rng = Random(704)
        rows = [tuple(rng.randint(-16384, 16384) for _ in range(8)) for _ in range(50)]
        rows += [None]+[(16384,)*8]*32+[None]
        for b in range(1, 5):
            rows.extend(tone(i, b) for i in range(80))
        rows.extend(tuple((16384 if math.sin((t+.5)*math.tau/32) > 0 else -16384)
                          for _ in range(8)) for t in range(64))
        for d, budget in ((1, 0), (2, 1100), (32, 4096)):
            native = h.decisions(rows, d, budget, NATIVE)
            self.assertEqual(native, list(h.controller(rows, d, budget)))
            self.assertIn("LOCK", {c.status for c in native})

    @unittest.skipUnless(NATIVE, "set QADA706_NATIVE for Ada controller")
    def test_native_malformed(self):
        for args in ([], ["0", "0"], ["33", "2"], ["1", "4097"], ["1", "-1"]):
            self.assertNotEqual(subprocess.run([NATIVE, *args], input=b"", capture_output=True).returncode, 0)
        for row in ("", "0 "*6+"0", "0 "*8+"1", "0 "*7+"16385", "1"*128,
                    "0 "*7+"-16385", "0 "*7+"1.0", "0 "*7+"+0", "0 "*7+"0 "):
            p = subprocess.run([NATIVE, "1", "0"], input=row+"\n", text=True, capture_output=True)
            self.assertNotEqual(p.returncode, 0, row)
            self.assertEqual(p.stdout, "")

    def test_native_incomplete_and_forged(self):
        for out, err in (("", ValueError), ("LOCK 1 2\n", ArithmeticError)):
            with patch.object(h.subprocess, "run", return_value=subprocess.CompletedProcess(
                    [], 0, stdout=out, stderr="")):
                with self.assertRaises(err):
                    h.decisions([h.ZERO], 1, 500, "bad")


class PairedLab(unittest.TestCase):
    def test_frozen_trial_and_unchanged_off_arm(self):
        self.assertEqual(sha256(PIN).hexdigest(),
                         "f052b76950f0c3ae7b0f19b2e2119b956d42266a87ff1773c8d4ae583988540c")
        pin = json.loads(PIN)
        ref = base.run(pin["seed"], pin["frames"])
        native = dict(controller=NATIVE, decoder=DECODER) if NATIVE and DECODER else {}
        rows = lab.run(pin["seed"], pin["frames"], **native)["families"]
        self.assertEqual(lab.digest(rows), pin["families_sha256"])
        for family, record in ref["families"].items():
            self.assertEqual(record["tape_sha256"], rows[family]["tape_sha256"])
            for code in ("e8", "square"):
                self.assertEqual(record[code], rows[family]["arms"]["off"][code])
        for row in rows.values():
            arms = row["arms"]
            self.assertLessEqual(arms["shield"]["energy"], arms["counter"]["energy"])
            for key, contrast in row["contrasts"].items():
                a, b = key.split("_to_")
                for code, c in contrast.items():
                    self.assertEqual(arms[a][code]["failures"]-arms[b][code]["failures"],
                                     c["improved"]-c["regressed"])

    def test_bad_parameters_and_replay_tamper(self):
        for kwargs in (dict(seed=False), dict(frames=33), dict(frames=20_001),
                       dict(controller="missing"), dict(decoder="missing")):
            with self.assertRaises(ValueError):
                lab.run(**kwargs)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"lab.json"
            record = lab.run(frames=40)
            record["families"]["oblique"]["redirected"] += 1
            path.write_bytes(base.canonical(record))
            p = subprocess.run([sys.executable, "-m", "scripts.qada706_lab",
                                "--frames", "40", "--verify", str(path)],
                               cwd=base.ROOT, capture_output=True)
            self.assertIn(b"receipt differs", p.stderr)
            self.assertNotEqual(p.returncode, 0)
