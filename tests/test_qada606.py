# SPDX-License-Identifier: MPL-2.0
from fractions import Fraction
import itertools
import json
import os
from pathlib import Path
import random
import unittest

from dec import coincidence as c
from dec import spectral_invariant as s
from dec import glass_box as glass
from dec import observatory as obs
from routing import switchboard as sw
from scripts import qada606_experiment as lab


def brute(values):
    n = len(values)
    eq, support, trigram = [0]*n, [0]*n, [0]*n
    circle, mask = [0]*n, [0]*n
    for i,j in itertools.product(range(n), repeat=2):
        a,b = values[i],values[j]
        if a is not None and b is not None:
            mask[(j-i)%n] += 1
            circle[(j-i)%n] += int(a == b)
            if j >= i:
                support[j-i] += 1
                eq[j-i] += int(a == b)
    for i in range(n-2):
        a = values[i:i+3]
        if None in a:
            continue
        for j in range(i,n-2):
            trigram[j-i] += int(a == values[j:j+3])
    return eq,support,trigram,circle,mask


class SpectralInvariantTests(unittest.TestCase):
    def test_exact_lag_counts(self):
        rng = random.Random(606)
        cases = [((),4), ((None,),4), ((0,),4), ((0,None,0,1),4),
                 ((0,)*32,4), ((None,)*32,4), ((0,1,2,3)*12,4)]
        for i in range(1000):
            q = (4,16,256)[i%3]
            cases.append((tuple(None if rng.randrange(4)==0 else rng.randrange(q)
                                for _ in range(rng.randrange(33))),q))
        for values,q in cases:
            state = s.reconstruct(values,q)
            expected = brute(values)
            self.assertEqual(tuple(state[k] for k in ("linear_equal","linear_support",
                "linear_trigram_equal","cyclic_equal","cyclic_support")),expected)
            lab.compare_pooled(state,c.scan(values,q))
            self.assertEqual(state["cyclic_coincidence"],
                             [str(Fraction(a,b)) if b else None for a,b in zip(expected[3],expected[4])])

    def test_fourier_and_mask(self):
        rng = random.Random(6061)
        cases = [((),4), ((None,)*8,4), ((0,)*8,4), ((0,None,0,None),4),
                 ((0,1,2,3)*8,4), (tuple(range(256))*2,256),
                 ((0,)*512,4), ((None,)*512,4)]
        for i in range(30):
            q = (4,16,256)[i%3]
            cases.append((tuple(None if rng.randrange(4)==0 else rng.randrange(q)
                                for _ in range(1+i*3)),q))
        for values,q in cases:
            state = s.reconstruct(values,q)
            lab.compare_power(values,state)
        self.assertEqual(s.powers((0,)*8,4)[0][0],64)
        self.assertEqual(s.powers((None,)*8,4)[0],(0.0,)*8)
        # Periodic mask alone has spectral structure; not an independent signal.
        a,b = s.powers((0,None,0,None),4)
        self.assertEqual(a,b)
        self.assertNotEqual(a[2],0)

    def test_cyclic_alias_and_nonwrapping(self):
        # Cyclic shift preserves power but changes linear boundary semantics.
        a,b = (0,0,1,1), (1,0,0,1)
        sa,sb = s.reconstruct(a,4),s.reconstruct(b,4)
        self.assertEqual(sa["cyclic_equal"],sb["cyclic_equal"])
        self.assertNotEqual(sa["linear_equal"],sb["linear_equal"])
        self.assertNotEqual(s.diagnose(a,4)["input_sha256"],s.diagnose(b,4)["input_sha256"])
        # Equal pooled statistics are not evidence of equal per-column mean.
        self.assertEqual(s.reconstruct((0,None,0),4)["linear_support"],[2,0,1])

    def test_replay_and_bounds(self):
        values = (0,None,1,1,2,3)*10
        receipt = s.diagnose(values,4)
        self.assertTrue(s.verify(values,4,c.canonical(receipt)))
        forged = json.loads(c.canonical(receipt))
        forged["spectral"]["independent_significance"] = True
        forged.pop("receipt_sha256")
        forged["receipt_sha256"] = c.digest(c.canonical(forged))
        with self.assertRaises(ValueError):
            s.verify(values,4,c.canonical(forged))
        with self.assertRaises(ValueError):
            s.verify(values[::-1],4,c.canonical(receipt))
        for v,q in (((True,),4),((4,),4),((0,)*513,4),([0],4),((0,),3)):
            with self.assertRaises(ValueError):
                s.diagnose(v,q)

    def test_preserved_owner_outcomes(self):
        owner = json.loads(lab.OWNER.read_text())
        sums = {m:{} for m in c.METHODS}
        for families in owner["counts"].values():
            for methods in families.values():
                for m,counts in methods.items():
                    for k,v in counts.items():
                        sums[m][k] = sums[m].get(k,0)+v
        self.assertEqual(sums["friedman"],{"CORRECT":16,"TRUE_NEGATIVE":44})
        self.assertEqual(sums["kasiski"],{"CORRECT":15,"TRUE_NEGATIVE":39,
                                          "FALSE_ALARM":1,"MISSED":1,"INSUFFICIENT":4})

    @unittest.skipUnless(os.environ.get("QADA606_NATIVE"), "native gate requires executable")
    def test_native_observation(self):
        path = Path(os.environ["QADA606_NATIVE"]).resolve(strict=True)
        native = glass.Native(path,glass.file_digest(path))
        sources = []
        for epoch in (1,2):
            plan = glass.canonical({"schema":sw.PLAN_SCHEMA,"epoch":epoch,"requests":[
                {"id":i+1,"tick":2*i,"ttl":2,"route":"A","request":glass.request(v).record()}
                for i,v in enumerate((0,255,7,1,0,255,7,1))]})
            wire = sw.simulate(plan,{2:"drop",5:"duplicate"})
            sources.append(obs.capture(plan,wire,native))
        sources = tuple(sources)
        full = s.observe(sources,native)
        digit = s.observe(sources,native,3)
        expected = (0,None,7,1,None,255,7,1)*2
        self.assertEqual(full["spectral"]["input"]["slots"],list(expected))
        self.assertEqual(digit["spectral"]["input"]["slots"],
                         [None if v is None else v//64 for v in expected])
        lab.compare_pooled(full["spectral"]["representation"],full["coincidence"]["diagnostic"]["scan"])
        lab.compare_power(expected,full["spectral"]["representation"])
        self.assertTrue(s.verify_observed(sources,native,None,c.canonical(full)))
        with self.assertRaises(ValueError):
            s.verify_observed(sources,native,3,c.canonical(full))
        if os.environ.get("QADA606_OBSERVED"):
            with Path(os.environ["QADA606_OBSERVED"]).open("xb") as out:
                out.write(c.canonical({"sources":[{"plan":json.loads(x.plan),"wire":json.loads(x.wire),
                    "receipt":json.loads(x.receipt)} for x in sources],"full":full,"digit":digit}))


if __name__ == "__main__":
    unittest.main()
