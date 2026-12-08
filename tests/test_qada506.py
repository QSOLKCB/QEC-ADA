import copy
import json
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import qada506_verify as v

class InformationTests(unittest.TestCase):
    def test_kernel_and_cosets(self):
        self.assertEqual(v.inspect(0,255,0),(4096,16,0,1))
        self.assertEqual(v.inspect(1,255,0),(1,1,0,5))
        self.assertEqual(v.inspect(2,255,0),(256,1,0,5))
        self.assertEqual(v.inspect(3,255,0),(1,1,31,4))
        _,_,_,synd,_=v.universe()
        self.assertEqual(v.inspect(4,255,synd[2]+16*synd[1]),(1,1,1026,3))
    def test_intersections(self):
        self.assertEqual(v.intersect(0,15,1,15,2),(0,0,-1,0))
        self.assertEqual(v.intersect(0,15,0,240,0),v.inspect(0,255,0))
        with self.assertRaises(ValueError): v.inspect(0,0,1)
        with self.assertRaises(ValueError): v.inspect(True,255,0)
    def test_finite(self):
        r=v.finite_witnesses()
        self.assertEqual(r["hartley_support_checks"],3840)
        self.assertEqual(len(r["selector_checks"]),60)
        self.assertEqual(r["same_fine_permutation"]["delta_a_bits"],1)
        self.assertEqual(r["same_fine_permutation"]["delta_b_bits"],-1)
    def test_harmonic(self):
        r=v.harmonic_witnesses()
        self.assertEqual(r["collision_pairs"],24)
        self.assertEqual(len(r["predecessor_substitutions"]),6)
    def test_replay(self):
        r=v.report()
        v.verify(json.loads(json.dumps(r)))
        f=copy.deepcopy(r)
        f["fibre_rows"][0]=list(f["fibre_rows"][0])
        f["fibre_rows"][0][-1]=5
        f["sha256"]=v.seal.sha({k:x for k,x in f.items() if k!="sha256"})
        with self.assertRaises(ValueError): v.verify(f)
