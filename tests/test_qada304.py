# SPDX-License-Identifier: MPL-2.0
import itertools
import json
from fractions import Fraction as F
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import qada304_hidden_state as lab


class HiddenStateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.train = lab.training(lab.archive.history_records())
        cls.models,cls.exact = lab.fit(cls.train)

    def test_forward_matches_independent_path_enumeration(self):
        initial = (F(1,3),F(2,3))
        transition = ((F(3,4),F(1,4)),(F(1,5),F(4,5)))
        emission = ((F(2,3),F(1,3)),(F(1,7),F(6,7)))
        for n in range(1,6):
            for obs in itertools.product((0,1),repeat=n):
                total = F(0)
                for path in itertools.product((0,1),repeat=n):
                    weight = initial[path[0]]
                    for t,state in enumerate(path):
                        weight *= emission[state][obs[t]]
                        if t:
                            weight *= transition[path[t-1]][state]
                    total += weight
                self.assertEqual(lab.forward(initial,transition,emission,obs),total)

    def test_training_and_evaluation_groups_separate(self):
        trials = lab.cohort()
        self.assertEqual(len(trials),192)
        self.assertEqual(len({r["id"] for r in trials}),192)
        self.assertFalse({r["id"] for r in trials}&{r["id"] for r in self.train})
        self.assertEqual(sum(r["truth"]==lab.UNKNOWN for r in trials),64)
        unseen = {r["family"] for r in trials if r["truth"]==lab.UNKNOWN}
        self.assertTrue(unseen.isdisjoint(lab.LABELS))
        self.assertEqual({r["family"] for r in trials if r["truth"]!=lab.UNKNOWN},
                         set(lab.LABELS))
        bad = lab.archive.history_records()
        bad[0]["label"]="forged"
        with self.assertRaises(ValueError):
            lab.training(bad)

    def test_model_probabilities_and_independent_counts(self):
        for label,model in self.models.items():
            rows = [r for r in self.train if r["label"]==label]
            for field in ("frequency","markov_initial","hmm_initial"):
                self.assertEqual(sum(model[field]),1)
                self.assertTrue(all(p>0 for p in model[field]))
            for field in ("markov_transition","hmm_transition","hmm_emission"):
                for row in model[field]:
                    self.assertEqual(sum(row),1)
                    self.assertTrue(all(p>0 for p in row))
            zeros = sum(r["observed"].count("0") for r in rows)
            self.assertEqual(model["frequency"][0],F(zeros+1,64*12+2))
            for h in (0,1):
                selected = [int(o) for r in rows for x,o in zip(r["latent"],r["observed"])
                            if int(x)==h]
                self.assertEqual(model["hmm_emission"][h][1],
                                 F(sum(selected)+1,len(selected)+2))

    def test_abstention_and_invalid_observations(self):
        tape = "0"*12
        missing = lab.predict(self.models,{},tape,"exact")
        self.assertEqual(missing["reason"],"NO_HISTORY")
        self.assertEqual(missing["decision"],lab.UNKNOWN)
        collision = lab.predict(self.models,{tape:{"period2":60,"iid":1}},tape,"exact")
        self.assertEqual(collision["reason"],"AMBIGUOUS_HISTORY")
        self.assertEqual(collision["decision"],lab.UNKNOWN)
        self.assertEqual(collision["authority"],"NONE")
        for bad in ("0"*11,"0"*13,"2"*12,None):
            with self.assertRaises(ValueError):
                lab.predict(self.models,self.exact,bad,"hmm")
        with self.assertRaises(ValueError):
            lab.forward((F(1,2),)*2,((F(1,2),)*2,)*2,((F(1,2),)*2,)*2,())

    def test_full_matched_metrics(self):
        result = lab.analyze(self.train,"0"*64)
        self.assertEqual(len(result["outcomes"]),4*192)
        for method,report in result["metrics"].items():
            aggregate = report["aggregate"]
            self.assertEqual(aggregate["total"],192)
            self.assertEqual(aggregate["known"],128)
            self.assertEqual(aggregate["unseen"],64)
            self.assertEqual(sum(sum(row.values()) for row in aggregate["confusion"].values()),192)
            self.assertEqual(sum(b["count"] for b in aggregate["known_calibration_bins"]),128)
            self.assertEqual(sum(g["total"] for g in report["groups"].values()),192)
            self.assertGreaterEqual(aggregate["known_logloss_sum_micro"],0)
        for outcome in result["outcomes"]:
            p = outcome["prediction"]
            self.assertEqual(sum(F(*x) for x in p["posterior"]),1)
            self.assertEqual(p["authority"],"NONE")

    def test_metrics_missing_class_and_known_loss(self):
        p = {"decision":"period2","posterior":(F(1,4),)*4,
             "reason":"CLASSIFIED","authority":"NONE"}
        known = lab.metrics([("period2",p)])
        self.assertEqual(known["known_brier_sum_micro"],750000)
        self.assertEqual(known["known_logloss_sum_micro"],1386294)
        unknown = lab.metrics([(lab.UNKNOWN,p)])
        self.assertIsNone(unknown["known_brier_sum_micro"])
        self.assertIsNone(unknown["known_logloss_sum_micro"])

    def test_receipt_replay_and_rehashed_tamper(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/"receipt.json"
            digest = lab.create(path)
            raw = path.read_bytes()
            self.assertEqual(lab.verify(path),digest)
            with self.assertRaises(FileExistsError):
                lab.create(path)
            self.assertEqual(path.read_bytes(),raw)
            record = json.loads(raw)
            self.assertEqual(record["provenance"]["commit"],lab.git_id("HEAD"))
            record["result"]["metrics"]["hmm"]["aggregate"]["correct_classified"] = -1
            record["result_sha256"] = lab.sha(lab.canonical(record["result"]))
            path.write_bytes(lab.canonical(record))
            with self.assertRaisesRegex(ValueError,"semantic replay"):
                lab.verify(path)


if __name__=="__main__":
    unittest.main()
