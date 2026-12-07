# SPDX-License-Identifier: MPL-2.0
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import qada_mine as mine
import qada_mine401 as lab


class ExcavationTests(unittest.TestCase):
    def test_original_catalogue_and_supplement(self):
        original,_,_,hashes=mine.load()
        self.assertEqual(len(original["claims"]),16)
        self.assertEqual(hashes["catalogue_sha256"],
            "7356ea7d368dc7893ae04724d1da140074e256d9071eb93da873cd1cd031d5fe")
        combined,_,entries,_=lab.combined()
        self.assertEqual(len(entries),2597)
        self.assertEqual(len(combined["claims"]),31)
        self.assertEqual(sum(len(c["sources"]) for c in combined["claims"]),84)
        self.assertEqual(combined["claims"][:16],original["claims"])

    def test_field_and_rank_witnesses(self):
        r=lab.field_controls()
        self.assertEqual(r["total_pairs"],336)
        self.assertEqual(r["transpose_witness"]["expanded_product"],
                         ((1,1,0),(1,0,1),(1,0,1)))
        self.assertEqual(r["rank_witness"]["gf2_rank"],2)
        self.assertEqual(r["rank_witness"]["real_rank"],3)

    def test_bounded_message_controls(self):
        r=lab.message_controls()
        self.assertEqual(r["binary_exclusion_cases"],7800)
        self.assertEqual(r["ternary_convolution_cases"],56354)
        self.assertEqual(r["singleton_witness"]["required"],1)
        self.assertEqual(r["zero_factor_witness"]["direct"],[3,8])

    def test_independent_boundary_controls(self):
        r=lab.boundary_controls()
        self.assertEqual(r["joint_prior"]["actual_Y"],[1,30])
        self.assertEqual(r["joint_prior"]["independent_Y"],[1,225])
        self.assertEqual(r["damped_outputs"],[2,3])
        self.assertEqual(r["logical_witness"]["logical"],"NONTRIVIAL_LOGICAL")
        self.assertEqual(r["bounded_orbit"],[0,1,0,1])


if __name__=="__main__":
    unittest.main()
