import copy
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import qada504_verify as v

def batch(mode="packet",rows=None,ttl=16,capacity=2):
    return {"mode":mode,"epoch":504,"ttl":ttl,"capacity":capacity,
            "requests":rows if rows is not None else [[0,0,0,0,17,0],[4,0,0,1,33,0]]}

class SwitchTests(unittest.TestCase):
    def test_clean(self):
        for m in v.MODES:
            r=v.simulate(batch(m))
            self.assertEqual([x["status"] for x in r["admission"]],["delivered"]*2)
            self.assertEqual(len(r["continuity"]),2)
    def test_faults(self):
        for fault,status in enumerate(("delivered","drop","duplicate","reordered","payload_mismatch","delivery_timeout","identity_mismatch")):
            r=v.simulate(batch(rows=[[0,0,0,0,17,fault],[4,0,0,0,33,0]]))
            self.assertEqual(r["admission"][0]["status"],status)
            if fault==3:
                self.assertEqual(r["admission"][1]["status"],"reordered")
    def test_capacity(self):
        r=v.simulate(batch(rows=[[0,0,0,0,i,0] for i in range(4)],capacity=1))
        self.assertEqual([a[1] for a in r["allocations"]],[0,0,2,2])
    def test_continuity_rejects(self):
        b=batch()
        a,_=v.schedule(b)
        a[0][5]^=1
        with self.assertRaises(ValueError): v.continuity(b,a)
    def test_validation(self):
        for rows in ([[0,0,0,0,True,0]],[[1,0,0,0,0,0],[0,0,0,0,0,0]],[[0,0,0,0,256,0]],[]):
            with self.assertRaises(ValueError): v.validate(batch(rows=rows))
    def test_rehashed_forgery(self):
        r=v.make_report()
        forged=copy.deepcopy(r)
        item=forged["batches"][0]
        item["admission"][0]["status"]="drop"
        item["sha256"]=v.sha({k:x for k,x in item.items() if k!="sha256"})
        forged["sha256"]=v.sha({k:x for k,x in forged.items() if k!="sha256"})
        with self.assertRaises(ValueError): v.verify_report(forged)
    def test_corpus(self):
        report=v.make_report()
        self.assertEqual(report["native"],"NOT_RUN")
        self.assertEqual(report["batch_count"],174)
        self.assertEqual(report["request_count"],4110)
