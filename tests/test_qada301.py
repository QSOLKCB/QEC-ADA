# SPDX-License-Identifier: MPL-2.0
import itertools
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import qada301_compensator as lab


class CompensatorTests(unittest.TestCase):
    def test_exhaustive_independent_coordinate_oracle(self):
        projections = {name: lab.projectors(j) for name, j in lab.models().items()}
        for x in itertools.product(range(3), repeat=6):
            u, v, w, z, s, t = x
            p, q, r = (2*(u+v)) % 3, (2*(w+z)) % 3, (2*(s+t)) % 3
            expected = {
                "left_swap": (p, p, q, q, r, r),
                "kernel_sign": (u, v, 0, 0, 0, 0),
                "right_swap": (p, p, (w-q)%3, (z-q)%3, (s-r)%3, (t-r)%3),
                "oblique": ((u+2*v)%3, 0, w, z, s, t),
            }
            for name, (c, a) in projections.items():
                self.assertEqual(lab.mv(c, x), expected[name])
                self.assertEqual(lab.mv(a, x),
                                 tuple((i-j)%3 for i,j in zip(x, expected[name])))

    def test_reject_invalid_involution(self):
        for j in ([], [[0]*6]*6, [[True]*6]*6, [[3]*6]*6):
            with self.assertRaises(ValueError):
                lab.projectors(j)
        for x in ([0]*5, [0]*5+[True], [0]*5+[3], "000000"):
            with self.assertRaises(ValueError):
                lab.vector(x)

    def test_rank_collision_and_oblique_controls(self):
        result = lab.analyze()
        self.assertEqual(result["states"], 729)
        self.assertEqual(result["family_order"], 4)
        expected_ranks = {"left_swap": (3, 3, 6), "kernel_sign": (2, 4, 3),
                          "right_swap": (3, 3, 6), "oblique": (5, 1, 4)}
        for name, (c_rank, a_rank, measured_rank) in expected_ranks.items():
            report = result["models"][name]
            maps = report["maps"]
            for key, r in (("C", c_rank), ("A", a_rank), ("raw_full", 6),
                           ("both_full", 6), ("raw_partial", 3),
                           ("recoded_partial", 3),
                           ("independently_observed_sectors", measured_rank)):
                self.assertEqual(maps[key]["rank"], r)
                self.assertEqual(maps[key]["classes"], 3**r)
                self.assertEqual(maps[key]["fiber_sizes"], {3**(6-r): 3**r})
            self.assertTrue(report["full_partition_preserved"])
            self.assertTrue(report["recoded_partition_preserved"])
            self.assertEqual(report["nonorthogonal_witness"] is not None,
                             name == "oblique")
            self.assertEqual(report["partial_observation_split_witness"] is not None,
                             name != "kernel_sign")
        self.assertEqual(result["pairwise_C_agreement_counts"],
                         {"left_swap:kernel_sign": 27,
                          "left_swap:right_swap": 9,
                          "kernel_sign:right_swap": 27})

    def test_receipt_replay_and_rehashed_result_tamper(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/"receipt.json"
            digest = lab.create(path)
            original = path.read_bytes()
            self.assertEqual(lab.verify(path), digest)
            self.assertEqual(lab.receipt(), original)
            with self.assertRaises(FileExistsError):
                lab.create(path)
            self.assertEqual(path.read_bytes(), original)
            record = json.loads(original)
            self.assertEqual(record["provenance"]["commit"], lab.git_id("HEAD"))
            self.assertEqual(record["provenance"]["tree"], lab.git_id("HEAD^{tree}"))
            self.assertEqual(record["donor_reference"]["schema"], "qada301-source-v1")
            record["result"]["models"]["left_swap"]["maps"]["C"]["rank"] = 6
            record["result_sha256"] = lab.sha(lab.canonical(record["result"]))
            path.write_bytes(lab.canonical(record))
            with self.assertRaises(ValueError):
                lab.verify(path)


if __name__ == "__main__":
    unittest.main()
