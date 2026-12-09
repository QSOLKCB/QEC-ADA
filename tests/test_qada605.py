# SPDX-License-Identifier: MPL-2.0
from collections import Counter
from fractions import Fraction
import itertools
import json
import os
from pathlib import Path
import random
import unittest
from unittest.mock import patch

from dec import coincidence as c
from dec import glass_box as glass
from dec import observatory as obs
from routing import switchboard as sw
from scripts import qada605_experiment as lab


def brute(values, p):
    present = [(i, v) for i, v in enumerate(values) if v is not None]
    same_column = [(a, b) for a, b in itertools.combinations(present, 2) if (b[0]-a[0]) % p == 0]
    eq = sum(a[1] == b[1] for a, b in same_column)
    words = [(i, values[i:i+3]) for i in range(len(values)-2) if None not in values[i:i+3]]
    distances = [b[0]-a[0] for a,b in itertools.combinations(words, 2) if a[1] == b[1]]
    return len(same_column), eq, len(distances), sum(d % p == 0 for d in distances)


class CoincidenceTests(unittest.TestCase):
    def test_exact_counts(self):
        rng = random.Random(605)
        cases = [(), (0,), (None,)*30, (0,)*30, (0, None, 0, 0, 1),
                 tuple(range(4))*8]
        cases += [tuple(None if rng.randrange(5) == 0 else rng.randrange(4)
                        for _ in range(rng.randrange(40))) for _ in range(100)]
        for stream in cases:
            scan = c.scan(stream, 4)
            observed = [v for v in stream if v is not None]
            all_pairs = list(itertools.combinations(observed, 2))
            self.assertEqual(scan["global_pairs"], len(all_pairs))
            self.assertEqual(scan["global_equal"], sum(a == b for a,b in all_pairs))
            for row in scan["rows"]:
                p = row["period"]
                comparable, equal, repeats, divisible = brute(stream, p)
                self.assertEqual((row["column_pairs"], row["column_equal"], scan["repeat_pairs"],
                                  row["repeat_divisible"]), (comparable, equal, repeats, divisible))
                if comparable >= 8:
                    self.assertEqual(Fraction(row["friedman"]), Fraction(equal, comparable) -
                                     Fraction(scan["global_equal"], scan["global_pairs"]))
                else:
                    self.assertIsNone(row["friedman"])
                if repeats >= 3:
                    self.assertEqual(Fraction(row["kasiski"]), Fraction(p*divisible, repeats)-1)
                else:
                    self.assertIsNone(row["kasiski"])

    def test_null_models(self):
        values = (0, 0, 1, None, 2, 3, 3, None, 0, 1)
        rng = random.Random(42)
        fit = c.markov_fit(values)
        self.assertEqual(fit[1], {0:(0,1,1), 2:(3,), 3:(3,)})
        for _ in range(20):
            shuffled = c.permutation(values, rng)
            self.assertEqual(Counter(shuffled), Counter(values))
            sampled = c.markov_sample(values, fit, rng)
            for variant in (shuffled, sampled):
                self.assertEqual([v is None for v in variant], [v is None for v in values])
            for a,b in zip(sampled, sampled[1:]):
                if a is not None and b is not None and a in fit[1]:
                    self.assertIn(b, fit[1][a])

    def test_ambiguity_and_replay(self):
        # Exact period seven with equal Friedman peaks at 7,14,21.
        seq = (3,0,1,2,0,1,0)*24
        result = c.scan(seq, 4)
        top = c.peak(result, "friedman")
        self.assertEqual({r["period"] for r in result["rows"]
                          if r["friedman"] is not None and Fraction(r["friedman"]) == top}, {7,14,21})
        null = {"permutation": [Fraction(0)]*19, "markov": [Fraction(0)]*19}
        decision = c.decide(result, "friedman", null)
        self.assertEqual(decision["candidate"], 7)
        self.assertEqual(decision["status"], "HARMONIC_CANDIDATE")
        # Fitted Markov null and permutation are reported separately; do not assert detection.
        receipt = c.diagnose(seq, 4)
        self.assertTrue(c.verify(seq, 4, c.canonical(receipt)))
        bad = json.loads(c.canonical(receipt))
        bad["correction_authority"] = True
        bad.pop("receipt_sha256")
        bad["receipt_sha256"] = c.digest(c.canonical(bad))
        with self.assertRaises(ValueError):
            c.verify(seq, 4, c.canonical(bad))
        with self.assertRaises(ValueError):
            c.verify((0,)+seq[1:], 4, c.canonical(receipt))
        constant = c.diagnose((0,)*40, 4)
        self.assertTrue(all(d["candidate"] is None for d in constant["decisions"].values()))
        empty = c.diagnose((None,)*40, 4)
        self.assertTrue(all(d["status"] == "INSUFFICIENT" for d in empty["decisions"].values()))

    def test_refusals_and_holdouts(self):
        for stream,q in (([0],4), ((True,),4), ((4,),4), ((-1,),4), ((1.0,),4),
                         ((0,)*513,4), ((0,),True), ((0,),3)):
            with self.assertRaises(ValueError):
                c.diagnose(stream,q)
        dev = {f[1] for f in lab.FAMILIES if f[0] == "development"}
        hold = {f[1] for f in lab.FAMILIES if f[0] == "holdout"}
        self.assertFalse(dev & hold)
        for i,f in enumerate(lab.FAMILIES):
            values, truth = lab.generate(f,i,0)
            self.assertEqual(len(values),f[5])
            if truth["template"] is not None:
                self.assertEqual(truth["template"].count(f[2]-1),1)
                self.assertEqual(Counter(c.permutation(values, random.Random(1))),Counter(values))

    @unittest.skipUnless(os.environ.get("QADA605_NATIVE"), "native observed-stream gate requires executable")
    def test_native_observation(self):
        path = Path(os.environ["QADA605_NATIVE"]).resolve(strict=True)
        native = glass.Native(path, glass.file_digest(path))
        sources = []
        expected = []
        for epoch in (1,2):
            values = (0,255,7,1,0,255,7,1)
            plan = glass.canonical({"schema": sw.PLAN_SCHEMA,"epoch":epoch,"requests":[
                {"id":i+1,"tick":2*i,"ttl":2,"route":"A","request":glass.request(s).record()}
                for i,s in enumerate(values)]})
            wire = sw.simulate(plan,{2:"drop",5:"duplicate"})
            source = obs.capture(plan,wire,native)
            sources.append(source)
            expected += [0,None,7,1,None,255,7,1]
        sources = tuple(sources)
        full = c.observe(sources,native)
        self.assertEqual(full["diagnostic"]["input"]["slots"], expected)
        self.assertEqual(full["boundaries"],[{"epoch":1,"start":0,"count":8},{"epoch":2,"start":8,"count":8}])
        digit = c.observe(sources,native,3)
        self.assertEqual(digit["diagnostic"]["input"]["slots"],
                         [None if v is None else v//64 for v in expected])
        self.assertTrue(c.verify_observed(sources,native,None,c.canonical(full)))
        forged = json.loads(sources[0].receipt)
        forged["rows"][1]["transport"] = "DELIVERED"
        forged.pop("receipt_sha256")
        forged["receipt_sha256"] = glass.digest(glass.canonical(forged))
        fake = obs.Source(sources[0].plan,sources[0].wire,glass.canonical(forged))
        with self.assertRaises(ValueError):
            c.observe((fake,),native)
        with self.assertRaises(ValueError):
            c.observe(sources,native,True)
        if os.environ.get("QADA605_OBSERVED"):
            with Path(os.environ["QADA605_OBSERVED"]).open("xb") as out:
                out.write(c.canonical({"sources":[{"plan":json.loads(s.plan),"wire":json.loads(s.wire),
                    "receipt":json.loads(s.receipt)} for s in sources],"full":full,"digit":digit}))


if __name__ == "__main__":
    unittest.main()
