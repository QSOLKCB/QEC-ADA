# SPDX-License-Identifier: MPL-2.0
from collections import Counter
from itertools import product
import json
from pathlib import Path
import shutil
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/"scripts"))
from dec.interface import Code,canonical
from dec import joint,geometry as geo,geometry_eval as ge,spacetime as st
from dec import persistence as ps,persistence_eval as pe
from dec.spacetime_eval import HistoryEvaluator
import qada405_qualify as lab

NATIVE=joint.BINARY.is_file()
BATCH=NATIVE and (ROOT/"build/bin/qec_joint_batch").is_file() and shutil.which("bun") is not None


def historical(label="nonmatched_pair",count=3,observed=True):
    code=ge.inventory()[2][0]
    y=(1,)+(0,)*7 if observed else (0,)*8
    obs=st.Observation((y,y),y)
    return ps.Archive(tuple(ps.Record(code.name,code.identity,i,code.p,obs,label)
                            for i in range(count)))


def witness():
    code=Code("persistence-witness",2,4,((0,0,0,0,1,0,1,0),))
    decoder=geo.Decoder(code,geo.consecutive(code))
    obs=st.Observation(((1,),(1,)),(1,))
    a=(2,2,0,0,0,0,0,0,0,0)
    b=(2,0,0,2,0,0,0,0,0,0)
    return code,decoder,obs,tuple(sorted((a,b)))


