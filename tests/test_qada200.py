# SPDX-License-Identifier: MPL-2.0
"""Independent bounded controls; no donor execution or theorem proof."""
import copy
import hashlib
import itertools
import json
from pathlib import Path
import sys
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import qada200_bridge as bridge
import verify_qada200_sources as sources


def fixture(name):
    return json.loads((ROOT / "fixtures/qada200" / (name + ".json")).read_text())


class BridgeTests(unittest.TestCase):
    def test_inventory(self):
        data = sources.inventory()
        self.assertEqual([28, 5], [len(s["files"]) for s in data["sources"]])
        reg = json.loads((ROOT / "formal/registry.json").read_text())
        self.assertEqual(16, len(reg["modules"]))
        self.assertEqual(251, sum(len(m["theorems"]) for m in reg["modules"]))
        self.assertTrue(all(t["lean"] == t["spark"] == "NOT_RUN"
                            for m in reg["modules"] for t in m["theorems"]))

    def test_inventory_rehash_does_not_admit_changed_registry(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for folder in ("fixtures", "formal"):
                (root / folder).mkdir()
            manifest = sources.inventory()
            forged = b'{}\n'
            (root / "formal/registry.json").write_bytes(forged)
            manifest["registry_sha256"] = hashlib.sha256(forged).hexdigest()
            (root / "fixtures/qada200_sources.json").write_text(json.dumps(manifest))
            with self.assertRaisesRegex(ValueError, "manifest differs"):
                sources.inventory(root)

    def test_registry_digest_checked_after_manifest_admission(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for folder in ("fixtures", "formal"):
                (root / folder).mkdir()
            manifest_path = root / "fixtures/qada200_sources.json"
            registry_path = root / "formal/registry.json"
            # Admit a reserialized but otherwise identical manifest explicitly
            # in this test. Keep the registry valid even after changing bytes
            # so downstream shape checks cannot mask a missing digest gate.
            manifest_raw = json.dumps(sources.inventory()).encode("ascii")
            manifest_path.write_bytes(manifest_raw)
            original = (ROOT / "formal/registry.json").read_bytes()
            registry_path.write_bytes(original)
            with patch.object(sources, "MANIFEST_SHA256",
                              hashlib.sha256(manifest_raw).hexdigest()):
                self.assertEqual(json.loads(manifest_raw), sources.inventory(root))
                changed = original + b"\n"
                self.assertEqual(json.loads(original), json.loads(changed))
                registry_path.write_bytes(changed)
                with self.assertRaisesRegex(ValueError, "theorem registry identity mismatch"):
                    sources.inventory(root)

    def test_git_operands_reject_options_before_subprocess(self):
        good = "a" * 40
        with patch.object(sources.subprocess, "run") as run:
            for bad in ("--help", "HEAD", "a" * 39, "A" * 40, good + ":file"):
                with self.subTest(operand=bad), self.assertRaises(ValueError):
                    sources.committed_blob_bytes(ROOT, bad)
                with self.subTest(commit=bad), self.assertRaises(ValueError):
                    sources.committed_blob_id(ROOT, bad, "file.txt")
            for bad in ("--help", "dir/-option", "a:b", "a\\b", "a/../b"):
                with self.subTest(path=bad), self.assertRaises(ValueError):
                    sources.committed_blob_id(ROOT, good, bad)
            run.assert_not_called()

    def test_source_path_boundary(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "ok").write_bytes(b"abc")
            (root / "link").symlink_to(root / "ok")
            self.assertEqual(b"abc", sources.regular(root, "ok"))
            for p in ("../ok", "x/../ok", "/etc/passwd", "x//ok", "x/./ok", "link"):
                with self.subTest(path=p), self.assertRaises((ValueError, OSError)):
                    sources.regular(root, p)

    def test_controls_and_nonmutation(self):
        for name, expected in (("continue", "continue"), ("guard", "guard"),
                               ("reject", "reject"), ("export", "guard")):
            with self.subTest(name=name):
                c, r = fixture("context"), fixture(name)
                before = copy.deepcopy((c, r))
                result = bridge.evaluate(c, r)
                self.assertEqual(expected, result["status"])
                self.assertEqual(c["residuals"], result["context"]["residuals"])
                self.assertFalse(result["closure_proved"])
                self.assertFalse(result["mathematical_relations_proved"])
                self.assertFalse(result["authorization_granted"])
                result["context"]["objects"].clear()
                self.assertEqual(before, (c, r))

    def test_independent_guard_truth_table(self):
        # Explicit independent expected table over relation state,
        # exact arguments, guard ownership and guard state.
        for declared, exact, scoped, clear in itertools.product((False, True), repeat=4):
            c, r = fixture("context"), fixture("continue")
            c["relations"][0]["status"] = "declared" if declared else "open"
            if not exact:
                r["args"].reverse()
            if not scoped:
                c["guards"][0]["target"] = "Z"
            c["guards"][0]["status"] = "declared_clear" if clear else "open"
            r["guards"] = []
            expected = "reject" if not exact else (
                "continue" if declared and scoped and clear else "guard")
            with self.subTest(case=(declared, exact, scoped, clear)):
                self.assertEqual(expected, bridge.evaluate(c, r)["status"])

    def test_guard_does_not_transfer_between_relations(self):
        c, r = fixture("context"), fixture("continue")
        r["guards"] = ["gYZ"]
        self.assertEqual("reject", bridge.evaluate(c, r)["status"])
        c["guards"].append({"id":"gX", "target":"X", "status":"failed", "evidence":"test"})
        r["guards"] = []
        self.assertEqual("guard", bridge.evaluate(c, r)["status"])

    def test_equal_hash_does_not_create_relation(self):
        c, r = fixture("context"), fixture("continue")
        c["relations"] = []
        c["guards"] = []
        self.assertEqual("reject", bridge.evaluate(c, r)["status"])

    def test_invalid_masks_and_wrong_types(self):
        for value in ("f"*17, "0"*15, "F"*16, -1, True, [], "0x"+"0"*16):
            c = fixture("context")
            c["objects"][0]["mask"] = value
            with self.subTest(mask=value), self.assertRaises(ValueError):
                bridge.evaluate(c, fixture("continue"))
        c = fixture("context")
        c["objects"][0]["kind"] = "state"
        with self.assertRaises(ValueError):
            bridge.evaluate(c, fixture("continue"))

    def test_strict_json_and_bounds(self):
        for raw in (b'{"a":1,"a":2}', b'{"a":NaN}', b'{"a":1.0}',
                    b"["*2000+b"]"*2000, b" "* (bridge.MAX_BYTES+1)):
            with self.subTest(length=len(raw)), self.assertRaises(ValueError):
                bridge.parse(raw)
        c = fixture("context")
        c["objects"] *= 17
        with self.assertRaises(ValueError):
            bridge.evaluate(c, fixture("continue"))

    def test_explicit_json_depth_and_quoted_brackets(self):
        n = bridge.MAX_DEPTH
        self.assertEqual("[" * 40, bridge.parse(bridge.canonical("[" * 40)))
        self.assertEqual('quoted " brackets [{}]', bridge.parse(
            bridge.canonical('quoted " brackets [{}]')))
        bridge.parse(b"[" * n + b"]" * n)
        with self.assertRaises(ValueError):
            bridge.parse(b"[" * (n + 1) + b"]" * (n + 1))

    def test_independent_source_bytes_and_changed_checkout(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # A disposable, locally authored Git object database. Never
            # execute any content from a donor repository.
            def git(*args):
                return subprocess.run(
                    ["git", "-C", str(root), *args], check=True,
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                    timeout=15).stdout.decode().strip()
            git("init")
            git("config", "user.name", "QADA test")
            git("config", "user.email", "test@example.invalid")
            git("config", "commit.gpgsign", "false")
            raw = b"local synthetic source\n"
            (root / "source.txt").write_bytes(raw)
            git("add", "source.txt")
            git("-c", "core.hooksPath=/dev/null", "commit", "-m", "synthetic")
            pin = {"commit": git("rev-parse", "HEAD"),
                   "tree": git("rev-parse", "HEAD^{tree}"),
                   "files": [{"path": "source.txt", "size": len(raw),
                              "git_blob_sha1": git("rev-parse", "HEAD:source.txt"),
                              "sha256": hashlib.sha256(raw).hexdigest()}]}
            self.assertEqual(1, sources.verify_source(pin, root))
            (root / "source.txt").write_bytes(b"changed")
            with self.assertRaises(ValueError):
                sources.verify_source(pin, root)
            (root / "source.txt").write_bytes(raw)
            forged = copy.deepcopy(pin)
            forged["commit"] = "0" * 40
            with self.assertRaises(ValueError):
                sources.verify_source(forged, root)
            forged = copy.deepcopy(pin)
            forged["tree"] = "0" * 40
            with self.assertRaises(ValueError):
                sources.verify_source(forged, root)

    def test_unknown_fields_duplicate_ids_and_invalid_request(self):
        c = fixture("context")
        c["objects"].append(copy.deepcopy(c["objects"][0]))
        with self.assertRaises(ValueError):
            bridge.evaluate(c, fixture("continue"))
        r = fixture("continue")
        r["execute"] = "arbitrary"
        with self.assertRaises(ValueError):
            bridge.evaluate(fixture("context"), r)

    def test_replay_and_rehashed_forgery(self):
        c, r = fixture("context"), fixture("guard")
        actual = bridge.receipt(c, r)
        raw = bridge.canonical(actual)
        self.assertEqual(raw, bridge.canonical(bridge.receipt(c, r)))
        bridge.verify(c, r, raw)
        actual["result"]["status"] = "continue"
        actual["receipt_sha512"] = bridge.hash512(
            {k:v for k,v in actual.items() if k != "receipt_sha512"})
        with self.assertRaises(ValueError):
            bridge.verify(c, r, bridge.canonical(actual))

    def test_receipt_binds_actual_verifier_source_and_replay(self):
        c, r = fixture("context"), fixture("continue")
        actual = bridge.receipt(c, r)
        self.assertEqual("qec-ada.qada200.receipt.v2", actual["schema"])
        original = Path(sources.__file__).read_bytes()
        self.assertEqual(hashlib.sha256(original).hexdigest(),
                         actual["source_verifier_sha256"])
        self.assertEqual(hashlib.sha256(Path(bridge.__file__).read_bytes()).hexdigest(),
                         actual["implementation_sha256"])
        raw = bridge.canonical(actual)
        # Simulate different verifier source identity without changing the
        # checkout or executing modified source. Only the helper bytes change.
        with tempfile.TemporaryDirectory() as tmp:
            helper = Path(tmp) / "verify_qada200_sources.py"
            helper.write_bytes(original)
            with patch.object(sources, "__file__", str(helper)):
                bridge.verify(c, r, raw)
                helper.write_bytes(original + b"\n# changed helper\n")
                changed = bridge.receipt(c, r)
                self.assertEqual(actual["result"], changed["result"])
                self.assertEqual(actual["implementation_sha256"],
                                 changed["implementation_sha256"])
                self.assertNotEqual(actual["source_verifier_sha256"],
                                    changed["source_verifier_sha256"])
                with self.assertRaisesRegex(ValueError, "receipt replay mismatch"):
                    bridge.verify(c, r, raw)
                bridge.verify(c, r, bridge.canonical(changed))

    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "receipt"
            bridge.publish(path, b"first")
            with self.assertRaises(FileExistsError):
                bridge.publish(path, b"second")
            self.assertEqual(b"first", path.read_bytes())


if __name__ == "__main__":
    unittest.main()
