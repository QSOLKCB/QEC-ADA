# SPDX-License-Identifier: MPL-2.0
from pathlib import Path
import subprocess
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/"scripts"))
from dec import bp,joint
import qada_opt001 as lab
import qada_opt_driver as driver
import qada_opt_workers as workers

BIN=ROOT/"build/bin"
NATIVE=all((BIN/f"qec_{engine}_{suffix}").is_file()
           for engine in ("bp","joint") for suffix in ("cli","batch"))


class ToolchainTests(unittest.TestCase):
    def test_protocol_and_generated_workers(self):
        self.assertEqual(lab.protocol()["bun"],"1.4.5")
        workers.verify()
        self.assertEqual(len(lab.protocol()["groups"]),6)

    def test_driver_validation(self):
        g={"engine":"bp","args":["2","1","1","1","native"],"payloads":["1\n0\n0006\n"]}
        self.assertEqual(driver.validate([g]),[g])
        for update in ({"engine":"/bin/sh"},{"args":["2","1","1","33","native"]},
                       {"payloads":["1\n0\n0106\n"]},{"payloads":g["payloads"]*65}):
            with self.assertRaises(ValueError):
                driver.validate([{**g,**update}])

    def test_receipt_byte_gate(self):
        record={"parse_ns":1,"dispatch_ns":2,"encode_ns":3,"launches":2,"outputs":["A\n","B\n"]}
        self.assertEqual(lab.verify_trial(record,["A\n","B\n"],2),
                         lab.sha(lab.canonical(record["outputs"])))
        for update in ({"outputs":["B\n","A\n"]},{"outputs":["A\n","B\nextra"]},
                       {"launches":1},{"parse_ns":True}):
            with self.assertRaises(ValueError):
                lab.verify_trial({**record,**update},["A\n","B\n"],2)

    def test_descriptive_median_consistency(self):
        data={"trials":{"A":{"0":{"outer_ns":5,"dispatch_ns":2,"peak_rss_kib":9}}},
              "median_outer_ns":{"A":5},"median_dispatch_ns":{"A":2}}
        lab.validate_observations(data,data)
        with self.assertRaisesRegex(ValueError,"median"):
            lab.validate_observations({**data,"median_outer_ns":{"A":6}},data)

    @unittest.skipUnless(NATIVE,"native toolchain not built")
    def test_batch_state_and_full_trace_parity(self):
        # Conflicting split checks exercise reuse, then a different syndrome
        # and different priors, then exact repetition of first frame.
        split=(bp.Request(2,((1,),(1,)),(0,1),((0,6),),4),
               bp.Request(2,((1,),(1,)),(1,1),((0,3),),4))
        joint_reqs=(joint.Request(3,((1,),(3,)),(1,2),((0,6,6,6,6,6,6,6,6),),3),
                    joint.Request(3,((0,),(3,)),(0,1),((0,2,3,4,5,6,7,8,9),),3))
        groups=[]
        expected=[]
        for mode in ("native","reuse"):
            reqs=(*split,split[0])
            groups.append({"engine":"bp","args":["2","1","2","4",mode],
                           "payloads":[bp.encode(r) for r in reqs]})
            expected.append("".join(lab.split_expected(r,bp.reference(r),mode) for r in reqs))
        reqs=(*joint_reqs,joint_reqs[0])
        groups.append({"engine":"joint","args":["3","1","2","3"],
                       "payloads":[lab.joint_payload(r) for r in reqs]})
        expected.append("".join(lab.joint_expected(r,joint.reference(r)) for r in reqs))
        for mode,count in (("A",9),("C",3)):
            actual,launches=driver.dispatch(groups,mode)
            self.assertEqual(actual,expected)
            self.assertEqual(launches,count)

    @unittest.skipUnless(NATIVE,"native toolchain not built")
    def test_batch_refuses_count_and_bad_second_frame(self):
        for kind,args,good in (("bp",["2","1","1","1","native"],"1\n0\n0006\n"),
                               ("joint",["2","1","1","1"],"1\n0\n00060606\n")):
            exe=str(BIN/f"qec_{kind}_batch")
            for count,data in (("0",good),("65",good),("2",good),("1",good*2),
                               ("2",good+"bad\n")):
                proc=subprocess.run([exe,*args,count],input=data,text=True,
                                    capture_output=True,timeout=10)
                self.assertNotEqual(proc.returncode,0)


if __name__=="__main__":
    unittest.main()
