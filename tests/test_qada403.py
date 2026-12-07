# SPDX-License-Identifier: MPL-2.0
from pathlib import Path
from itertools import product
import shutil
import sys
import unittest
from collections import Counter

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/"scripts"))
from dec.interface import Code,syndrome
from dec import joint,spacetime as st
from dec.spacetime_eval import HistoryEvaluator,inventory,exact_census,exact_result,check_search
from dec.bp_models import binary_toric
import qada403_qualify as lab

NATIVE=joint.BINARY.is_file()
BATCH=NATIVE and (ROOT/"build/bin/qec_joint_batch").is_file() and shutil.which("bun") is not None


class SpacetimeTests(unittest.TestCase):
    def test_frozen_protocol_and_inventory(self):
        self.assertEqual([[c.name,t] for c,t in inventory()],lab.protocol()["models"])
        for c,t in inventory():
            obs=st.Observation(((0,)*len(c.rows),)*t,(0,)*len(c.rows))
            req=st.prepare(c,obs)
            self.assertEqual(len(req.priors),t*(c.n+len(c.rows)))
            self.assertEqual(len(req.rows),(t+1)*len(c.rows))

    def test_detector_equations_and_sign(self):
        for p in (2,3):
            code=Code("sign",p,1,((0,1),))
            lab=HistoryEvaluator(code,2)
            for a,b,u,v in product(range(p),repeat=4):
                obs,net,cost=lab.simulate(((a,0),(b,0)),((u,),(v,)))
                states=(p*a,p*b,u,v)
                req=st.prepare(code,obs)
                self.assertEqual(req.target,((-a+u)%p,(-b+v-u)%p,(-v)%p))
                self.assertTrue(joint.satisfied(req,states))
                self.assertEqual(st.reconstruct(code,obs,states),
                                 (cost,tuple(-x%p for x in net)))
                self.assertEqual(syndrome(code,tuple(-x%p for x in net)),
                                 tuple(-x%p for x in obs.terminal))

    def test_readout_only_and_terminal_correction(self):
        for p in (2,3):
            code=Code("readout",p,1,((0,1),))
            obs=st.Observation(((1,),(0,)),(0,))
            r,detail=st.Decoder(code).decode(obs,backend="reference")
            self.assertEqual((r.status,r.correction),("FOUND",(0,0)))
            self.assertEqual(detail["search"]["best_cost"],3)
            check_search(HistoryEvaluator(code,2),obs,r,detail["search"])
        code=Code("data-sign",3,1,((0,1),))
        obs=st.Observation(((2,),(2,)),(2,))
        r,_=st.Decoder(code).decode(obs,backend="reference")
        self.assertEqual((r.status,r.correction),("FOUND",(2,0)))

    def test_cancellation_and_spectator_refusal(self):
        code=Code("cancel",3,1,((0,1),))
        ev=HistoryEvaluator(code,2)
        obs,net,cost=ev.simulate(((1,0),(2,0)),((0,),(0,)))
        self.assertEqual(net,(0,0))
        self.assertEqual(obs.terminal,(0,))
        self.assertEqual(st.reconstruct(code,obs,(3,6,0,0)),(cost,(0,0)))
        self.assertIsNone(st.reconstruct(code,obs,(3,6,3,0)))

    def test_logical_alias_refusal(self):
        code=Code("alias",3,2,((0,0,1,1),))
        obs=st.Observation(((2,),(2,)),(2,))
        r,d=st.Decoder(code).decode(obs,backend="reference")
        self.assertEqual((r.status,r.correction),("AMBIGUOUS",None))
        self.assertGreater(len(d["search"]["best_cosets"]),1)
        check_search(HistoryEvaluator(code,2),obs,r,d["search"])

    def test_complete_single_event_inventory(self):
        for code,t in inventory()[:2]:
            ev=HistoryEvaluator(code,t)
            p,n,m=code.p,code.n,len(code.rows)
            width=t*(n+m)
            expected={}
            zero=(0,)*width
            histories=[zero]
            for v in range(width):
                for state in range(1,p*p if v<t*n else p):
                    history=list(zero)
                    history[v]=state
                    histories.append(tuple(history))
            for history in histories:
                obs,_,_=ev.unpack_history(history)
                expected.setdefault(obs,set()).add(history)
            for y1,y2,b in product(range(p),repeat=3):
                obs=st.Observation(((y1,),(y2,)),(b,))
                req=st.prepare(code,obs)
                self.assertEqual(set(st.single_histories(code,obs,req)),expected.get(obs,set()))

    def test_exact_tiny_census(self):
        for (code,t),count,keys in zip(inventory()[:2],(1024,59049),(8,27)):
            ev=HistoryEvaluator(code,t)
            table,frames=exact_census(ev)
            self.assertEqual(sum(frames.values()),count)
            self.assertEqual(len(table),keys)
            for obs,row in table.items():
                r=exact_result(ev,obs,table)
                self.assertEqual(r.status,"AMBIGUOUS" if row[2] else "FOUND")
                self.assertEqual(r.correction,None if row[2] else row[1])

    def test_contradiction_and_invalid_shape(self):
        code=Code("duplicate",3,1,((0,1),(0,1)))
        obs=st.Observation(((0,0),(0,0)),(1,0))
        r,_=st.Decoder(code).decode(obs,backend="reference")
        self.assertEqual((r.status,r.correction),("UNRESOLVED",None))
        self.assertEqual(lab.impossible_terminal(code),(1,0))
        for bad in (st.Observation(((3,0),),(0,0)),
                    st.Observation(((True,0),),(0,0)),
                    st.Observation(((0,),),(0,0))):
            with self.assertRaises(ValueError):
                st.prepare(code,bad)
        with self.assertRaises(ValueError):
            st.Observation(((0,),)*4,(0,))
        large=binary_toric(8)
        with self.assertRaisesRegex(ValueError,"capacity"):
            st.prepare(large,st.Observation(((0,)*128,)*2,(0,)*128))

    def test_independent_search_rejects_tamper(self):
        code=Code("tamper",2,1,((0,1),))
        obs=st.Observation(((1,),(0,)),(0,))
        r,d=st.Decoder(code).decode(obs,backend="reference")
        search=d["search"]
        with self.assertRaises(ValueError):
            check_search(HistoryEvaluator(code,2),obs,r,{**search,"best_cost":99})

    def test_last_noisy_terminal_gate(self):
        from dec.interface import answer
        code=Code("last",2,1,((0,1),))
        obs=st.Observation(((0,),(1,)),(0,))
        raw=answer(code,"joint_osd",(1,),"FOUND",(1,0))
        r=lab.terminal_admit(code,obs,raw,"last_noisy",HistoryEvaluator(code,2).ev)
        self.assertEqual((r.status,r.correction),("UNRESOLVED",None))

    @unittest.skipUnless(NATIVE,"native joint CLI not built")
    def test_native_spacetime_full_trace(self):
        for code,t in inventory()[:2]:
            for flat in product(range(code.p),repeat=3):
                obs=st.Observation(((flat[0],),(flat[1],)),(flat[2],))
                req=st.prepare(code,obs)
                got=joint.native(req)
                ref=joint.reference(req)
                self.assertEqual((got["trace"],got["status"]),(ref["trace"],ref["status"]))
                r,s=st.Decoder(code).select(obs,req,got)
                check_search(HistoryEvaluator(code,t),obs,r,s)

    @unittest.skipUnless(BATCH,"native batch and Bun not installed")
    def test_python_and_bun_batch_trace_order(self):
        code,t=inventory()[1]
        obs=(st.Observation(((0,),(1,)),(0,)),
             st.Observation(((2,),(2,)),(2,)))
        items=tuple((i,st.prepare(code,o)) for i,o in enumerate((*obs,obs[0])))
        bun,timer,_=lab.runtime()
        work=Counter()
        times={"reference_ns":0,"python_batch_ns":0,"bun_batch_ns":0}
        got=lab.batch_traces(items,bun,timer,work,times,"test")
        self.assertEqual(got[0],got[2])
        self.assertNotEqual(got[0]["trace"],got[1]["trace"])
        self.assertEqual(work["test_matched_requests"],3)
        self.assertEqual(work["test_python_launches"],1)
        self.assertEqual(work["test_bun_launches"],1)


if __name__=="__main__":
    unittest.main()
