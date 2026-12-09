# SPDX-License-Identifier: MPL-2.0
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from dec import glass_box as box
from dec import glass_reference as ref

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import qada502_verify as frozen


class GlassBoxTests(unittest.TestCase):
    def test_independent_reference(self):
        _, synd, span, _, table = frozen.model()
        self.assertEqual(ref.representatives(), table)
        self.assertEqual(ref.stabilizers(), span)
        for lane in range(1024):
            self.assertEqual(ref.measure(lane), synd[lane])
            self.assertEqual(ref.measure(lane << 10), synd[lane] << 4)
        self.assertEqual(ref.evaluate(0, 0, 0), "CORRECTED")
        self.assertEqual(ref.evaluate(31, 0, 0), "LOGICAL_FAILURE")
        for s, c in table.items():
            self.assertEqual(ref.evaluate(c, s, c), "CORRECTED")
        missing = next(s for s in range(256) if s not in table)
        e = next(e for e in range(1 << 20) if synd[e & 1023] + 16 * synd[e >> 10] == missing)
        self.assertEqual(ref.evaluate(e, missing, None), "DETECTED_UNRESOLVED")
        with self.assertRaises(ValueError):
            ref.evaluate(0, 1, None)
        with self.assertRaises(ValueError):
            ref.evaluate(0, 0, next(c for c in table.values() if c))

    def test_admission(self):
        for s in range(256):
            value = box.request(s)
            self.assertEqual(box.decode_request(box.canonical(value.record())), value)
        for s in (-1, 256, True, 1.0, "1", None):
            with self.assertRaises(ValueError):
                box.request(s)
        record = box.request(0).record()
        for changed in ({"policy": "adaptive"}, {"model": "gf4.v1"}, {"model_sha256": "0"*64},
                        {"schema": "v2"}, {"error": 0}, {"syndrome": True}, {"syndrome": 0.0}):
            with self.assertRaises(ValueError):
                box.decode_request(box.canonical({**record, **changed}))
        raw = box.canonical(record)
        for invalid in (raw + b" ", raw.replace(b'"syndrome":0', b'"syndrome":0,"syndrome":0'),
                        b"{}", b" " * 513, b"\xff"):
            with self.assertRaises(ValueError):
                box.decode_request(invalid)

    def test_execution_failure_controls(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / "native"
            exe.write_bytes(b"native fixture")
            native = box.Native(exe, hashlib.sha256(exe.read_bytes()).hexdigest())
            with patch("dec.glass_box.subprocess.run") as run:
                run.return_value = subprocess.CompletedProcess([], 0, b"0 0\n", b"")
                receipt = box.execute(box.request(0), native)
                self.assertEqual(receipt["result"]["status"], "FOUND")
                self.assertIsNone(receipt["result"]["logical_outcome"])
                self.assertTrue(box.verify(box.request(0), native, box.canonical(receipt)))
                self.assertEqual(run.call_args.args[0], [str(exe), "decode", box.MODEL, "0"])
                self.assertIs(run.call_args.kwargs["stdin"], subprocess.DEVNULL)
                forged = {**receipt, "result": {**receipt["result"], "logical_outcome": "CORRECTED"}}
                forged.pop("receipt_sha256")
                forged["receipt_sha256"] = box.digest(box.canonical(forged))
                with self.assertRaises(ValueError):
                    box.verify(box.request(0), native, box.canonical(forged))
                for stdout, stderr in ((b"0 1\n", b""), (b"0 0\nextra", b""),
                                       (b"1 0\n", b""), (b"0 -1\n", b""), (b"0 0\n", b"error")):
                    run.return_value = subprocess.CompletedProcess([], 0, stdout, stderr)
                    with self.assertRaises(box.NativeFailure):
                        box.execute(box.request(0), native)
                run.side_effect = subprocess.TimeoutExpired([], 10)
                with self.assertRaises(box.NativeFailure):
                    box.execute(box.request(0), native)
                run.side_effect = None
                exe.write_bytes(b"changed")
                with self.assertRaises(box.NativeFailure):
                    box.execute(box.request(0), native)

    @unittest.skipUnless(os.environ.get("QADA601_NATIVE"), "native gate requires explicit executable")
    def test_native_exhaustive_and_replay(self):
        path = Path(os.environ["QADA601_NATIVE"])
        native = box.Native(path, box.file_digest(path))
        table = frozen.model()[-1]
        first = []
        for s in range(256):
            value = box.request(s)
            receipt = box.execute(value, native)
            self.assertEqual(receipt["result"]["correction"], table.get(s))
            self.assertEqual(receipt["result"]["status"], "FOUND" if s in table else "NO_REPRESENTATIVE")
            self.assertIsNone(receipt["result"]["logical_outcome"])
            raw = box.canonical(receipt)
            self.assertTrue(box.verify(value, native, raw))
            first.append(raw)
        self.assertEqual(sum(json.loads(raw)["result"]["status"] == "FOUND" for raw in first), 76)
        with self.assertRaises(ValueError):
            box.verify(box.request(1), native, first[0])
        cmd = [sys.executable, "-m", "dec.glass_box", "--native", str(path),
               "--native-sha256", native.sha256]
        for s in (0, 255):
            raw = box.canonical(box.request(s).record())
            result = subprocess.run(cmd, input=raw, capture_output=True, check=True, cwd=ROOT)
            self.assertEqual(result.stdout, first[s])
            self.assertEqual(result.stderr, b"")
        result = subprocess.run(cmd, input=b"{}", capture_output=True, cwd=ROOT)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, b"")

if __name__ == "__main__":
    unittest.main()
