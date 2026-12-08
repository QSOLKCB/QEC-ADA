import importlib.util
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("qada501_verify",ROOT/"scripts/qada501_verify.py")
v=importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)

class FourStateTests(unittest.TestCase):
    def test_laws_and_overlap(self):
        t=v.laws()
        self.assertEqual(t["gf4.v1"][0][0],(4,0))
        self.assertEqual(t["gf4.v1"][1][1],(4,0))
    def test_rows(self):
        rows=list(v.expected_rows())
        self.assertEqual(len(rows),4+5+32+512+64+768+12288)
        self.assertEqual(len(set(rows)),len(rows))
    def test_phase_and_dual(self):
        self.assertEqual(v.signature("gf4.v1",(0,0,1)),v.signature("pauli.v1",(0,0,2)))
        self.assertEqual(v.signature("z4.v1",(0,0,1)),((0,0),(1,1),(2,2),(3,3)))
        self.assertEqual(v.word_result(0xAAAAAAAAAAAAAAAA,0xAAAAAAAAAAAAAAAA),(0,2**64-1))
    def test_unknown_model(self):
        with self.assertRaises(ValueError):
            v.action("mixed",(0,0,0),0)
