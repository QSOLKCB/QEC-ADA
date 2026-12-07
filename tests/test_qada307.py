# SPDX-License-Identifier: MPL-2.0
from fractions import Fraction
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import qada307_qualify as lab


class QualificationTests(unittest.TestCase):
    def test_frozen_protocol_and_complete_holdout(self):
        lab.protocol()
        cases=lab.fresh_cases()
        self.assertEqual(len(cases),1200)
        self.assertEqual(len({c["id"] for c in cases}),1200)
        old=lab.adaptive.fresh_cases()
        snapshots={c["snapshot"] for c in cases}
        self.assertEqual(len(snapshots),1200)
        self.assertFalse(snapshots&{c["snapshot"] for c in old})
        # Independently recreate the earlier QADA-206 input identities without
        # running its entire expensive projection corpus.
        earlier=set()
        for cls in lab.legacy.CLASSES:
            for index in range(100):
                seed=f"qada206-integrated-v1:{cls}:{index}"
                raw=bytes.fromhex(lab.sha((seed+":0").encode())+
                                  lab.sha((seed+":1").encode()))
                earlier.add("".join(str(v%3) for v in raw[:36]))
        self.assertFalse(snapshots&earlier)
        for cls in lab.legacy.CLASSES:
            for group in lab.GROUPS:
                rows=[c for c in cases if c["class"]==cls and c["group"]==group]
                self.assertEqual(len(rows),10)
        self.assertEqual(sum(c["eligible"] for c in cases),800)
        self.assertEqual(lab.detection_summary(cases)["refused"],400)

    def test_independent_attempt_oracle_rejects_mutation(self):
        case={"observed":"1"+"0"*63,"expected":"0"*64,"eligible":True}
        order=lab.adaptive.CANONICAL_IDS
        result=lab.adaptive.search(case["observed"],case["expected"],True,order,"0"*64)
        self.assertEqual(lab.independent_attempts(case,order,result,"0"*64),result)
        result["checks"][0]["accepted"]=True
        with self.assertRaisesRegex(ValueError,"independent candidate"):
            lab.independent_attempts(case,order,result,"0"*64)

    def test_archive_adversarial_controls(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory=Path(tmp)
            bind=lab.archive.binding()
            paths,controls=lab.archive_controls(directory,bind,lab.archive.history_records())
            self.assertEqual(controls["forged_replay"],"REFUSED")
            self.assertEqual(controls["stale"],"REFUSED")
            self.assertEqual(controls["stale_source"],"REFUSED")
            self.assertEqual(controls["corrupt"],"REFUSED")
            self.assertEqual(controls["missing"],"REFUSED")
            self.assertEqual(controls["forced_hash_alias"],"EXACT_BYTES_DISTINGUISHED")
            self.assertEqual(lab.archive.lookup(paths["ambiguous"],bind,
                             lab.historical_tape())["result"]["status"],"AMBIGUOUS")
            self.assertFalse((directory/"missing.db").exists())

    def test_untrusted_history_modes_cannot_bypass_gate(self):
        for group in ("stale","corrupt","missing","poisoned"):
            case={"group":group,"observation":"01"*6}
            hint=lab.history_for(case,None,None)
            order=lab.adaptive.ordering("history",case["observation"],"0"*6,
                                       hint,None,None,None)
            self.assertEqual(set(order),set(lab.adaptive.CANONICAL_IDS))
            self.assertEqual(lab.adaptive.search("0"*64,"0"*64,False,order,None)["status"],
                             "REFUSED")

    def test_paired_uncertainty_exact_constant_reduction(self):
        counts={c:{"fixed":100,"raw":75} for c in lab.legacy.CLASSES}
        result=lab.paired_bootstrap(counts)
        for key in ("observed","lower_95","upper_95"):
            self.assertEqual(Fraction(*result[key]),Fraction(1,4))
        counts={c:{"fixed":100,"raw":120} for c in lab.legacy.CLASSES}
        self.assertEqual(Fraction(*lab.paired_bootstrap(counts)["lower_95"]),Fraction(-1,5))

    def test_amortized_cost_projection(self):
        observations={"archive_control_ns":100,"prepare_and_audit_ns":100,
                      "archive_reference_ns":100,"oracle_and_legacy_ns":10,
                      "independent_search_ns":10,"native_differential_ns":10,
                      "policy_pass_ns":{p:[4,4,4,4] for p in lab.POLICIES}}
        for report in lab.amortized_costs(observations).values():
            self.assertEqual(report,{"1":334,"10":64,"100":37})

    def test_detection_counts_independent(self):
        rows=lab.fresh_cases()
        report=lab.detection_summary(rows)
        faulty=[c for c in rows if c["observed"]!=c["expected"]]
        self.assertEqual(report["output_faults"],len(faulty))
        for key,index in (("scalar",0),("combined",1),("quadratic",2)):
            self.assertEqual(report[key+"_detected"],sum(c["full_reference"][index]=="1"
                                                        for c in faulty))
            self.assertEqual(report[key+"_missed"],sum(c["full_reference"][index]=="0"
                                                      for c in faulty))
            self.assertEqual(report[key+"_false_flag"],sum(
                c["full_reference"][index]=="1" and c["observed"]==c["expected"] for c in rows))

    @unittest.skipUnless(lab.adaptive.BINARY.is_file() and lab.legacy.BINARY.is_file(),
                         "native adaptive and resilient CLIs not built")
    def test_full_native_qualification(self):
        result,observations=lab.analyze(True)
        self.assertTrue(result["native_executed"])
        self.assertEqual(result["qualification"]["correctness"],"PASS")
        self.assertEqual(result["authority"],"NONE")
        self.assertEqual(result["qualification"]["production_promotion"],"DEFERRED")
        self.assertEqual(set(result["summary"]),set(lab.POLICIES))
        self.assertEqual(result["native_checks"],sum(
            v["candidate_checks"] for v in result["summary"].values()))
        for policy,m in result["summary"].items():
            self.assertEqual((m["cases"],m["accepted"],m["refused"],m["wrong_accepted"]),
                             (1200,800,400,0))
            self.assertEqual(len(observations["policy_pass_ns"][policy]),4)
            self.assertEqual(sum(result["group_summary"][g][policy]["cases"]
                                 for g in lab.GROUPS),1200)

    def test_receipt_semantic_tamper_and_no_overwrite(self):
        # Isolate the publication/replay contract; full native receipt
        # create and verify are separately mandatory in CI.
        snapshot=lab.source_snapshot()
        result={"qualification":{"correctness":"PASS"}}
        timings={"archive_control_ns":100,"prepare_and_audit_ns":100,
                 "archive_reference_ns":100,"oracle_and_legacy_ns":10,
                 "independent_search_ns":10,"native_differential_ns":10,
                 "policy_pass_ns":{p:[4,4,4,4] for p in lab.POLICIES}}
        timings["amortized_ns"]=lab.amortized_costs(timings)
        body={"schema":"qada307-v1","result":result,"result_sha256":lab.sha(lab.canonical(result)),
              "observations_ns":timings}
        with tempfile.TemporaryDirectory() as tmp,patch.object(lab,"experiment",return_value=body):
            path=Path(tmp)/"receipt.json"
            digest=lab.create(path)
            raw=path.read_bytes()
            self.assertEqual(lab.verify(path),digest)
            with self.assertRaises(FileExistsError):
                lab.create(path)
            self.assertEqual(path.read_bytes(),raw)
            record=json.loads(raw)
            self.assertEqual(record["provenance"]["commit"],snapshot["commit"])
            invalid=json.loads(raw)
            invalid["observations_ns"]["amortized_ns"]["fixed"]["1"]+=1
            path.write_bytes(lab.canonical(invalid))
            with self.assertRaisesRegex(ValueError,"inconsistent historical amortization"):
                lab.verify(path)
            record["result"]["qualification"]["correctness"]="FORGED"
            record["result_sha256"]=lab.sha(lab.canonical(record["result"]))
            path.write_bytes(lab.canonical(record))
            with self.assertRaisesRegex(ValueError,"semantic replay"):
                lab.verify(path)


if __name__=="__main__":
    unittest.main()
