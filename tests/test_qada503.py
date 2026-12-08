import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import qada503_verify as n

class NexusTests(unittest.TestCase):
    def test_graph(self):
        v,e,t,c,o=n.graph()
        self.assertEqual((len(v),len(e),len(t)),(12,24,8))
        for color in range(4):
            self.assertEqual(sorted(x for i,p in enumerate(e) if c[i]==color for x in p),list(range(12)))
    def test_reversal(self):
        for seed in (0,1,0xffffffff,0x4e455853):
            for cells in (2,4,6):
                rows=n.trace(cells,17,seed,0,3)
                self.assertEqual(rows[-1],rows[0])
    def test_projection(self):
        a=[0]*24
        b=a.copy()
        b[0]=2
        b[12]=3
        self.assertEqual(n.projected(a,b),(14,0,0,0,0))
        self.assertEqual(n.pattern((14,0,0,0,0)),1|32|32768)
    def test_control_plan(self):
        self.assertEqual({n.plan(0x4e455853,r)[0] for r in range(64)},{0,1,2,3})
