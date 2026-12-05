# SPDX-License-Identifier: MPL-2.0
import itertools
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import phase1i_css_pauli as css
import qada104_decoder as joint
import qada104_experiment as exp


def model(n):
    # One even-weight check on both components, k=n-2.
    edges = [(1,j) for j in range(1,3)]
    return css.prepare(n,1,edges,1,edges)


class JointTests(unittest.TestCase):
    def test_small_exact_oracle(self):
        m = model(4)
        for a,b in itertools.product(range(2),repeat=2):
            result = joint.decode(m,(a,),(b,))
            pairs = [(x,z) for x,z in itertools.product(range(16),repeat=2)
                     if (x&3).bit_count()%2 == a and (z&3).bit_count()%2 == b]
            expected = min(pairs,key=lambda p:((p[0]|p[1]).bit_count(),*p))
            self.assertEqual(expected,(result["x"],result["z"]))
        r = joint.decode(m,(1,),(1,))
        self.assertEqual(1,(r["x"]|r["z"]).bit_count())

    def test_affine_and_large_joint(self):
        m = model(8)
        for a,b in itertools.product(range(2),repeat=2):
            r = joint.decode(m,(a,),(b,))
            self.assertTrue(joint.feasible(m,(a,),(b,),(r["x"],r["z"])))
            self.assertEqual(r,joint.decode(m,(a,),(b,)))
        self.assertIsNone(joint.solve((3,3),(0,1),4))

    def test_noisy_and_pair_domains(self):
        rounds,majority = exp.noisy((0,1,0),"test",800,0,"x")
        self.assertEqual(3,len(rounds))
        self.assertEqual(majority,tuple(int(sum(c)>=2) for c in zip(*rounds)))
        for t in range(20):
            tape = dict(exp.correlated("test",t,10))
            for j in range(1,10,2):
                self.assertEqual(tape.get(j),tape.get(j+1))

    @unittest.skipUnless(exp.BINARY.is_file(),"native classifier not built")
    def test_native_exhaustive_small_classification(self):
        m = model(4)
        for x,z in itertools.product(range(16),repeat=2):
            exp.native(m,x,z)
        self.assertEqual(exp.OUTCOMES[0],exp.native(m,3,0))
        self.assertEqual(exp.OUTCOMES[1],exp.native(m,4,0))
        self.assertEqual(exp.OUTCOMES[2],exp.native(m,1,0))


if __name__ == "__main__":
    unittest.main()
