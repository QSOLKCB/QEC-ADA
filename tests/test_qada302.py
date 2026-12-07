# SPDX-License-Identifier: MPL-2.0
import itertools
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import qada302_dirac_bridge as lab


def gf81_reference(a,b):
    # Independent shift-and-reduce implementation; no convolution.
    def add(x,y):
        return sum(((x//3**i+y//3**i)%3)*3**i for i in range(4))
    result = 0
    for i in range(4):
        for _ in range(b//3**i%3):
            result = add(result,a)
        high, low = divmod(a,27)
        a = add(3*low,(0,7,5)[high])
    return result


class DiracBridgeTests(unittest.TestCase):
    def test_gf3_exhaustive_vector_oracle(self):
        def add(x,y,sign=1):
            return tuple((a+sign*b)%3 for a,b in zip(x,y))
        def project(x,j,sign):
            return tuple(2*v%3 for v in add(x,j(x),sign))
        js = {
            "left_swap": lambda x: (x[1],x[0],x[3],x[2],x[5],x[4]),
            "kernel_sign": lambda x: (*x[:2], *((-v)%3 for v in x[2:])),
            "right_swap": lambda x: (x[1],x[0],-x[3]%3,-x[2]%3,-x[5]%3,-x[4]%3),
            "oblique": lambda x: ((x[0]+x[1])%3,-x[1]%3,*x[2:]),
        }
        def swap(x):
            return (x[2],x[3],x[0],x[1],x[5],x[4])
        ls = {"identity": lambda x:x, "bridge_swap": swap,
              "one_way": lambda x:(x[2],x[3],0,0,0,0),
              "non_scalar_square": lambda x:(x[0],0,x[2],0,2*x[4]%3,0),
              "mixed": lambda x:add(x,swap(x))}
        for mn,j in js.items():
            c,a = lab.comp.projectors(lab.comp.models()[mn])
            for ln,l in ls.items():
                d,k,ds,base = lab.compression(c,a,lab.operators()[ln])
                def p(x): return project(x,j,-1)
                def q(x): return project(x,j,1)
                for x in itertools.product(range(3),repeat=6):
                    expected_d = p(l(p(x)))
                    expected_k = p(l(q(l(p(x)))))
                    expected_base = p(l(l(p(x))))
                    expected_square = p(l(p(l(p(x)))))
                    self.assertEqual(lab.comp.mv(d,x),expected_d)
                    self.assertEqual(lab.comp.mv(k,x),expected_k)
                    self.assertEqual(lab.comp.mv(base,x),expected_base)
                    self.assertEqual(lab.comp.mv(ds,x),expected_square)
                    self.assertEqual(expected_square,add(expected_base,expected_k,-1))

    def test_controls_and_observation_partitions(self):
        cases = lab.analyze_gf3()["cases"]
        self.assertEqual(len(cases),20)
        bridge = cases["kernel_sign:bridge_swap"]
        self.assertEqual(bridge["maps"]["K"]["rank"],2)
        self.assertEqual(bridge["maps"]["D"]["rank"],2)
        self.assertEqual(bridge["maps"]["D_and_K"]["rank"],4)
        self.assertEqual(bridge["scalar_L_squared"],1)
        self.assertIsNotNone(bridge["omit_K_witness"])
        one = cases["kernel_sign:one_way"]
        self.assertFalse(one["commutes_with_J"])
        self.assertEqual(one["rank_CLA"],2)
        self.assertEqual(one["rank_ALC"],0)
        self.assertEqual(one["maps"]["K"]["rank"],0)
        self.assertIsNone(one["omit_K_witness"])
        self.assertIsNone(cases["kernel_sign:non_scalar_square"]["scalar_L_squared"])
        for case in cases.values():
            self.assertEqual(case["maps"]["A"]["rank"],
                             case["maps"]["A_and_D_and_K"]["rank"])

    def test_gf81_all_products_and_coefficient_pairs(self):
        for u,v in itertools.product(range(81),repeat=2):
            self.assertEqual(lab.field_mul(u,v),gf81_reference(u,v))
            _,d,k,square,baseline = lab.extension_operators(u,v)
            u2,v2 = gf81_reference(u,u),gf81_reference(v,v)
            self.assertEqual(d,((0,0),(0,u)))
            self.assertEqual(k,((0,0),(0,v2)))
            self.assertEqual(square,((0,0),(0,u2)))
            expected = sum(((u2//3**i+v2//3**i)%3)*3**i for i in range(4))
            self.assertEqual(baseline,((0,0),(0,expected)))

    def test_gf81_observations_and_invalid_parameters(self):
        result = lab.analyze_gf81()
        self.assertEqual(result["coefficient_sweep"],
                         {"cases":6561,"nonzero_K":6480,"nonzero_D":6480,
                          "omit_K_fails":6480})
        self.assertEqual(result["states"],6561)
        for key in ("A","D","K","D_and_K","A_and_D_and_K"):
            self.assertEqual(result["maps"][key]["classes"],81)
        self.assertEqual(result["maps"]["A_plus_separate_AL"]["classes"],6561)
        for pair in ((True,0),(-1,0),(81,0),(0,81)):
            with self.assertRaises(ValueError):
                lab.extension_operators(*pair)

    def test_receipt_replay_and_tamper(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/"receipt.json"
            digest = lab.create(path)
            raw = path.read_bytes()
            self.assertEqual(lab.verify(path),digest)
            with self.assertRaises(FileExistsError):
                lab.create(path)
            self.assertEqual(path.read_bytes(),raw)
            record = json.loads(raw)
            self.assertEqual(record["provenance"]["commit"],lab.git_id("HEAD"))
            record["result"]["gf81"]["coefficient_sweep"]["nonzero_K"] = 0
            record["result_sha256"] = lab.sha(lab.canonical(record["result"]))
            path.write_bytes(lab.canonical(record))
            with self.assertRaises(ValueError):
                lab.verify(path)


if __name__ == "__main__":
    unittest.main()
