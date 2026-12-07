# SPDX-License-Identifier: MPL-2.0
from pathlib import Path
from itertools import product
import subprocess
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/"scripts"))
from dec.bp import Request,reference,native,prepare,decode,BINARY
from dec.bp_models import models
from dec.models import fixed
from dec.interface import Code
from dec.evaluator import Evaluator
import qada401_qualify as lab


def req(p,rows,target,prior=None,rounds=4):
    n=len(rows[0])
    return Request(p,tuple(map(tuple,rows)),tuple(target),
                   ((0,)+(6,)*(p-1),)*n if prior is None else prior,rounds)


class BPTests(unittest.TestCase):
    def test_frozen_protocol_and_models(self):
        self.assertEqual([c.name for c in models()],lab.protocol()["models"])
        self.assertEqual([c.logical_sites for c in models()],[2,1,2,2,2,2,2,2])

    def test_singletons_and_zero_checks(self):
        for p in (2,3):
            for coefficient,target in product(range(1,p),range(p)):
                r=reference(req(p,((coefficient,),),(target,)))
                self.assertEqual(r["status"],"FOUND")
                self.assertEqual(r["hard"],(target*pow(coefficient,-1,p)%p,))
        r=reference(req(2,((0,),),(1,)))
        self.assertEqual(r["status"],"UNRESOLVED")
        self.assertEqual(r["rounds"],4)

    def test_conflicts_and_ties(self):
        r=reference(req(2,((1,),(1,)),(0,1)))
        self.assertEqual(r["status"],"UNRESOLVED")
        self.assertEqual(r["hard"],(0,))
        self.assertEqual(lab.recurrence(r["trace"]),1)
        r=reference(req(3,((1,1),),(0,),((0,0,0),(0,0,0))))
        self.assertEqual((r["hard"],r["rounds"]),((0,0),0))

    def test_admission_and_mixed_refusal(self):
        for target in ((0,0,0,0),(1,0,0,0)):
            r,t=decode(fixed(),target,"reference")
            self.assertEqual((r.status,r.correction,t),("CODE_REFUSED",None,None))
        for args in ((True,((1,),),(0,),((0,1),),4),
                     (2,((2,),),(0,),((0,1),),4),
                     (2,((1,),),(0,),((1,1),),4),
                     (2,((1,),),(0,),((0,32),),4),
                     (2,((1,),),(0,),((0,1),),33),
                     (2,((1,)*256,)*9,(0,)*9,((0,1),)*256,4)):
            with self.assertRaises(ValueError):
                Request(*args)

    def test_additive_sign_and_logical_boundary(self):
        code=Code("singleton",3,2,((1,0,0,0),))
        r,_=decode(code,(1,),"reference")
        self.assertEqual(r.correction,(0,0,2,0))
        outcome,_=Evaluator(code).evaluate((0,1,1,0),(1,),r)
        self.assertEqual(outcome,"NONTRIVIAL_LOGICAL")

    @unittest.skipUnless(BINARY.is_file(),"native BP CLI not built")
    def test_native_full_trace_and_reuse(self):
        cases=[req(2,((1,),(1,)),(0,1)),req(2,((0,),),(1,)),
               req(3,((2,),),(1,)),req(3,((1,2,1),(0,1,1)),(2,1)),
               req(3,((1,2,1),),(2,),((0,1,1),(1,0,2),(0,0,3)))]
        for p in (2,3):
            for target in product(range(p),repeat=2):
                cases.append(req(p,((1,1,0),(0,1,1)),target))
        for request in cases:
            ref=reference(request)
            for policy in ("native","reuse"):
                actual=native(request,policy)
                self.assertEqual({k:actual[k] for k in ("status","rounds","hard","trace")},
                                 {k:ref[k] for k in ("status","rounds","hard","trace")})
                lab.accounting(request,actual,policy=="reuse")
        conflict=cases[0]
        self.assertGreater(native(conflict,"reuse")["hits"],0)
        self.assertLess(native(conflict,"reuse")["work"],native(conflict)["work"])

    @unittest.skipUnless(BINARY.is_file(),"native BP CLI not built")
    def test_native_malformed_and_capacity(self):
        for args,data in ((["2","1","1","4","native"],"2\n0\n0006\n"),
                          (["2","1","1","4","native"],"1\n1\n0106\n"),
                          (["2","1","1","4","native"],"1\n1\n0006\nextra\n"),
                          (["3","256","9","4","native"],("1"*256+"\n")*9)):
            p=subprocess.run([str(BINARY),*args],input=data,text=True,
                             capture_output=True,timeout=10)
            self.assertNotEqual(p.returncode,0)

    def test_native_work_forgery_rejected(self):
        request=req(2,((1,),(1,)),(0,1))
        ref=reference(request)
        with self.assertRaisesRegex(ValueError,"accounting"):
            lab.accounting(request,{**ref,"hits":0,"misses":0,"work":0},False)


if __name__=="__main__":
    unittest.main()
