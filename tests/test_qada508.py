import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import qada508_verify as v

class InquisitionTests(unittest.TestCase):
    def test_circuits(self):
        r=v.circuit_audit()
        self.assertEqual(len(r["circuits"]),5)
        self.assertEqual(r["qir_gates"],45)
        self.assertTrue(all(x["status"]=="KILLED" for x in r["mutations"]))
    def test_algebra(self):
        _,m=v.algebra_audit()
        self.assertEqual(len(m),5)
    def test_logical_and_channel(self):
        self.assertEqual(len(v.logical_audit()),5)
    def test_receipt(self):
        self.assertEqual(len(v.receipt_audit()),5)
    def test_mutant_survival_fails(self):
        with self.assertRaises(RuntimeError):v.reject("no-op",lambda:None)
    def test_provider_archive(self):
        r=v.archive.archive()
        self.assertEqual((r["completed_jobs"],r["failed_jobs"],r["counts_records"],r["missing_counts"]),(13,4,1,12))
