# SPDX-License-Identifier: MPL-2.0
import itertools
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import qada202_experiment as exp
import qada202_oracle as ref


class DixonTests(unittest.TestCase):
    def test_conventions_and_nonassociativity(self):
        self.assertEqual((3,1),ref.cd_basis(2,1,2))
        self.assertEqual((6,1),ref.cd_basis(3,1,7))
        self.assertEqual((5,1),ref.cd_basis(3,1,4))
        self.assertNotEqual(*exp.assoc_pair(1,2,4))
        self.assertEqual((0,1),ref.basis_product(40,40))

    def test_zero_divisor_overlapping_support(self):
        a=ref.add(ref.basis(0),ref.basis(40))
        b=ref.add(ref.basis(0),ref.basis(40,-1))
        self.assertEqual([0]*64,ref.mul(a,b))
        self.assertEqual([0]*64,ref.mul(b,a))
        self.assertEqual([i for i,v in enumerate(a) if v],
                         [i for i,v in enumerate(b) if v])
        self.assertNotEqual([0]*64,ref.mul(ref.basis(1),ref.basis(2)))

    def test_signature_kernel_and_single_inverse(self):
        v=ref.add(ref.add(ref.basis(0),ref.basis(1)),ref.basis(2))
        self.assertEqual((0,)*5,ref.signatures(v)[0])
        for i,d in itertools.product(range(64),(1,2)):
            s=ref.signatures(ref.basis(i,d))[0]
            self.assertEqual(d,s[0])
            self.assertEqual(i,sum((s[j]*d%3)*3**(j-1) for j in range(1,5)))

    def test_frozen_protocol_and_seed_controls(self):
        p = exp.protocol()
        self.assertEqual(exp.MIXED_SEED, p["seed"])
        self.assertEqual(exp.SIGNATURE_SEED, p["signature_seed"])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"protocol.json"
            for key in ("seed", "signature_seed"):
                changed = {**p, key: p[key]+"-mutant"}
                raw = exp.canonical(changed)
                path.write_bytes(raw)
                with patch.object(exp, "PROTOCOL", path):
                    with self.assertRaisesRegex(ValueError, "protocol identity"):
                        exp.protocol()
                    # Even if the file pin is incorrectly updated, the seed
                    # constants must match the preregistered fixture.
                    blob = exp.hashlib.sha1(
                        b"blob "+str(len(raw)).encode("ascii")+b"\0"+raw).hexdigest()
                    with patch.object(exp, "PROTOCOL_BLOB", blob):
                        with self.assertRaisesRegex(ValueError, "protocol mismatch"):
                            exp.protocol()

    def test_prospective_inventory(self):
        rows=list(exp.fault_corpus())
        self.assertEqual(1200,len(rows))
        self.assertEqual(1200,len({r[0] for r in rows}))
        self.assertEqual(rows,list(exp.fault_corpus()))
        self.assertTrue(all(a==b for _,c,a,b in rows if c=="clean"))
        self.assertTrue(all(a!=b and all(ref.signatures(x)[0]==ref.signatures(y)[0]
                       for x,y in zip(a,b)) for _,c,a,b in rows if c=="triple_kernel"))

    def test_trace_positive_and_nilpotent_controls(self):
        c=[int(i//8==i%8) for i in range(64)]
        p=ref.add(ref.basis(1),ref.basis(8))
        self.assertEqual(0,ref.observe(p)[3])
        self.assertEqual(2,ref.observe(p)[4])
        self.assertEqual(10,ref.observe(ref.add(c,p))[4])
        self.assertEqual(8,ref.observe(ref.add(c,ref.basis(1)))[4])

    def test_no_launch_invalid_tape(self):
        with patch.object(exp.subprocess,"run") as run, \
                patch.object(exp,"BINARY",Path(__file__)):
            with self.assertRaises(ValueError):
                exp.native("multiply",["1;echo"])
            with self.assertRaises(ValueError):
                exp.native("unknown")
            run.assert_not_called()

    @unittest.skipUnless(exp.BINARY.is_file(),"native Dixon CLI not built")
    def test_native_rejects_malformed_and_overflow(self):
        zero=ref.basis(0,0)
        big=ref.basis(0,1_000_000)
        for row in ("0 "*63,"0 "*129,"1000001 "+"0 "*127,
                    exp.sparse_text(big+ref.basis(0,2)), "1_0 "+"0 "*127):
            with self.subTest(row=row[:40]), self.assertRaises((ValueError,subprocess.CalledProcessError)):
                exp.native("multiply",[row])
        # Narrow only after exact accumulation: one valid product.
        self.assertEqual([tuple(big)],exp.native("multiply",
                         [exp.sparse_text(big+ref.basis(0))]))
        # All terms are large, but the complete product cancels.
        a=ref.add(big,ref.basis(40,1_000_000))
        b=ref.add(big,ref.basis(40,-1_000_000))
        self.assertEqual([tuple(zero)],exp.native("multiply",[exp.sparse_text(a+b)]))

    @unittest.skipUnless(exp.BINARY.is_file(),"native Dixon CLI not built")
    def test_native_signature_and_mask_controls(self):
        self.assertEqual([(10000,10000)],exp.native("signature",["1"+"0"*63]))
        self.assertEqual((63,1<<63,1<<31,1,63,1<<63),exp.native("masks")[-1])

    def test_pair_preflight_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            receipt, observations = root/"receipt", root/"observations"
            observations.write_bytes(b"old")
            with self.assertRaises(FileExistsError):
                exp.publish_many([(observations, b"new"), (receipt, b"receipt")])
            self.assertFalse(receipt.exists())
            self.assertEqual(b"old", observations.read_bytes())
            observations.unlink()
            with self.assertRaises(ValueError):
                exp.publish_many([(receipt, b"one"), (root/"."/"receipt", b"two")])
            with self.assertRaises(FileNotFoundError):
                exp.publish_many([(observations, b"new"), (root/"missing"/"receipt", b"r")])
            self.assertEqual([], list(root.iterdir()))

    def test_pair_link_failure_and_retry(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            receipt, observations = root/"receipt", root/"observations"
            outputs = [(observations, b"observations"), (receipt, b"receipt")]
            link = os.link

            def fail_receipt(source, destination):
                if destination == receipt:
                    raise OSError("injected link failure")
                link(source, destination)

            with patch.object(exp.os, "link", side_effect=fail_receipt):
                with self.assertRaisesRegex(OSError, "injected link failure"):
                    exp.publish_many(outputs)
            self.assertEqual([], list(root.iterdir()))
            exp.publish_many(outputs)
            self.assertEqual(b"receipt", receipt.read_bytes())
            self.assertEqual(b"observations", observations.read_bytes())

    def test_pair_staging_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch.object(exp.os, "fsync", side_effect=[None, OSError("fsync failed")]):
                with self.assertRaisesRegex(OSError, "fsync failed"):
                    exp.publish_many([(root/"observations", b"o"), (root/"receipt", b"r")])
            self.assertEqual([], list(root.iterdir()))

    def test_create_pair_collision_does_not_publish_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            receipt, observations = root/"receipt", root/"observations"
            observations.write_bytes(b"old")
            argv = ["dixon", "create", str(receipt), "--observations", str(observations)]
            with patch.object(sys, "argv", argv), \
                    patch.object(exp, "receipt", return_value=({"sha256": "test"}, {})):
                with self.assertRaises(SystemExit) as caught:
                    exp.main()
            self.assertEqual(1, caught.exception.code)
            self.assertFalse(receipt.exists())
            self.assertEqual(b"old", observations.read_bytes())

    def test_receipt_provenance_does_not_certify_external_checks(self):
        with patch.object(exp, "source", return_value={"commit": "test"}), \
                patch.object(exp, "experiment", return_value=(
                    {"prospective": {"criterion_met": False}}, {"elapsed": 1})):
            receipt, observations = exp.receipt()
        self.assertFalse(receipt["evidence"]["prospective"]["criterion_met"])
        self.assertEqual("passed", receipt["validation"]["native_oracle_conformance"])
        self.assertEqual("not certified by receipt", receipt["validation"]["unit_tests"])
        self.assertEqual("not certified by receipt", receipt["validation"]["spark_proof"])
        self.assertIn("python", observations["environment"])
        self.assertNotIn("environment", receipt)
        body = {k:v for k,v in receipt.items() if k != "sha256"}
        self.assertEqual(exp.sha(exp.canonical(body)), receipt["sha256"])

    def test_replay_rejects_rehashed_forgery(self):
        original={"schema":"qec-ada.qada202.v1","evidence":{"value":1}}
        actual={**original,"sha256":exp.sha(exp.canonical(original))}
        forged={**original,"evidence":{"value":2}}
        forged["sha256"]=exp.sha(exp.canonical(forged))
        with tempfile.TemporaryDirectory() as tmp, \
                patch.object(exp,"receipt",return_value=(actual,{})):
            path=Path(tmp)/"receipt"
            exp.publish(path,exp.canonical(actual))
            self.assertEqual(actual,exp.verify(path))
            with self.assertRaises(FileExistsError):
                exp.publish(path,exp.canonical(forged))
            path.write_bytes(exp.canonical(forged))
            with self.assertRaisesRegex(ValueError,"semantic replay mismatch"):
                exp.verify(path)


if __name__=="__main__":
    unittest.main()
