# SPDX-License-Identifier: MPL-2.0
import json
from pathlib import Path
import unittest
from scripts import qada608_inquisition as audit


class InquisitionTests(unittest.TestCase):
    def test_preflight_and_negative_receipt(self):
        rows=audit.admission_controls()
        self.assertEqual(len(rows),18)
        self.assertEqual(sum(r["status"]=="LIMITATION" for r in rows),1)
        self.assertEqual(rows[-1]["historical_native_calls"],[0,7,9])
        self.assertFalse(rows[-1]["admitted"])

    def test_information_loss(self):
        rows=audit.aliases()
        self.assertEqual(len(rows),12)
        self.assertEqual([x["outcome"] for x in rows[:2]],["CORRECTED","LOGICAL_FAILURE"])

    def test_finite_obligations(self):
        result=audit.finite_obligations()
        self.assertEqual(result["digit_roundtrips"],256)
        self.assertEqual(result["route_projections"],768)
        self.assertEqual(result["formal_proof"],"NOT_RUN")

    def test_preserved_owner(self):
        owner=json.loads((audit.ROOT/"fixtures/qada607_owner_qualification.json").read_text())
        self.assertEqual(owner["pr_ci"]["passed"],24)
        self.assertEqual(owner["tests"]["exact_replay"],"PASS")
        self.assertFalse(owner["supervisor"]["execution_authority"])
        self.assertEqual(owner["supervisor"]["independent_votes"],0)


if __name__=="__main__":
    unittest.main()
