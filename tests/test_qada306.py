# SPDX-License-Identifier: MPL-2.0
import itertools
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import qada306_adaptive as lab


class AdaptiveTests(unittest.TestCase):
    def test_sparse_mask_against_independent_scalar(self):
        for observed in ("0"*64,"1"*64,"2"*64,"012"*21+"0"):
            for name,mask in lab.MASKS.items():
                expected=list(observed)
                for i,d in mask:
                    expected[i]=str((int(expected[i])+3-d)%3)
                self.assertEqual(lab.prepared_repair(observed,name),"".join(expected))
                self.assertEqual(lab.scalar_repair(observed,lab.DELTAS[name]),"".join(expected))

    def test_full_gate_every_single_coordinate_and_guard(self):
        expected="012"*21+"0"
        self.assertTrue(lab.exact_gate(expected,expected,True))
        self.assertFalse(lab.exact_gate(expected,expected,False))
        for i in range(64):
            for delta in (1,2):
                bad=expected[:i]+str((int(expected[i])+delta)%3)+expected[i+1:]
                self.assertFalse(lab.exact_gate(bad,expected,True))
                self.assertFalse(lab.exact_gate(bad,expected,False))

    def test_ordering_cannot_authorize_or_omit_candidates(self):
        expected="0"*64
        observed=lab.add_mask(expected,lab.MASKS["quadratic_kernel"])
        for order in itertools.permutations(lab.CANONICAL_IDS):
            result=lab.search(observed,expected,True,order,expected)
            self.assertEqual(result["payload"],expected)
            self.assertEqual(result["selected"],"quadratic_kernel")
            self.assertEqual(lab.search(observed,expected,False,order,None)["status"],"REFUSED")
        with self.assertRaises(ValueError):
            lab.search(observed,expected,True,["none"]*5,expected)
        with self.assertRaises(ValueError):
            lab.search(observed,expected,False,lab.CANONICAL_IDS,expected)

    def test_structural_features_independent_coordinate_oracle(self):
        for x in itertools.product(range(3),repeat=6):
            p,q,r=(2*(x[0]+x[1])%3,2*(x[2]+x[3])%3,2*(x[4]+x[5])%3)
            c=(p,p,q,q,r,r)
            a=tuple((i-j)%3 for i,j in zip(x,c))
            # The pair swap commutes with the left-swap involution, so K=0.
            d=(a[2],a[3],a[0],a[1],a[5],a[4])
            self.assertEqual(lab.features("".join(map(str,x))),c+a+d+(0,)*6)

    def test_fresh_cases_and_full_reference(self):
        cases=lab.fresh_cases()
        self.assertEqual(len(cases),120)
        self.assertEqual(len({r["id"] for r in cases}),120)
        for case in cases:
            self.assertEqual(case["expected"],lab.legacy.oracle(case["snapshot"]))
            self.assertEqual(case["eligible"],case["class"] not in
                             ("persistent","checkpoint","blocked","guard"))
            if case["eligible"]:
                self.assertEqual(case["full_reference"].split()[2],case["expected"])

    def test_matched_policies_reference_mode(self):
        result,_=lab.analyze(False)
        self.assertFalse(result["native_executed"])
        self.assertIsNone(result["binary_sha256"])
        self.assertEqual(result["native_checks"],0)
        for policy,items in result["policies"].items():
            summary=result["summary"][policy]
            self.assertEqual(summary["accepted"],80)
            self.assertEqual(summary["refused"],40)
            self.assertEqual(summary["wrong_accepted"],0)
            self.assertEqual(summary["candidate_checks"],
                             sum(len(item["result"]["checks"]) for item in items))
            for case,item in zip(result["cases"],items):
                self.assertEqual(set(item["order"]),set(lab.CANONICAL_IDS))
                self.assertEqual(item["result"]["payload"],
                                 case["expected"] if case["eligible"] else None)
        self.assertEqual(result["continuous"]["hypothesis_status"],"EXPERIMENTAL")

    def test_native_rejects_invalid_prelaunch(self):
        with patch.object(lab.subprocess,"run") as run:
            for rows in (["bad"],["2"+"0"*192],["1"+"0"*191+"3"]):
                with self.assertRaises(ValueError):
                    lab.native_checks(rows)
            run.assert_not_called()

    @unittest.skipUnless(lab.BINARY.is_file(),"native adaptive CLI not built")
    def test_native_all_trits_and_full_gate(self):
        rows=[]
        expected=[]
        for x,d,flag in itertools.product("012","012","01"):
            observed=x*64
            delta=d*64
            candidate=str((int(x)-int(d))%3)*64
            rows.append(flag+candidate+observed+delta)
            expected.append(flag+candidate)
            for i in range(64):
                wrong=candidate[:i]+str((int(candidate[i])+1)%3)+candidate[i+1:]
                rows.append(flag+wrong+observed+delta)
                expected.append("0"+candidate)
        self.assertEqual(lab.native_checks(rows),expected)
        with self.assertRaises(subprocess.CalledProcessError):
            subprocess.run([str(lab.BINARY)],input=b"bad\n",check=True,capture_output=True)

    @unittest.skipUnless(lab.BINARY.is_file() and lab.legacy.BINARY.is_file(),
                         "native adaptive/resilient CLIs not built")
    def test_native_full_replay_and_tamper(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"receipt.json"
            digest=lab.create(path)
            raw=path.read_bytes()
            self.assertEqual(lab.verify(path),digest)
            record=json.loads(raw)
            self.assertTrue(record["result"]["native_executed"])
            self.assertGreater(record["result"]["native_checks"],0)
            record["result"]["summary"]["hmm"]["wrong_accepted"]=1
            record["result_sha256"]=lab.sha(lab.canonical(record["result"]))
            path.write_bytes(lab.canonical(record))
            with self.assertRaisesRegex(ValueError,"semantic replay"):
                lab.verify(path)


if __name__=="__main__":
    unittest.main()