class PersistenceTests(unittest.TestCase):
    def test_protocol_and_family_split(self):
        p=lab.protocol()
        self.assertEqual(p["training_seed"],"qada404-frozen-v1")
        self.assertNotEqual(p["training_seed"],p["evaluation_seed"])
        history=pe.train()
        self.assertEqual(len(history.rows),96)
        self.assertEqual(sorted({r.model for r in history.rows}),p["training_models"])
        self.assertEqual(Counter(r.label for r in history.rows),{k:12 for k in ps.CLASSES})
        self.assertEqual([[c.name,g] for c,g,_ in ge.inventory() if g!="control"],
                         p["evaluation_models"])

    def test_archive_roundtrip_and_tampering(self):
        history=pe.train()
        self.assertEqual(history,ps.Archive.from_record(
            json.loads(canonical(history.record())),history.identity))
        for key,value in (("label","clean"),("feature",[2,2,2]),
                          ("sample",True),("model","heldout-chain")):
            raw=json.loads(canonical(history.record()))
            if raw["rows"][0][key]==value:
                value="single"
            raw["rows"][0][key]=value
            with self.assertRaises(ValueError):
                ps.Archive.from_record(raw,history.identity)
        with self.assertRaises(ValueError):
            ps.Archive(history.rows+(history.rows[0],))
        with self.assertRaises(ValueError):
            ps.Archive(tuple(reversed(history.rows)))

    def test_counts_and_abstention(self):
        code,decoder,obs,pool=witness()
        for size in (1,2,3):
            history=historical(count=size)
            for policy in ps.POLICIES:
                counts=history.counts(obs,policy)
                self.assertEqual(counts,pe.independent_counts(history,obs,policy))
                self.assertEqual(sum(counts),size)
                self.assertEqual(ps.penalty(counts,"other"),6 if size==3 else 0)
        no_match=historical(observed=False)
        result,detail=ps.Decoder(decoder,no_match).select(obs,pool,"conditional_history")
        baseline,_=decoder.select(obs,pool,"pool_geometry")
        self.assertTrue(detail["abstained"])
        self.assertEqual((result.status,result.correction),(baseline.status,baseline.correction))

    def test_guarded_coset_change(self):
        code,decoder,obs,pool=witness()
        history=historical()
        baseline,_=decoder.select(obs,pool,"pool_geometry")
        self.assertEqual(baseline.correction,(1,1,0,0,0,0,0,0))
        candidate=ps.Decoder(decoder,history)
        learned,d=candidate.select(obs,pool,"conditional_history")
        self.assertEqual(learned.correction,(1,0,0,1,0,0,0,0))
        self.assertTrue(d["changed_coset"])
        guarded,g=candidate.select(obs,pool,"guarded_history")
        self.assertEqual((guarded.status,guarded.correction,g["reason"]),
                         ("UNRESOLVED",None,"COSET_CHANGE_REFUSED"))
        evaluator=HistoryEvaluator(code,2)
        for policy,r,detail in (("conditional_history",learned,d),("guarded_history",guarded,g)):
            pe.check_selection(evaluator,obs,pool,decoder.geometry.pairs,history,baseline,policy,r,detail)

    def test_base_ambiguity_preserved(self):
        code,decoder,obs,_=witness()
        a=(2,0,0,0,0,0,0,0,0,0)
        b=(0,0,2,0,0,0,0,0,0,0)
        pool=tuple(sorted((a,b)))
        baseline,_=decoder.select(obs,pool,"pool_geometry")
        self.assertEqual(baseline.status,"AMBIGUOUS")
        for policy in ps.POLICIES:
            r,d=ps.Decoder(decoder,historical("single")).select(obs,pool,policy)
            self.assertEqual((r.status,r.correction,d["reason"]),("AMBIGUOUS",None,"BASE_REFUSAL"))
        r,d=ps.Decoder(decoder,historical()).select(obs,(),"conditional_history")
        self.assertEqual((r.status,r.correction,d["reason"]),("UNRESOLVED",None,"BASE_REFUSAL"))

    def test_exhaustive_archetypes(self):
        count=0
        for code,_,t in ge.inventory()[:2]:
            evaluator=HistoryEvaluator(code,t)
            p,n,m=code.p,code.n,len(code.rows)
            pairs=geo.consecutive(code).pairs
            for states in product(*(range(p*p) for _ in range(n*t)),
                                  *(range(p) for _ in range(m*t))):
                obs,_,_=evaluator.unpack_history(states)
                self.assertEqual(ps.archetype(code,obs,states,pairs),
                                 pe.independent_label(evaluator,states,pairs))
                count+=1
        self.assertEqual(count,60073)

    def test_fresh_cohorts_and_observation_features(self):
        archive=pe.train()
        for code,group,t in ge.inventory()[2:]:
            evaluator=HistoryEvaluator(code,t)
            pairs=geo.consecutive(code).pairs
            frames=tuple(pe.evaluation_samples(evaluator,pairs))
            self.assertEqual(len(frames),48)
            self.assertEqual(Counter(f[0] for f in frames),{k:6 for k in ps.CLASSES})
            self.assertEqual(frames,tuple(pe.evaluation_samples(evaluator,pairs)))
            self.assertNotEqual(frames,tuple(ge.samples(evaluator,pairs)))
            for _,obs,net,_ in frames:
                self.assertEqual(evaluator.ev.measured(net),obs.terminal)
                self.assertEqual(ps.feature(obs),pe.observation_key(obs))
            self.assertEqual(any(r.code_sha256==code.identity for r in archive.rows),
                             group=="development")

    def test_independent_rank_tamper(self):
        code,decoder,obs,pool=witness()
        history=historical()
        baseline,_=decoder.select(obs,pool,"pool_geometry")
        r,d=ps.Decoder(decoder,history).select(obs,pool,"conditional_history")
        evaluator=HistoryEvaluator(code,2)
        with self.assertRaises(ValueError):
            pe.check_selection(evaluator,obs,pool,decoder.geometry.pairs,history,baseline,
                               "conditional_history",r,{**d,"support":99})

    def test_feature_aliases_are_not_identity(self):
        history=pe.train()
        summary=pe.archive_summary(history)
        self.assertGreater(summary["ambiguous_label_buckets"],0)
        self.assertLessEqual(summary["feature_buckets"],27)
        code=Code("alias",2,2,((0,0,1,1),))
        evaluator=HistoryEvaluator(code,2)
        clean=(0,)*6
        logical=(1,0,0,0,0,0)
        obs,_,_=evaluator.unpack_history(clean)
        other,net,_=evaluator.unpack_history(logical)
        self.assertEqual(obs,other)
        self.assertEqual(ps.feature(obs),ps.feature(other))
        self.assertEqual(evaluator.ev.classify(net),"NONTRIVIAL_LOGICAL")

    @unittest.skipUnless(NATIVE,"native joint CLI not built")
    def test_native_reference_persistence_parity(self):
        code,_,t=ge.inventory()[4]
        evaluator=HistoryEvaluator(code,t)
        decoder=geo.Decoder(code,geo.consecutive(code))
        candidate=ps.Decoder(decoder,pe.train())
        for _,obs,_,_ in tuple(pe.evaluation_samples(evaluator,decoder.geometry.pairs))[:8]:
            req=st.prepare(code,obs)
            a=joint.native(req)
            b=joint.reference(req)
            self.assertEqual(a["trace"],b["trace"])
            pa=decoder.pool(obs,req,a)[2]
            pb=decoder.pool(obs,req,b)[2]
            self.assertEqual(pa,pb)
            for policy in ps.POLICIES:
                self.assertEqual(candidate.select(obs,pa,policy),candidate.select(obs,pb,policy))

    @unittest.skipUnless(BATCH,"native batch and Bun required")
    def test_bun_python_batch(self):
        code,_,t=ge.inventory()[4]
        evaluator=HistoryEvaluator(code,t)
        cases=tuple(pe.evaluation_samples(evaluator,geo.consecutive(code).pairs))[:3]
        reqs=tuple((i,st.prepare(code,f[1])) for i,f in enumerate(cases))
        bun,timer,_=lab.previous.previous.runtime()
        work=Counter()
        timing={"reference_ns":0,"python_batch_ns":0,"bun_batch_ns":0}
        traces=lab.previous.previous.batch_traces(reqs,bun,timer,work,timing,"test")
        self.assertEqual(len(traces),3)
        self.assertEqual(work["test_matched_requests"],3)
        self.assertEqual(work["test_python_launches"],1)
        self.assertEqual(work["test_bun_launches"],1)


if __name__=="__main__":
    unittest.main()
