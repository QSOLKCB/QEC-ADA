# SPDX-License-Identifier: MPL-2.0
import io
import json
import os
from pathlib import Path
from random import Random
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from dec import e8, gkp, nested as n, nested_reference as ref
from scripts import qada708_inquisition as audit
from scripts import qada709_release as release
from scripts import qada709_study as study

BINS = {key: os.environ.get(f"QADA{num}_NATIVE")
        for key, (num, _) in release.PROJECTS.items()}
NATIVE = BINS["nested"]
PINS = json.loads((release.ROOT/release.PIN).read_bytes())


class NestedInvariant(unittest.TestCase):
    def test_all_basis_bits_and_inverse(self):
        for i in range(5):
            for bit in range(8):
                x = bytes(i)+bytes([1 << bit])+bytes(4-i)
                lane = (1 << (i + 5*(bit % 4)))
                self.assertEqual(n.pack(x), (lane, 0) if bit < 4 else (0, lane))
                self.assertEqual(n.unpack(n.pack(x)), x)
        self.assertEqual(audit.algebra()["check_rank"], 16)

    def test_logical_aliases_all_256(self):
        rows = [bytes([value])*5 for value in range(256)]
        results = n.simulate(rows, NATIVE)
        audit.validate(rows, results)
        for i, answer in enumerate(results):
            self.assertEqual(answer, n.Outcome(bytes(2), bytes(5), i))

    def test_syndrome_only_and_atomic_refusal(self):
        with patch.object(n, "recover", wraps=n.recover) as decoder:
            actual = n.simulate([bytes(5), bytes([1])*5, bytes((1, 4, 0, 0, 0))])
            decoder.assert_called_once_with([bytes(2), bytes(2), b"\x18\x00"], None)
        self.assertEqual([a.status for a in actual], list(n.OUTCOMES))
        self.assertIsNone(actual[-1].frame)
        self.assertIsNone(actual[-1].logical)
        for invalid in ((bytes(5), bytes(2), None), (bytes(5), bytes(2), bytes([1])*5),
                        (bytes(5), b"\x01\x00", bytes(5))):
            with self.assertRaises(ValueError):
                n.evaluate(*invalid)

    def test_shape_refusal_before_execution(self):
        with patch.object(n.subprocess, "run") as run:
            for bad in (b"", b"\0"*3, [0, 0], bytearray(2), None):
                with self.assertRaises(ValueError):
                    n.recover([bytes(2), bad], "unused")
            for bad in (bytes(4), bytes(6), [1]*5):
                with self.assertRaises(ValueError):
                    n.measure([bad], "unused")
            for bad in ((False, 1), (1, 1 << 20), (1,), (-1, 0)):
                with self.assertRaises(ValueError):
                    n.unpack(bad)
            run.assert_not_called()

    @unittest.skipUnless(NATIVE, "set QADA707_NATIVE")
    def test_bad_native_rows(self):
        for mode, data in (("measure", b"0000"), ("decode", b"0000000000"),
                           ("decode", b"ABC0"), ("decode", b"0000 "), ("decode", b""),
                           ("decode", b"00g0"), ("unknown", b"0000")):
            p = subprocess.run([NATIVE, mode], input=data+b"\n", capture_output=True)
            self.assertNotEqual(p.returncode, 0)
            self.assertEqual(p.stdout, b"")

    def test_disagreement_and_truncation(self):
        for raw in (b"", b"-\n", b"0000000000\n"*2, b"0101010101\n"):
            with patch.object(subprocess, "run", return_value=subprocess.CompletedProcess(
                    [], 0, stdout=raw, stderr=b"")):
                with self.assertRaises(ValueError):
                    n.recover([bytes(2)], "unused")


