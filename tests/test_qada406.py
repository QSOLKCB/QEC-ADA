# SPDX-License-Identifier: MPL-2.0
from collections import Counter
from itertools import product
from pathlib import Path
import shutil
import sys
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/"scripts"))
from dec.interface import Code,answer
from dec import adaptive as ad,adaptive_eval as ae
from dec import joint,geometry as geo,geometry_eval as ge,spacetime as st
from dec import persistence as ps,persistence_eval as pe
from dec.spacetime_eval import HistoryEvaluator
import qada406_qualify as lab

NATIVE=joint.BINARY.is_file()
BATCH=NATIVE and (ROOT/"build/bin/qec_joint_batch").is_file() and shutil.which("bun") is not None


def zero(code,horizon=2):
    row=(0,)*len(code.rows)
    return st.Observation((row,)*horizon,row)


class ReleaseTests(unittest.TestCase):
    def test_protocol_and_archive_seal(self):
        p=lab.protocol()
        self.assertEqual([[c.name,g,t] for c,g,t in ge.inventory()],p["models"])
        self.assertEqual(pe.train().identity,p["archive_sha256"])
        self.assertNotEqual(p["evaluation_seed"],"qada405-eval-v1")

    def test_zero_shortcut_never_invokes_factor_engine(self):
        for code,_,t in ge.inventory():
            decoder=geo.Decoder(code,geo.consecutive(code))
            obs=zero(code,t)
            req=st.prepare(code,obs)
            base,_=decoder.decode(obs,backend="reference")
            candidate=ad.Decoder(decoder)
            with patch.object(joint,"native",side_effect=AssertionError("unexpected native")), \
                 patch.object(joint,"reference",side_effect=AssertionError("unexpected reference")):
                r,d=candidate.decode(obs)
                ae.check_exact(HistoryEvaluator(code,t),obs,base,r,d,req)
                self.assertEqual(d["native_calls"],0)

    def test_zero_terminal_alone_not_shortcut(self):
        for code,_,t in ge.inventory()[:2]:
            obs=st.Observation(((1,),(0,)),(0,))
            decoder=geo.Decoder(code,geo.consecutive(code))
            candidate=ad.Decoder(decoder)
            with self.assertRaisesRegex(ValueError,"requires trace"):
                candidate.select(obs)
            with patch.object(joint,"reference",wraps=joint.reference) as engine:
                r,d=candidate.decode(obs,backend="reference")
                self.assertEqual(engine.call_count,1)
            self.assertEqual(d["route"],"GEOMETRY")
            base,_=decoder.decode(obs,backend="reference")
            ae.check_exact(HistoryEvaluator(code,t),obs,base,r,d,st.prepare(code,obs))

    def test_admission_precedes_zero_route(self):
        code=ge.inventory()[0][0]
        candidate=ad.Decoder(geo.Decoder(code,geo.consecutive(code)))
        for obs in (st.Observation(((False,),(0,)),(0,)),
                    st.Observation(((0,0),(0,0)),(0,0))):
            with self.assertRaises(ValueError):
                candidate.decode(obs)
        large=Code("redundant",2,2,((0,0,1,1),)*43)
        candidate=ad.Decoder(geo.Decoder(large,geo.consecutive(large)))
        with self.assertRaisesRegex(ValueError,"capacity"):
            candidate.decode(zero(large))

    def test_all_tiny_observations_exact_and_consensus(self):
        archive=pe.train()
        for code,_,t in ge.inventory()[:2]:
            evaluator=HistoryEvaluator(code,t)
            decoder=geo.Decoder(code,geo.consecutive(code))
            candidate=ad.Decoder(decoder,archive)
            for a,b,c in product(range(code.p),repeat=3):
                obs=st.Observation(((a,),(b,)),(c,))
                req=st.prepare(code,obs)
                trace=joint.reference(req)
                temporal,_,pool,_=decoder.pool(obs,req,trace)
                base,_=decoder.select(obs,pool,"pool_geometry")
                guarded,_=ps.Decoder(decoder,archive).select(obs,pool,"guarded_history")
                result,detail=candidate.select(obs,trace)
                ae.check_exact(evaluator,obs,base,result,detail,req)
                r,d=candidate.select(obs,trace,"adaptive_consensus")
                ae.check_consensus(evaluator,obs,base,temporal,guarded,r,d)

    def test_invisible_logical_alias(self):
        for code,_,t in ge.inventory()[:2]:
            evaluator=HistoryEvaluator(code,t)
            # Z at site zero commutes with ZZ, but is outside its span.
            states=(1,)+(0,)*5
            obs,net,_=evaluator.unpack_history(states)
            self.assertEqual(obs,zero(code))
            r,_=ad.Decoder(geo.Decoder(code,geo.consecutive(code))).decode(obs)
            self.assertEqual(r.correction,(0,)*4)
            self.assertEqual(evaluator.classify(net,obs,r)[0],"NONTRIVIAL_LOGICAL")

    def test_cost_positivity_census(self):
        count=0
        for code,_,t in ge.inventory()[:2]:
            evaluator=HistoryEvaluator(code,t)
            p,n,m=code.p,code.n,len(code.rows)
            zero_cost=0
            for states in product(*(range(p*p) for _ in range(n*t)),
                                  *(range(p) for _ in range(m*t))):
                obs,net,cost=ge.independent_cost(evaluator,states,((0,1),))
                expected=sum(ae.block(states[2*r],states[2*r+1]) for r in range(t))
                expected+=3*sum(bool(s) for s in states[n*t:])
                self.assertEqual(cost,expected)
                self.assertEqual(cost==0,not any(states))
                if cost==0:
                    zero_cost+=1
                    self.assertEqual(obs,zero(code))
                count+=1
            self.assertEqual(zero_cost,1)
        self.assertEqual(count,60073)

    def test_consensus_disagreement_refuses(self):
        code=Code("consensus-witness",2,4,((0,0,0,0,1,0,1,0),))
        decoder=geo.Decoder(code,geo.consecutive(code))
        candidate=ad.Decoder(decoder,pe.train())
        obs=st.Observation(((1,),(1,)),(1,))
        req=st.prepare(code,obs)
        # Inject valid but logically inequivalent comparator proposals.
        history=(2,2,0,0,0,0,0,0,0,0)
        pool=(history,)
        base,_=decoder.select(obs,pool,"pool_geometry")
        temporal=answer(code,"spacetime_osd",obs.terminal,"FOUND",(1,0,0,1,0,0,0,0))
        guarded=answer(code,"guarded_history",obs.terminal,"FOUND",base.correction)
        with patch.object(geo.Decoder,"pool",return_value=(temporal,{},pool,())), \
             patch.object(ps.Decoder,"select",return_value=(guarded,{})):
            r,d=candidate.select(obs,{},"adaptive_consensus")
        self.assertEqual((r.status,r.correction,d["reason"]),
                         ("UNRESOLVED",None,"COSET_DISAGREEMENT"))
        ae.check_consensus(HistoryEvaluator(code,2),obs,base,temporal,guarded,r,d)

    def test_impossible_terminal_preserves_refusal(self):
        code=Code("duplicate",3,2,((0,0,1,1),(0,0,1,1)))
        obs=st.Observation(((0,0),(0,0)),(1,0))
        candidate=ad.Decoder(geo.Decoder(code,geo.consecutive(code)),pe.train())
        for policy in ad.POLICIES:
            r,d=candidate.decode(obs,policy,backend="reference")
            self.assertNotEqual(r.status,"FOUND")
            self.assertIsNone(r.correction)
            self.assertIsNone(d["history"])

    def test_fresh_final_family_cohorts(self):
        archive=pe.train()
        for code,group,t in ge.inventory()[2:]:
            evaluator=HistoryEvaluator(code,t)
            pairs=geo.consecutive(code).pairs
            cases=tuple(ae.final_samples(evaluator,pairs))
            self.assertEqual(len(cases),48)
            self.assertEqual(Counter(f[0] for f in cases),{k:6 for k in ps.CLASSES})
            self.assertNotEqual(cases,tuple(pe.evaluation_samples(evaluator,pairs)))
            self.assertNotEqual(cases,tuple(ge.samples(evaluator,pairs)))
            self.assertEqual(any(r.code_sha256==code.identity for r in archive.rows),
                             group=="development")

    def test_timing_total_and_median_integrity(self):
        from copy import deepcopy
        data={"model":{"performance":{"trials":{},"median_ns":{"geometry":3,"adaptive":3}}}}
        for i in range(3):
            data["model"]["performance"]["trials"][str(i)]={
                p:{"per_target_ns":{"0":1,"1":2},"total_ns":3}
                for p in ("geometry","adaptive")}
        lab.validate_performance(data)
        wrong=deepcopy(data)
        wrong["model"]["performance"]["trials"]["0"]["geometry"]["total_ns"]=4
        with self.assertRaisesRegex(ValueError,"total"):
            lab.validate_performance(wrong)
        wrong=deepcopy(data)
        wrong["model"]["performance"]["median_ns"]["adaptive"]=4
        with self.assertRaisesRegex(ValueError,"median"):
            lab.validate_performance(wrong)

    @unittest.skipUnless(ae.PROBE.is_file(),"native cost probe not built")
    def test_native_cost_probe(self):
        r=ae.cost_controls()
        self.assertEqual((r["pair_cases"],r["single_cases"],r["readout_cases"]),(97,13,5))

    @unittest.skipUnless(NATIVE,"native joint CLI not built")
    def test_native_exact_and_measured_route(self):
        code,_,t=ge.inventory()[4]
        decoder=geo.Decoder(code,geo.consecutive(code))
        candidate=ad.Decoder(decoder,pe.train())
        keys=tuple(sorted({f[1] for f in ae.final_samples(HistoryEvaluator(code,t),
                   decoder.geometry.pairs)},key=lambda o:(o.noisy,o.terminal)))[:3]
        base={o:decoder.decode(o,backend="native")[0] for o in keys}
        for obs in keys:
            a,d=candidate.decode(obs,backend="native")
            ae.check_exact(HistoryEvaluator(code,t),obs,base[obs],a,d,st.prepare(code,obs))
        stats=lab.performance(candidate,decoder,keys,base,3)
        self.assertEqual(len(stats["trials"]),3)
        self.assertTrue(all(v>0 for v in stats["median_ns"].values()))

    @unittest.skipUnless(BATCH,"native joint batch and Bun required")
    def test_final_python_bun_batch(self):
        code,_,t=ge.inventory()[4]
        decoder=geo.Decoder(code,geo.consecutive(code))
        obs=tuple(f[1] for f in ae.final_samples(HistoryEvaluator(code,t),decoder.geometry.pairs))[:3]
        items=tuple((i,st.prepare(code,o)) for i,o in enumerate(obs))
        temporal=lab.previous.previous.previous
        bun,timer,_=temporal.runtime()
        work=Counter()
        times={"reference_ns":0,"python_batch_ns":0,"bun_batch_ns":0}
        actual=temporal.batch_traces(items,bun,timer,work,times,"test")
        self.assertEqual(len(actual),3)
        self.assertEqual(work["test_matched_requests"],3)
        self.assertEqual(work["test_python_launches"],1)
        self.assertEqual(work["test_bun_launches"],1)


if __name__=="__main__":
    unittest.main()
