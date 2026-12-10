# SPDX-License-Identifier: MPL-2.0
import unittest
from scripts import qada610_dossier as d


class DossierTests(unittest.TestCase):
    def test_proof_chronology(self):
        result=d.proof_evidence()
        self.assertEqual(result["status"],"OWNER_PROOF_RECEIPTS_BYTE_MATCH")
        self.assertEqual(result["fresh_lean_execution"],"NOT_RUN")
        self.assertEqual(result["refinement"],"NOT_ESTABLISHED")

    def test_docs_and_banner(self):
        self.assertGreater(d.docs_check()["relative_links_checked"],10)

    def test_scope_rejects_protected_changes(self):
        baseline={name:("100644","old") for name in d.DOCS|d.WORKFLOWS|{"dec/glass_box.py"}}
        current={**baseline,**{name:("100644","new") for name in d.ADDED}}
        current["README.md"]=("100644","new")
        d.check_scope(baseline,current)
        for mutant in ({**current,"dec/glass_box.py":("100644","changed")},
                       {**current,"dec/glass_box.py":("100755","old")},
                       {**current,"unexpected.py":("100644","new")}):
            with self.assertRaises(ValueError):
                d.check_scope(baseline,mutant)
        missing=dict(current)
        missing.pop("dec/glass_box.py")
        with self.assertRaises(ValueError):
            d.check_scope(baseline,missing)

    def test_workflow_anchor(self):
        raw=b"          persist-credentials: false\n          fetch-depth: 0\nname: qada609-${{ github.sha }}\n"
        actual=d.frozen_workflow(raw,"609")
        self.assertIn(("ref: "+d.BASE).encode(),actual)
        self.assertIn(b"qada609-frozen-0273f5e-trigger-",actual)
        with self.assertRaises(ValueError):
            d.frozen_workflow(raw+raw,"609")


if __name__ == "__main__":
    unittest.main()
