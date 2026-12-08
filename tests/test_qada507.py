import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import qada507_verify as v

class AdaptiveTests(unittest.TestCase):
    def test_exact_mass(self):
        for p in range(2):
            self.assertEqual(sum(v.static(p)),sum(v.prior(p,l) for l in range(16))**5)
    def test_pool(self):
        cls,_,_,base,_=v.model()
        for s in (0,1,17,255):
            r=v.bp_osd(s,0)
            self.assertLessEqual(len(r["patterns"]),12)
            self.assertTrue(all(cls(e)//16==s for e in r["patterns"]))
            if s in base:self.assertIn(base[s],r["patterns"])
    def test_temporal(self):
        for p in range(4):
            a=v.temporal(p,0,0,False)
            self.assertEqual(sum(a),sum(w for _,w in v.transition(p))**3)
    def test_tie_and_syndrome(self):
        self.assertIsNone(v.choose([1]*4096,0))
        self.assertIsNone(v.choose([0]*4096,0))
        with self.assertRaises(ValueError):v.choose([1]*4096,0,[16])
    def test_logical(self):
        self.assertEqual(v.classify(31,0),"logical_failure")
        self.assertEqual(v.classify(0,0),"corrected")
        self.assertEqual(v.classify(0,None),"refused")
