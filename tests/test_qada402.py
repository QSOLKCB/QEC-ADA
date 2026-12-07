# SPDX-License-Identifier: MPL-2.0
from itertools import product
from pathlib import Path
from random import Random
import subprocess
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/"scripts"))
from dec.interface import Code,syndrome
from dec.joint import Request,prepare,reference,native,BINARY,messages,unpack
from dec.joint_search import Decoder,affine,affine_candidates
from dec.evaluator import Evaluator
from dec.models import fixed
import qada402_qualify as lab


class JointTests(unittest.TestCase):
    def test_protocol(self):
        self.assertEqual([c.name for c in lab.inventory()],lab.protocol()["models"])

    def test_joint_prior_exchange(self):
        # Two single-site parity factors, not an admitted stabilizer code.
        # Extrinsic X-factor message changes when Z information is present.
        a=Request(2,((2,),(1,)),(1,1),((0,6,6,6),),1)
        b=Request(2,((2,),(1,)),(1,1),((0,6,6,12),),1)
        self.assertEqual(messages(a,reference(a)["trace"][4])[0],(57,0,63,0))
        self.assertEqual(messages(b,reference(b)["trace"][4])[0],(57,0,63,6))

    def test_brute_check_messages(self):
        rng=Random(402)
        for p in (2,3):
            q=p*p
            for _ in range(32):
                d=rng.randrange(1,5)
                row=tuple(rng.randrange(1,q) for _ in range(d))
                target=rng.randrange(p)
                priors=[]
                for _ in range(d):
                    costs=tuple(rng.randrange(32) for _ in range(q))
                    priors.append(tuple(x-min(costs) for x in costs))
                req=Request(p,(row,),(target,),tuple(priors),1)
                actual=messages(req,reference(req)["trace"][5])
                for i,k in enumerate(row):
                    other=[j for j in range(d) if j!=i]
                    vals=[]
                    for s in range(q):
                        found=[]
                        for a in product(range(q),repeat=len(other)):
                            assignments=dict(zip(other,a))
                            assignments[i]=s
                            residue=sum((row[j]//p)*(v//p)+(row[j]%p)*(v%p)
                                        for j,v in assignments.items())%p
                            if residue==target:
                                found.append(sum(priors[j][assignments[j]] for j in other))
                        vals.append(min(found,default=1_000_000))
                    self.assertEqual(actual[i],tuple(min(63,v-min(vals)) for v in vals))

    def test_affine_and_contradiction(self):
        for p in (2,3):
            rows=((1,1,0),(0,1,1))
            for target in product(range(p),repeat=2):
                plan=affine(rows,target,p,(2,0,1))
                got=set(affine_candidates(plan,(0,0,0),p))
                expect={v for v in product(range(p),repeat=3)
                        if tuple(sum(a*b for a,b in zip(r,v))%p for r in rows)==target}
                self.assertEqual(got,expect)
        self.assertIsNone(affine(((1,),(1,)),(0,1),2,(0,)))

    def test_joint_beyond_radius_one(self):
        code=Code("two-singletons",3,2,((1,0,0,0),(0,1,0,0)))
        result,detail=Decoder(code).decode((1,2),backend="reference")
        self.assertEqual(result.status,"FOUND")
        self.assertEqual(result.correction,(0,0,2,1))
        self.assertEqual(sum(bool(s) for s in (result.correction[2:])),2)
        self.assertEqual(Decoder(code).radius.decode((1,2)).status,"NO_REPRESENTATIVE")
        lab.check_search(code,(1,2),prepare(code,(1,2)),result,detail["search"],Evaluator(code))

    def test_coset_ambiguity_and_degeneracy(self):
        code=Code("logical-site",2,2,((0,0,1,0),))
        priors=((0,6,6,6),(0,0,0,0))
        r,detail=Decoder(code).decode((1,),priors=priors,backend="reference")
        self.assertEqual(r.status,"AMBIGUOUS")
        self.assertIsNone(r.correction)
        self.assertGreater(len(detail["search"]["best_cosets"]),1)
        code=Code("one-stabilizer",2,1,((0,1),))
        r,detail=Decoder(code).decode((1,),priors=((0,0,0,0),),backend="reference")
        self.assertEqual(r.status,"FOUND")
        self.assertEqual(len(detail["search"]["best_cosets"]),1)

    def test_radius_ambiguity_not_hidden(self):
        code=Code("paired-check",2,2,((0,0,1,1),))
        decoder=Decoder(code)
        self.assertEqual(decoder.radius.decode((1,)).status,"AMBIGUOUS")
        r,detail=decoder.decode((1,),backend="reference")
        self.assertEqual(r.status,"AMBIGUOUS")
        offered={v for name,v,ok in detail["search"]["attempts"]
                 if name.startswith("radius_one:") and ok}
        self.assertEqual(offered,{(1,0,0,0),(1,0,1,0),
                                  (0,1,0,0),(0,1,0,1)})

    def test_mixed_code_and_exact_weighted(self):
        code=fixed()
        r,_=Decoder(code).decode((0,0,0,0),backend="reference")
        self.assertEqual(r.correction,(0,)*10)
        code=Code("weighted",2,2,((0,0,1,0),))
        priors=((0,6,6,1),(0,6,6,6))
        table=lab.exact_weighted(code,priors)
        r=lab.exact_result(code,(1,),table)
        self.assertEqual(r.correction,(1,0,1,0))
        self.assertEqual(table[(1,)][0],1)

    def test_refusal_and_input_validation(self):
        code=Code("contradictory",3,1,((1,0),(1,0)))
        r,_=Decoder(code).decode((1,2),backend="reference")
        self.assertEqual((r.status,r.correction),("UNRESOLVED",None))
        for args in ((True,((1,),),(0,),((0,)*4,),1),
                     (2,((4,),),(0,),((0,)*4,),1),
                     (2,((1,),),(0,),((1,)*4,),1),
                     (2,((1,),),(0,),((0,)*4,),7)):
            with self.assertRaises(ValueError):
                Request(*args)

    @unittest.skipUnless(BINARY.is_file(),"native joint CLI not built")
    def test_native_trace(self):
        for p in (2,3):
            q=p*p
            priors=((0,)+(6,)*(q-1),)*3
            for s in product(range(p),repeat=2):
                r=Request(p,((1,p,1),(p+1,0,q-1)),s,priors,3)
                self.assertEqual(native(r)["trace"],reference(r)["trace"])
            r=Request(p,((0,0,0),),(1,),priors,2)
            self.assertEqual(native(r)["trace"],reference(r)["trace"])
        r=Request(2,((2,),(1,)),(1,1),((0,6,6,6),),1)
        self.assertEqual(native(r)["trace"],reference(r)["trace"])

    @unittest.skipUnless(BINARY.is_file(),"native joint CLI not built")
    def test_native_malformed(self):
        for data in ("4\n0\n00060606\n","1\n2\n00060606\n",
                     "1\n0\n01060606\n","1\n0\n00060606\nextra\n"):
            r=subprocess.run([str(BINARY),"2","1","1","1"],input=data,text=True,
                             capture_output=True,timeout=10)
            self.assertNotEqual(r.returncode,0)


if __name__=="__main__":
    unittest.main()
