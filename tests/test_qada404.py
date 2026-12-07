# SPDX-License-Identifier: MPL-2.0
from collections import Counter
from itertools import product
from pathlib import Path
import shutil
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/"scripts"))
from dec.interface import Code
from dec import geometry as geo,geometry_eval as ev,spacetime as st,joint
from dec.spacetime_eval import HistoryEvaluator,check_search
import qada404_qualify as lab

NATIVE=joint.BINARY.is_file()
BATCH=NATIVE and (ROOT/"build/bin/qec_joint_batch").is_file() and shutil.which("bun") is not None


class GeometryTests(unittest.TestCase):
    def test_protocol_and_family_inventory(self):
        models=ev.inventory()
        self.assertEqual([[c.name,g,t] for c,g,t in models],lab.protocol()["models"])
        self.assertEqual({g for _,g,_ in models},
            {"control","development","heldout-chain","heldout-mixed","heldout-size"})
        for code,group,t in models:
            obs=st.Observation(((0,)*len(code.rows),)*t,(0,)*len(code.rows))
            req=st.prepare(code,obs)
            self.assertLessEqual(len(req.priors),128)
            self.assertEqual(geo.consecutive(code).code_sha256,code.identity)

    def test_geometry_binding_and_scramble(self):
        code=ev.chain(2,4)
        geom=geo.consecutive(code)
        self.assertEqual(geom.pairs,((0,1),(2,3)))
        self.assertEqual(geom.scrambled(),((0,3),(1,2)))
        for bad in (((0,1),(1,2)),((2,1),),((0,4),),((False,1),),
                    ((2,3),(0,1)),[(0,1)]):
            with self.assertRaises(ValueError):
                geo.Geometry(code.identity,4,bad)
        with self.assertRaises(ValueError):
            geo.Decoder(ev.chain(3,4),geom)

    def test_pair_cost_exhaustive(self):
        for p in (2,3):
            code=Code("cost",p,2,((0,0,1,1),))
            evaluator=HistoryEvaluator(code,1)
            pairs=((0,1),)
            for a,b,u in product(range(p*p),range(p*p),range(p)):
                states=(a,b,u)
                obs,net,score=ev.independent_cost(evaluator,states,pairs)
                self.assertEqual(geo.cost(code,obs,states,pairs),
                                 (score,tuple(-v%p for v in net)))

    def test_same_pool_geometry_changes_coset(self):
        code=Code("ablation",2,4,((0,0,0,0,1,0,1,0),))
        geom=geo.consecutive(code)
        decoder=geo.Decoder(code,geom)
        obs=st.Observation(((1,),(1,)),(1,))
        a=(2,2,0,0,0,0,0,0,0,0)
        b=(2,0,0,2,0,0,0,0,0,0)
        pool=tuple(sorted((a,b)))
        evaluator=HistoryEvaluator(code,2)
        expected=(("pool_independent",(),"AMBIGUOUS",None,12),
                  ("pool_geometry",geom.pairs,"FOUND",(1,1,0,0,0,0,0,0),7),
                  ("pool_scrambled",geom.scrambled(),"FOUND",(1,0,0,1,0,0,0,0),7))
        for policy,pairs,status,correction,cost in expected:
            r,detail=decoder.select(obs,pool,policy)
            self.assertEqual((r.status,r.correction,detail["best_cost"]),(status,correction,cost))
            ev.check_selection(evaluator,obs,pool,pairs,r,detail)

    def test_event_catalogue_independent(self):
        for code,_,t in ev.inventory()[:2]:
            evaluator=HistoryEvaluator(code,t)
            oracle=ev.EventOracle(evaluator)
            decoder=geo.Decoder(code,geo.consecutive(code))
            for a,b,c in product(range(code.p),repeat=3):
                obs=st.Observation(((a,),(b,)),(c,))
                actual=tuple(decoder.event_histories(obs))
                self.assertEqual(set(actual),oracle.histories(obs))
                self.assertEqual(len(actual),len(set(actual)))

    def test_tiny_weighted_exact_census(self):
        for (code,_,t),count,keys in zip(ev.inventory()[:2],(1024,59049),(8,27)):
            evaluator=HistoryEvaluator(code,t)
            geom=geo.consecutive(code)
            exact,frames=ev.exact_census(evaluator,geom.pairs)
            self.assertEqual(sum(frames.values()),count)
            self.assertEqual(len(exact),keys)
            decoder=geo.Decoder(code,geom)
            for obs,row in exact.items():
                req=st.prepare(code,obs)
                base,search,pool,events=decoder.pool(obs,req,joint.reference(req))
                check_search(evaluator,obs,base,search)
                r,d=decoder.select(obs,pool,"pool_geometry")
                ev.check_selection(evaluator,obs,pool,geom.pairs,r,d)
                self.assertGreaterEqual(d["best_cost"],row[0])
                if d["best_cost"]==row[0] and not row[2]:
                    self.assertEqual(r.status,"FOUND")
                    diff=tuple((a-b)%code.p for a,b in zip(r.correction,row[1]))
                    self.assertEqual(evaluator.ev.classify(diff),"STABILIZER_EQUIVALENT_SUCCESS")

    def test_balanced_family_cohorts(self):
        for code,group,t in ev.inventory()[2:]:
            evaluator=HistoryEvaluator(code,t)
            frames=tuple(ev.samples(evaluator,geo.consecutive(code).pairs))
            self.assertEqual(len(frames),48)
            self.assertEqual(Counter(f[0] for f in frames),{k:6 for k in ev.CLASSES})
            self.assertEqual(frames,tuple(ev.samples(evaluator,geo.consecutive(code).pairs)))
            for _,obs,net,count in frames:
                self.assertEqual(evaluator.ev.measured(net),obs.terminal)
                self.assertEqual(count,1)

    def test_inconsistent_terminal_and_spectator(self):
        code=Code("contradiction",3,2,((0,0,1,1),(0,0,1,1)))
        obs=st.Observation(((0,0),(0,0)),(1,0))
        decoder=geo.Decoder(code,geo.consecutive(code))
        req=st.prepare(code,obs)
        _,_,pool,events=decoder.pool(obs,req,joint.reference(req))
        self.assertEqual((pool,events),((),()))
        for policy in geo.POLICIES:
            r,_=decoder.select(obs,pool,policy)
            self.assertEqual((r.status,r.correction),("UNRESOLVED",None))
        valid=st.Observation(((0,0),(0,0)),(0,0))
        with self.assertRaisesRegex(ValueError,"infeasible history"):
            decoder.select(valid,((0,)*4+(3,)+(0,)*3,),"pool_geometry")
        with self.assertRaisesRegex(ValueError,"capacity"):
            decoder.select(valid,((0,)*8,)*10000,"pool_geometry")

    def test_invariant_falsification_controls(self):
        r=ev.finite_controls()
        self.assertEqual(r["endpoint_swap_cases"],97)
        self.assertEqual(r["net_only_key"],"REFUTED")
        self.assertEqual(r["observation_only_logical_key"],"REFUTED")
        self.assertEqual(r["geometry_free_cost_key"],"REFUTED")

    def test_tampered_score_rejected(self):
        code=ev.chain(2,4)
        obs=st.Observation(((0,0,0),(0,0,0)),(0,0,0))
        decoder=geo.Decoder(code,geo.consecutive(code))
        req=st.prepare(code,obs)
        _,_,pool,_=decoder.pool(obs,req,joint.reference(req))
        r,d=decoder.select(obs,pool,"pool_geometry")
        with self.assertRaises(ValueError):
            ev.check_selection(HistoryEvaluator(code,2),obs,pool,decoder.geometry.pairs,
                               r,{**d,"best_cost":99})

    @unittest.skipUnless(NATIVE,"native joint CLI not built")
    def test_native_trace_and_selection(self):
        code=ev.chain(3,5)
        evaluator=HistoryEvaluator(code,2)
        geom=geo.consecutive(code)
        decoder=geo.Decoder(code,geom)
        for _,obs,_,_ in tuple(ev.samples(evaluator,geom.pairs))[:8]:
            req=st.prepare(code,obs)
            native=joint.native(req)
            reference=joint.reference(req)
            self.assertEqual(native["trace"],reference["trace"])
            self.assertEqual(decoder.pool(obs,req,native),decoder.pool(obs,req,reference))
            for policy in geo.POLICIES:
                self.assertEqual(decoder.select(obs,decoder.pool(obs,req,native)[2],policy),
                                 decoder.select(obs,decoder.pool(obs,req,reference)[2],policy))

    @unittest.skipUnless(BATCH,"native batch and Bun required")
    def test_batch_parity(self):
        code=ev.chain(2,4)
        evaluator=HistoryEvaluator(code,2)
        geom=geo.consecutive(code)
        cases=tuple(ev.samples(evaluator,geom.pairs))[:3]
        reqs=tuple((i,st.prepare(code,f[1])) for i,f in enumerate(cases))
        bun,timer,_=lab.previous.runtime()
        work=Counter()
        timing={"reference_ns":0,"python_batch_ns":0,"bun_batch_ns":0}
        traces=lab.previous.batch_traces(reqs,bun,timer,work,timing,"test")
        self.assertEqual(len(traces),3)
        self.assertEqual(work["test_matched_requests"],3)
        self.assertEqual(work["test_python_launches"],1)
        self.assertEqual(work["test_bun_launches"],1)


if __name__=="__main__":
    unittest.main()