class ThirdInquisition(unittest.TestCase):
    def test_frozen_negative_witnesses(self):
        r = audit.bursts(NATIVE)
        self.assertEqual(r["witnesses"], PINS["witnesses"])
        self.assertEqual(r["two_sites"], {"DETECTED_UNRESOLVED": 1800, "LOGICAL_FAILURE": 450})

    def test_independent_displacement_oracle(self):
        rng = Random(708)
        tape = [tuple(rng.randint(-16000, 16000) for _ in range(8)) for _ in range(256)]
        tape.extend(tuple(k//2 for k in r) for r in e8.roots())
        for point in tape:
            self.assertEqual(ref.direct(point), e8.nearest(point)[1])
        for code in ("e8", "square"):
            for label in range(256):
                point = gkp.logical(code, label)
                ref.check_inner(code, point, label)
                with self.assertRaises(ValueError):
                    ref.check_inner(code, point, label ^ 1)

    def test_checker_kills_changed_class_and_lane(self):
        rows = [bytes([1, 0, 0, 0, 0])]
        for bad in (n.Outcome(bytes(2), bytes(5), 0),
                    n.Outcome(b"\x08\0", bytes([4, 0, 0, 0, 0]), 0),
                    n.Outcome(b"\x08\0", rows[0], 1)):
            with self.assertRaises(ValueError):
                audit.validate(rows, [bad])
        with self.assertRaises(ValueError):
            audit.validate(rows, [])

    @unittest.skipUnless(all(BINS.values()), "set all four native paths")
    def test_full_finite_native_gate(self):
        result = audit.qualify(BINS)
        self.assertEqual(release.digest(release.canonical(result)), PINS["inquisition_sha256"])
        self.assertEqual(result["census"]["patterns"], 1 << 20)
        self.assertEqual(result["bridge"]["accepted"], 76**2)


class HarmonicLattice(unittest.TestCase):
    def test_end_to_end_inner_outer_and_lift(self):
        rows = [bytes.fromhex(v) for v in audit.WITNESSES.values()]
        for grid in ("square", "e8"):
            streams = []
            for site in range(5):
                # A nonzero, sub-radius physical shift plus an aliased Pauli.
                tape = [gkp.add(gkp.logical(grid, row[site]), (17, -29, 0, 0, 0, 0, 0, 0))
                        for row in rows]
                labels, _ = study.inner(grid, tape, BINS["e8"] if grid == "e8" else None)
                streams.append(labels)
            result = study.combine(grid, streams, NATIVE)
            self.assertEqual([t[3] for t in result["records"]], [0, 0, 1, 2, None, None, None, 0])
            self.assertEqual(result["counts"], dict(zip(n.OUTCOMES, (3, 2, 3))))
            with self.assertRaises(ValueError):
                study.combine(grid, streams[:-1], NATIVE)
            with self.assertRaises(ValueError):
                study.combine(grid, streams[:-1]+[b""], NATIVE)

    def test_contrasts_keep_refusals_separate(self):
        def arm(values):
            return dict(records=[[v] for v in values])
        r = study.contrasts(dict(off=arm([0, None, 3]), counter=arm([None, 1, 0]),
                                 shield=arm([0, 0, 0])))
        self.assertEqual(r["off_to_counter"], [[0, 0, 1], [1, 0, 0], [0, 1, 0]])

    def test_stable_package_no_clobber_and_rehashed_forgery(self):
        def package(data):
            return release.archive({"study.json": data, "SHA256SUMS":
                                    (release.digest(data)+"  study.json\n").encode()})
        expected = package(b"original")
        self.assertEqual(expected, package(b"original"))
        with ZipFile(io.BytesIO(expected)) as z:
            self.assertEqual(z.namelist(), ["SHA256SUMS", "study.json"])
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)/"dossier.zip"
            release.deliver(p, expected, False)
            release.deliver(p, expected, True)
            with self.assertRaises(FileExistsError):
                release.deliver(p, b"another", False)
            self.assertEqual(p.read_bytes(), expected)
            p.write_bytes(package(b"modified"))
            with self.assertRaises(ValueError):
                release.deliver(p, expected, True)

    def test_source_and_qualification_pins(self):
        root = release.ROOT
        self.assertEqual(release.digest((root/release.PROTOCOL).read_bytes()),
                         "ffbfb5e74bdfe16c00f12c1ce02af930c88eb965cfddc119eb6f1a93c5797be7")
        self.assertEqual(release.digest((root/release.PIN).read_bytes()),
                         "b9fc69504aae9738e1256f42d1e4fd68413d9ac9bf2c292db25c9b6094d85465")
        files = {release.PIN: (root/release.PIN).read_bytes()}
        with patch.object(release, "snapshot", return_value=({}, files, {})), \
                patch.object(release, "isolated_run", return_value=({}, ({}, {}))):
            with self.assertRaisesRegex(ValueError, "inquisition regression"):
                release.build()
