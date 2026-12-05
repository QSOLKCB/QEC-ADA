# SPDX-License-Identifier: MPL-2.0
"""Executed domain tests, not formal proof."""
import os
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
BINARY = ROOT / "build/bin" / ("qec_proof_probe.exe" if os.name == "nt"
                              else "qec_proof_probe")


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
