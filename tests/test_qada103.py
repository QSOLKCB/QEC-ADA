# SPDX-License-Identifier: MPL-2.0
"""Executed domain tests, not formal proof."""
import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import unittest
import sys
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
BINARY = ROOT / "build/bin" / ("qec_proof_probe.exe" if os.name == "nt"
                              else "qec_proof_probe")


sys.path.insert(0, str(ROOT / "scripts"))
import prove_qada103 as driver


class ProofInvocationTests(unittest.TestCase):
    """Synthetic subprocess observations only; never formal evidence."""

    def invoke(self, tool, responses):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "output ; $(not-a-command)"
            with patch.object(sys, "argv", ["prove_qada103.py", "--output", str(out)]), \
                 patch.object(driver, "git", return_value=b"test-source-id"), \
                 patch.object(driver, "identities", return_value={}), \
                 patch.object(driver.shutil, "which", return_value=tool), \
                 patch.object(driver.subprocess, "run", side_effect=responses) as run, \
                 contextlib.redirect_stdout(io.StringIO()):
                result = driver.main()
            return result, json.loads((out / "receipt.json").read_text()), run.call_args_list

    def test_fixed_invocations_and_output_is_data_only(self):
        tool = str(ROOT / "trusted toolchain" / "gnatprove")
        version_args = ["gnatprove", "--version"]
        proof_args = ["gnatprove", *driver.ARGS]
        result, receipt, calls = self.invoke(tool, [
            subprocess.CompletedProcess(version_args, 0, b"synthetic version"),
            subprocess.CompletedProcess(proof_args, 0, b"synthetic report"),
        ])
        self.assertEqual(0, result)
        self.assertEqual("PASS", receipt["status"])
        self.assertEqual(proof_args, receipt["command"])
        self.assertEqual([version_args, proof_args], [c.args[0] for c in calls])
        for call in calls:
            self.assertEqual(tool, call.kwargs["executable"])
            self.assertIs(False, call.kwargs["shell"])
            self.assertEqual(ROOT, call.kwargs["cwd"])

    def test_failed_proof_remains_failure(self):
        result, receipt, calls = self.invoke(str(ROOT / "gnatprove"), [
            subprocess.CompletedProcess(["gnatprove", "--version"], 0, b"version"),
            subprocess.CompletedProcess(["gnatprove", *driver.ARGS], 1, b"unproved"),
        ])
        self.assertEqual(1, result)
        self.assertEqual("FAIL", receipt["status"])
        self.assertEqual(1, receipt["returncode"])
        self.assertEqual(2, len(calls))

    def test_missing_tool_does_not_execute(self):
        result, receipt, calls = self.invoke(None, [])
        self.assertEqual(1, result)
        self.assertEqual("NOT_RUN", receipt["status"])
        self.assertEqual([], calls)


@unittest.skipUnless(BINARY.is_file(), "native production probe not compiled")
class ProductionPrimitiveTests(unittest.TestCase):
    def test_exhaustive_primitive_domains(self):
        p = subprocess.run([str(BINARY)], text=True, capture_output=True,
                           timeout=30, check=False)
        self.assertEqual(0, p.returncode, p.stderr)
        self.assertEqual("", p.stderr)
        count = 3+9+54+324+12+576+36*18*18*22+8
        self.assertEqual(f"PASS QADA-103 production primitive checks: {count}",
                         p.stdout.strip())


if __name__ == "__main__":
    unittest.main()
