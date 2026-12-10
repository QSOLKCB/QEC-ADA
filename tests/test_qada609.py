# SPDX-License-Identifier: MPL-2.0
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

from dec import glass_box as g
from dec import observatory as obs
from dec import revolution as guard
from dec import supervisor as sup
from routing import switchboard as sw
from scripts import qada608_inquisition as prior
from scripts import qada609_release as release


class RevolutionTests(unittest.TestCase):
    def test_receipt_preflight(self):
        native=prior.fixture_native()
        with patch.object(g,"execute",side_effect=prior.fixture_execute) as call:
            a=obs.capture(p:=prior.regular(1,(0,),"A"),sw.simulate(p),native)
            b=obs.capture(p:=prior.regular(2,(7,9),"B"),sw.simulate(p),native)
            future=prior.regular(3,(101,),"A")
            variants=[b"{}\n",b.receipt+b" ",a.receipt]
            for key in ("logical_outcome","correction"):
                bad=json.loads(b.receipt)
                nested=bad["rows"][0]["glass"]
                nested["result"][key]="CORRECTED" if key=="logical_outcome" else 999
                nested.pop("receipt_sha256")
                nested["receipt_sha256"]=g.digest(g.canonical(nested))
                variants.append(prior.rehash(bad))
            for raw in variants:
                call.reset_mock()
                with self.assertRaises(ValueError):
                    guard.supervise((a,obs.Source(b.plan,b.wire,raw)),native,future)
                call.assert_not_called()
            call.reset_mock()
            result=guard.supervise((a,b),native,future)
            self.assertEqual([x.args[0].syndrome for x in call.call_args_list],[0,7,9])
            self.assertFalse(result["execution_authority"])
            self.assertTrue(guard.verify((a,b),native,future,g.canonical(result)))

    def test_failure_claim_requires_replay(self):
        native=prior.fixture_native()
        with patch.object(g,"execute",side_effect=g.NativeFailure("fixture")):
            p=prior.regular(1,(7,),"A")
            source=obs.capture(p,sw.simulate(p),native)
            result=guard.supervise((source,),native)
            self.assertEqual(result["guard"]["status"],"BLOCKED_NATIVE_FAILURE")
        with patch.object(g,"execute",side_effect=prior.fixture_execute) as call:
            with self.assertRaises(ValueError):
                guard.supervise((source,),native)
            self.assertEqual(call.call_count,1)

    def test_reservation_subset(self):
        for rows,lost in (([(0,2,"B",0),(0,1,"A",7)],[2]),
                          ([(0,2,"B",0),(2,2,"A",7)],[])):
            future=prior.plan(3,rows)
            proposal=sup._proposal(sup.State("REVIEW",2,0),future,sw.decode_plan(future))
            result=guard.guard_proposal(future,proposal)
            self.assertEqual(result["lost_reservations"],lost)
            self.assertEqual(result["status"],"WITHHELD_RESERVATION_LOSS" if lost else "REVIEW_REQUIRED")
            self.assertEqual(result["recommendation"] is None,bool(lost))

    def test_matched_lag_output(self):
        for stream in ((),(0,), (None,)*20, (0,None,1,0)*15,release.lag_workload()):
            self.assertEqual(release.shared_lag(stream),release.separate_lag(stream))

    def test_timing_summary(self):
        rows=[{"mode":m,"wall_ns":i+1} for i in range(6) for m in ("a","b")]
        self.assertEqual(release.summary(rows,("a","b")),{"a":{"p50_twice_ns":7,"p95_ns":6},
                                                          "b":{"p50_twice_ns":7,"p95_ns":6}})

    def test_owner_failure_preserved(self):
        owner=json.loads((release.ROOT/"fixtures/qada608_owner_qualification.json").read_text())
        self.assertEqual(owner["proof"]["status"],"FAIL")
        self.assertEqual(owner["malformed_receipt"]["historical_native_calls"],[0,7,9])


if __name__=="__main__":
    unittest.main()
