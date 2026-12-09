"""Independent finite packing and synthetic Git object controls."""
# SPDX-License-Identifier: MPL-2.0
import json
from fractions import Fraction
from pathlib import Path
import subprocess
import tempfile
import unittest

from scripts import qada600_audit as audit

class ExcavationTests(unittest.TestCase):
    def test_packing(self):
        for n, words, padding, pauli_bytes in ((3, 1, 10, 16), (5, 4, 6, 64), (8, 16, 0, 256)):
            self.assertEqual(audit.packing(n, 2), {"cells": n**3, "words": words, "bytes": words*8, "padding": padding})
            self.assertEqual(audit.packing(n, 4)["bytes"], pauli_bytes)
        for n, b in ((True, 2), (3, 3), (7, 2), (3, True)):
            with self.assertRaises(ValueError):
                audit.packing(n, b)

    def test_coincidence(self):
        self.assertEqual(audit.coincidence([0, 0, 1, 1]), Fraction(1, 3))
        self.assertEqual(audit.coincidence([0, 1, 2, 3]), 0)
        self.assertEqual(audit.coincidence([0, 0, 0]), 1)
        with self.assertRaises(ValueError):
            audit.coincidence([0])

    def test_catalogue(self):
        catalog = json.loads(audit.CATALOG.read_text())
        self.assertEqual(catalog["schema"], "qada600.sources.v1")
        self.assertFalse(catalog["software_reuse"])
        self.assertEqual(catalog["donor_execution"], "NOT_RUN")
        self.assertEqual(len({s["id"] for s in catalog["sources"]}), 7)
        for source in catalog["sources"]:
            for oid in (source["commit"], source["tree"], *source["files"].values()):
                self.assertIsNotNone(audit.HEX.fullmatch(oid))
            self.assertEqual(audit.audit_source(source, None)["status"], "NOT_RUN")

    def test_git_anchor_and_mutations(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            def git(*args):
                return subprocess.check_output(["git", "-C", tmp, *args], stderr=subprocess.DEVNULL).decode().strip()
            git("init", "--object-format=sha1")
            (root / "a.txt").write_text("original")
            git("add", "a.txt")
            git("-c", "user.name=Test", "-c", "user.email=test@example.invalid", "-c", "commit.gpgsign=false", "commit", "-m", "fixture")
            source = {"id": "test", "commit": git("rev-parse", "HEAD"), "tree": git("rev-parse", "HEAD^{tree}"),
                      "files": {"a.txt": git("rev-parse", "HEAD:a.txt")}}
            self.assertEqual(audit.audit_source(source, root)["status"], "PASS")
            (root / "a.txt").write_text("changed working tree")
            self.assertEqual(audit.audit_source(source, root)["status"], "PASS")
            self.assertEqual(audit.audit_source({**source, "files": {"a.txt": "0"*40}}, root)["status"], "FAIL")
            self.assertEqual(audit.audit_source({**source, "tree": "0"*40}, root)["status"], "FAIL")
            self.assertEqual(audit.audit_source({**source, "commit": "0"*40}, root)["status"], "NOT_RUN")

    def test_missing_objects_and_identity_controls(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)

            def git(*args):
                return subprocess.check_output(
                    ["git", "-C", tmp, *args], stderr=subprocess.DEVNULL
                ).decode().strip()

            git("init", "--object-format=sha1")
            (root / "nested").mkdir()
            (root / "nested" / "a.txt").write_text("original")
            git("add", "nested/a.txt")
            git("-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                "-c", "commit.gpgsign=false", "commit", "-m", "fixture")
            source = {"id": "test", "commit": git("rev-parse", "HEAD"),
                      "tree": git("rev-parse", "HEAD^{tree}"),
                      "files": {"nested/a.txt": git("rev-parse", "HEAD:nested/a.txt")}}
            subtree = git("rev-parse", "HEAD:nested")
            blob = source["files"]["nested/a.txt"]
            self.assertEqual(audit.audit_source(source, root)["status"], "PASS")

            for kind, oid in (("commit", source["commit"]), ("root tree", source["tree"]),
                              ("subtree", subtree), ("blob", blob)):
                with self.subTest(kind=kind):
                    obj = root / ".git" / "objects" / oid[:2] / oid[2:]
                    original = obj.read_bytes()
                    obj.unlink()
                    try:
                        self.assertEqual(audit.audit_source(source, root)["status"], "NOT_RUN")
                        if kind == "root tree":
                            self.assertEqual(audit.audit_source(
                                {**source, "tree": "0"*40}, root)["status"], "FAIL")
                    finally:
                        obj.write_bytes(original)
                    self.assertEqual(audit.audit_source(source, root)["status"], "PASS")

            self.assertEqual(audit.audit_source(
                {**source, "files": {"nested/missing.txt": blob}}, root)["status"], "FAIL")
            self.assertEqual(audit.audit_source(
                {**source, "files": {"nested/a.txt": subtree}}, root)["status"], "FAIL")
            self.assertEqual(audit.audit_source(
                {**source, "commit": blob}, root)["status"], "FAIL")
            self.assertEqual(audit.audit_source(
                {**source, "commit": "bad-id"}, root)["status"], "FAIL")


if __name__ == "__main__":
    unittest.main()
