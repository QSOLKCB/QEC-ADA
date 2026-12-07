# SPDX-License-Identifier: MPL-2.0
from copy import deepcopy
from itertools import product
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/"scripts"))
from dec import joint,geometry as geo,geometry_eval as ge,spacetime as st
from dec import persistence as ps,persistence_eval as pe,qualification_opt as qo
from dec import adaptive_eval as ae
from dec.spacetime_eval import HistoryEvaluator
import qada_opt002 as lab


def original(decoder,evaluator,obs,pool,archive):
    results={}
    for policy,pairs in zip(geo.POLICIES,
                            ((),decoder.geometry.pairs,decoder.geometry.scrambled())):
        r,d=decoder.select(obs,pool,policy)
        ge.check_selection(evaluator,obs,pool,pairs,r,d)
        results[policy]=(r,d)
    persistent=ps.Decoder(decoder,archive)
    for policy in ps.POLICIES:
        r,d=persistent.select(obs,pool,policy)
        pe.check_selection(evaluator,obs,pool,decoder.geometry.pairs,archive,
                           results["pool_geometry"][0],policy,r,d)
        results[policy]=(r,d)
    return results


def witness():
    code=ge.inventory()[0][0]
    decoder=geo.Decoder(code,geo.consecutive(code))
    evaluator=HistoryEvaluator(code,2)
    obs=st.Observation(((0,),(0,)),(0,))
    req=st.prepare(code,obs)
    pool=decoder.pool(obs,req,joint.reference(req))[2]
    return decoder,evaluator,obs,pool


class QualificationOptimizationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.archive=pe.train()
        cls.index=qo.HistoryIndex(cls.archive)

    def test_frozen_protocol_and_archive(self):
        p=lab.protocol()
        self.assertEqual(p["reference_blob"],"898b84f69ce7f5ef56690083f1395729e2918950")
        self.assertEqual(self.index.identity,self.archive.identity)
        self.assertEqual(len(self.archive.rows),96)
        with self.assertRaises(TypeError):
            self.index.candidate_buckets[(0,0,0)]=(0,)*8

    def test_all_feature_keys_and_negative_control(self):
        # Every clipped feature triple, including unsupported buckets,
        # independent archive histogram and rotated-label parity.
        for a,b,c in product(range(3),repeat=3):
            terminal=(1,)*a+(0,)*(8-a)
            first=(1,)*b+(0,)*(8-b)
            last=tuple(1-x if i<c else x for i,x in enumerate(terminal))
            obs=st.Observation((first,last),terminal)
            key,left=self.index.candidate(obs)
            other,right=self.index.oracle(obs)
            self.assertEqual(key,(a,b,c))
            self.assertEqual(key,other)
            for policy in ps.POLICIES:
                self.assertEqual(left[policy],self.archive.counts(obs,policy))
                self.assertEqual(right[policy],pe.independent_counts(self.archive,obs,policy))

    def test_all_tiny_observations_complete_rankings(self):
        count=0
        for code,_,t in ge.inventory()[:2]:
            decoder=geo.Decoder(code,geo.consecutive(code))
            evaluator=HistoryEvaluator(code,t)
            for a,b,c in product(range(code.p),repeat=3):
                obs=st.Observation(((a,),(b,)),(c,))
                req=st.prepare(code,obs)
                pool=decoder.pool(obs,req,joint.reference(req))[2]
                self.assertEqual(qo.select_all(evaluator,decoder,obs,pool,self.index),
                                 original(decoder,evaluator,obs,pool,self.archive))
                count+=1
        self.assertEqual(count,35)

    def test_larger_family_controls(self):
        for code,group,t in ge.inventory()[2:]:
            decoder=geo.Decoder(code,geo.consecutive(code))
            evaluator=HistoryEvaluator(code,t)
            cases=tuple(ae.final_samples(evaluator,decoder.geometry.pairs))[:8]
            for _,obs,_,_ in cases:
                req=st.prepare(code,obs)
                pool=decoder.pool(obs,req,joint.reference(req))[2]
                self.assertEqual(qo.select_all(evaluator,decoder,obs,pool,self.index),
                                 original(decoder,evaluator,obs,pool,self.archive))

    def test_actual_reconstruction_inventory(self):
        decoder,evaluator,obs,pool=witness()
        self.assertGreater(len(pool),1)
        with patch.object(st,"reconstruct",wraps=st.reconstruct) as candidate, \
             patch.object(evaluator,"unpack_history",wraps=evaluator.unpack_history) as oracle:
            expected=original(decoder,evaluator,obs,pool,self.archive)
            self.assertEqual(candidate.call_count,7*len(pool))
            self.assertEqual(oracle.call_count,7*len(pool))
        with patch.object(st,"reconstruct",wraps=st.reconstruct) as candidate, \
             patch.object(evaluator,"unpack_history",wraps=evaluator.unpack_history) as oracle:
            got=qo.select_all(evaluator,decoder,obs,pool,self.index)
            self.assertEqual(candidate.call_count,len(pool))
            self.assertEqual(oracle.call_count,len(pool))
        self.assertEqual(got,expected)

    def test_empty_pool_and_invalid_inputs(self):
        decoder,evaluator,obs,pool=witness()
        self.assertEqual(qo.select_all(evaluator,decoder,obs,(),self.index),
                         original(decoder,evaluator,obs,(),self.archive))
        for malformed in (list(pool),pool+(pool[0],),
                          ((True,)+pool[0][1:],),(pool[0][:-1],),
                          tuple(reversed(pool))):
            with self.assertRaises(ValueError):
                qo.select_all(evaluator,decoder,obs,malformed,self.index)
        with self.assertRaises(ValueError):
            qo.select_all(HistoryEvaluator(ge.inventory()[1][0],2),decoder,obs,pool,self.index)

    def test_spectator_and_infeasible_history(self):
        decoder,evaluator,obs,pool=witness()
        for states in ((0,)*4+(2,0),(2,0,0,0,0,0)):
            with self.assertRaisesRegex(ValueError,"infeasible"):
                qo.select_all(evaluator,decoder,obs,(states,),self.index)

    def test_independent_audit_rejects_tampering(self):
        decoder,evaluator,obs,pool=witness()
        selected=qo.candidate_rankings(decoder,obs,pool,self.index)
        for policy,key,value in (
            ("conditional_history","counts",(99,)*8),
            ("pool_geometry","best_cost",99),
            ("pool_independent","ranked",()),
            ("guarded_history","archive_sha256","0"*64),
            ("pool_scrambled","best_cosets",()),
            ("shuffled_history","reason","WRONG")):
            damaged=deepcopy(selected)
            damaged[policy][1][key]=value
            with self.assertRaises(ValueError):
                qo.audit(evaluator,decoder,obs,pool,self.index,damaged)

    def test_exact_work_inventory(self):
        result={"models":{"a":{"work":{"candidate_pool_total":10,
                                      "adaptive_exact_matched_targets":3}},
                          "b":{"work":{"candidate_pool_total":7,
                                      "adaptive_exact_matched_targets":2}}}}
        self.assertEqual(lab.work_inventory(result),{
            "targets":5,"pool_entries":17,"baseline_reconstructions_per_side":119,
            "optimized_reconstructions_per_side":17,
            "removed_reconstructions_both_sides":204,"scope":"SEVEN_POLICY_LANE_ONLY"})

    def test_analyze_reference_binding(self):
        # A local logical-outcome variable must not shadow the imported
        # reference runner anywhere in analyze(), including performance.
        import dis
        self.assertNotIn("reference_runner",lab.analyze.__code__.co_varnames)
        loads=[i.argval for i in dis.get_instructions(lab.analyze)
               if i.opname=="LOAD_GLOBAL"]
        self.assertIn("reference_runner",loads)
        # Exercise the real entry point up to the native runtime boundary.
        # Deliberately stop before native execution; the full CI comparison
        # executes the entire function without mocks.
        class RuntimeBoundary(Exception):
            pass
        temporal=lab.reference_runner.previous.previous.previous
        with patch.object(lab.reference_runner,"protocol",
                          wraps=lab.reference_runner.protocol) as protocol, \
             patch.object(temporal,"runtime",side_effect=RuntimeBoundary) as runtime:
            with self.assertRaises(RuntimeBoundary):
                lab.analyze()
            protocol.assert_called_once_with()
            runtime.assert_called_once_with()

    def test_progress_is_stderr_only(self):
        import contextlib
        import io
        stdout,stderr=io.StringIO(),io.StringIO()
        with contextlib.redirect_stdout(stdout),contextlib.redirect_stderr(stderr):
            lab.progress("model complete")
        self.assertEqual(stdout.getvalue(),"")
        self.assertEqual(stderr.getvalue(),"OPT-002: model complete\n")


if __name__=="__main__":
    unittest.main()
