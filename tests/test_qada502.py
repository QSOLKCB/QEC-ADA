import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import qada502_verify as v

class OracleTests(unittest.TestCase):
    def test_code(self):
        words,synd,span,reps,table=v.model()
        self.assertEqual(len(span),16)
        self.assertEqual(len(table),76)
        self.assertEqual(sum(s==0 for s in synd),64)
        self.assertEqual(table[0],0)
        self.assertEqual(len(reps),16)
    def test_weight_one(self):
        words,synd,span,reps,table=v.model()
        masks=tuple(map(v.support,words))
        for a in range(1024):
            for b in range(1024):
                if (masks[a]|masks[b]).bit_count()<=1:
                    self.assertEqual(table[synd[a]+16*synd[b]],a+1024*b)
    def test_encoding(self):
        for e in range(1024):
            self.assertEqual(v.encode(v.lane_word(e)),e)
