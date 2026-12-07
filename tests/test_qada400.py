# SPDX-License-Identifier: MPL-2.0
from dataclasses import FrozenInstanceError, replace
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/"scripts"))
from dec.interface import Code,Result,syndrome,validate_result
from dec.models import fixed,inventory,toric
from dec.reference import PreparedDecoder,radius_candidates,reference_syndrome
from dec.evaluator import Evaluator
from dec.baselines import BinaryBaseline
from dec.native import BINARY,CLASSIFIER,native_batch,binary_classify
import qada400_qualify as lab


class InterfaceTests(unittest.TestCase):
    def test_frozen_protocol_and_models(self):
        lab.protocol()
        self.assertEqual([c.name for c in inventory()],lab.protocol()["models"])
        self.assertEqual([c.logical_sites for c in inventory()],[1,1,1,2,1,2,2,2])
        with self.assertRaises(FrozenInstanceError):
            fixed().n=6
        for args in (("bad",2,1,((1,0),(0,1))),("bad",3,1,((3,0),)),
                     ("bad",2,True,((1,0),)),("bad",2,1,([1,0],))):
            with self.assertRaises(ValueError):
                Code(*args)

    def test_sign_and_model_binding(self):
        code=fixed()
        decoder=PreparedDecoder(code,"radius_one")
        for error in radius_candidates(code):
            target=syndrome(code,error)
            result=decoder.decode(target)
            self.assertEqual(result.status,"FOUND")
            self.assertEqual(syndrome(code,result.correction),tuple(-x%3 for x in target))
            self.assertEqual(Evaluator(code).evaluate(error,target,result)[0],
                             "STABILIZER_EQUIVALENT_SUCCESS")
        result=decoder.decode((0,)*4)
        with self.assertRaises(ValueError):
            validate_result(fixed("other"),(0,)*4,result)
        with self.assertRaises(ValueError):
            validate_result(code,(0,)*4,replace(result,status="AMBIGUOUS"))
        with self.assertRaises(ValueError):
            decoder.decode((True,0,0,0))
        with self.assertRaises(ValueError):
            validate_result(code,(0,)*4,replace(result,syndrome=(False,0,0,0)))

    def test_zero_syndrome_logical_not_success(self):
        code=Code("one-logical",2,2,((1,0,0,0),))
        target=(0,)
        result=PreparedDecoder(code,"exact_small").decode(target)
        outcome,residual=Evaluator(code).evaluate((0,1,0,0),target,result)
        self.assertEqual(outcome,"NONTRIVIAL_LOGICAL")
        self.assertEqual(residual,(0,1,0,0))
        refused=Result(code.identity,"test",target,"AMBIGUOUS",None)
        self.assertEqual(Evaluator(code).evaluate((0,)*4,target,refused),
                         ("DETECTED_UNRESOLVED",None))

    def test_exact_oracle_independent_minima_and_cosets(self):
        code=inventory()[3]
        decoder=PreparedDecoder(code,"exact_small")
        # Independent exhaustive reference: literal coefficient enumeration
        # and direct CSS parity, not decoder basis/reduction.
        stab={tuple(a*v for v in (1,)*4)+tuple(b*v for v in (1,)*4)
              for a,b in product(range(2),repeat=2)}
        for target in product(range(2),repeat=2):
            candidates=[e for e in product(range(2),repeat=8)
                        if (sum(e[4:])%2,sum(e[:4])%2)==target]
            w=lambda e:sum(bool(e[i] or e[i+4]) for i in range(4))
            low=min(map(w,candidates))
            best=[e for e in candidates if w(e)==low]
            first=min(best)
            conflict=any(tuple(a^b for a,b in zip(first,e)) not in stab for e in best)
            result=decoder.decode(target)
            self.assertEqual(result.status,"AMBIGUOUS" if conflict else "FOUND")
            self.assertEqual(result.correction,None if conflict else first)

    def test_configurable_whole_code_refusal_and_toric_alias(self):
        code=inventory()[2]
        d=PreparedDecoder(code,"config_radius_one")
        for target in product(range(3),repeat=1):
            self.assertEqual(d.decode(target).status,"CODE_REFUSED")
        code=toric(2,2)
        d=PreparedDecoder(code,"radius_one")
        self.assertTrue(any(d.decode(syndrome(code,e)).status=="AMBIGUOUS"
                            for e in radius_candidates(code)))
        with self.assertRaises(ValueError):
            PreparedDecoder(code,"exact_small")
        self.assertEqual(d.decode((1,)+(0,)*(len(code.rows)-1)).status,"NO_REPRESENTATIVE")

    def test_binary_baselines_syndrome_only(self):
        for code in (inventory()[3],inventory()[4]):
            for policy in ("phase1i","qada104"):
                d=BinaryBaseline(code,policy)
                for e in list(radius_candidates(code))[:8]:
                    target=syndrome(code,e)
                    r=d.decode(target)
                    self.assertEqual(validate_result(code,target,r),r)
                    if r.status=="FOUND":
                        self.assertEqual(syndrome(code,r.correction),target)

    def test_native_prelaunch_refuses_invalid(self):
        with patch("dec.native.subprocess.run") as run:
            for targets in ([],[(0,)],[(0,0,0,True)]):
                with self.assertRaises(ValueError):
                    native_batch(fixed(),targets)
            run.assert_not_called()

    @unittest.skipUnless(BINARY.is_file(),"native decoder CLI not built")
    def test_native_lookup_parity(self):
        for code in inventory():
            if code.p!=3:
                continue
            targets=sorted({syndrome(code,e) for e in radius_candidates(code)})
            if not code.name.startswith("toric"):
                targets=list(product(range(3),repeat=len(code.rows)))
            else:
                targets.append((1,)+(0,)*(len(code.rows)-1))
            d=PreparedDecoder(code,"config_radius_one" if code.name.startswith("config-")
                              else "radius_one")
            for target,result in zip(targets,native_batch(code,targets)):
                expected=d.decode(target)
                self.assertEqual((result.status,result.correction),
                                 (expected.status,expected.correction))
        bad=subprocess.run([str(BINARY),"fixed"],input=b"000x\n",
                           capture_output=True,timeout=10)
        self.assertNotEqual(bad.returncode,0)

    @unittest.skipUnless(CLASSIFIER.is_file(),"native binary classifier not built")
    def test_native_binary_classifier(self):
        for code in (inventory()[3],inventory()[4]):
            evaluator=Evaluator(code)
            for e in list(radius_candidates(code))+[code.rows[0],(0,)*(2*code.n)]:
                self.assertEqual(binary_classify(code,e),evaluator.classify(e))

    def test_receipt_no_overwrite_and_rehashed_tamper(self):
        snapshot=lab.source_snapshot()
        result={"status":"test"}
        def experiment(_):
            return {"result":dict(result),"result_sha256":lab.sha(lab.canonical(result)),
                    "observations":{"elapsed_ns":1}}
        with tempfile.TemporaryDirectory() as tmp,patch.object(lab,"experiment",side_effect=experiment):
            path=Path(tmp)/"receipt.json"
            digest=lab.create(path)
            raw=path.read_bytes()
            self.assertEqual(lab.verify(path),digest)
            with self.assertRaises(FileExistsError):
                lab.create(path)
            self.assertEqual(path.read_bytes(),raw)
            record=json.loads(raw)
            self.assertEqual(record["provenance"]["commit"],snapshot["commit"])
            record["result"]["status"]="forged"
            record["result_sha256"]=lab.sha(lab.canonical(record["result"]))
            path.write_bytes(lab.canonical(record))
            with self.assertRaisesRegex(ValueError,"semantic replay"):
                lab.verify(path)


if __name__=="__main__":
    unittest.main()
