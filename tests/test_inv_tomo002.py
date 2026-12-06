# SPDX-License-Identifier: MPL-2.0
import itertools
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import inv_tomo002 as t
import qada202_oracle as old


class KernelIntersectionTests(unittest.TestCase):
    def test_frozen_source(self):
        self.assertEqual(10,len(t.frozen()))
        self.assertEqual(t.PINNED,t.frozen())
        self.assertEqual(set(t.HISTORICAL_PINNED),set(t.PINNED))
        changed={path for path in t.PINNED
                 if t.PINNED[path]!=t.HISTORICAL_PINNED[path]}
        self.assertEqual({"scripts/qada202_experiment.py","tests/test_qada202.py"},
                         changed)
        self.assertEqual("43b17da6ea202283d6b5d6ed69d7d31b0f29ca9a",
                         t.HISTORICAL_COMMIT)
        self.assertEqual("ddd8decf1de181ad8e075fc921ed5cc26ffca9bd",
                         t.CORRECTIVE_COMMIT)
        # A stale inventory cannot silently qualify the corrected checkout.
        with patch.object(t,"PINNED",t.HISTORICAL_PINNED):
            with self.assertRaisesRegex(ValueError,
                                        "QADA-202 frozen blob changed: scripts/qada202_experiment.py"):
                t.frozen()

    def test_frozen_source_rejects_tampering_and_missing_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for path in t.PINNED:
                target=root/path
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes((ROOT/path).read_bytes())
            with patch.object(t,"ROOT",root):
                self.assertEqual(t.PINNED,t.frozen())
                for path in t.PINNED:
                    target=root/path
                    raw=target.read_bytes()
                    with self.subTest(path=path):
                        target.write_bytes(raw+b"\n")
                        with self.assertRaisesRegex(ValueError,
                                                    "QADA-202 frozen blob changed:"):
                            t.frozen()
                        target.write_bytes(raw)
                target=root/"scripts/qada202_experiment.py"
                target.unlink()
                with self.assertRaises(FileNotFoundError):
                    t.frozen()

    def test_field(self):
        self.assertEqual(6561,len(t.field_control()))
        self.assertEqual(7,t.field_mul(27,3))
        self.assertEqual(5,t.field_mul(54,3))

    def test_rank_and_legacy_compatibility(self):
        self.assertEqual([1,5,5,9,9],
                         [t.rank(tuple(zip(*c))) for c in t.COLS])
        for i,d in itertools.product(range(64),(1,2)):
            x=old.basis(i,d)
            p,b=old.signatures(x)
            self.assertEqual((t.pack(p),t.pack(b),t.pack(p+b[:4])),
                             t.keys(((i,d),))[1:4])

    def test_explicit_kernel_witness(self):
        f=((0,1),(10,1),(20,1))
        self.assertEqual((0,0,0,0),t.keys(f)[:4])
        self.assertNotEqual(0,t.key(f,4))

    def test_bounded_catalog_injective(self):
        all_keys=[t.key(f,4) for w in range(3) for f in t.faults(w)]
        self.assertEqual(8193,len(set(all_keys)))
        self.assertEqual(0,all_keys[0])

    def test_candidate_scope(self):
        self.assertEqual(("NONE",()),t.lookup({},0))
        self.assertEqual(("UNIQUE",[()]),t.lookup({0:[()]},0))
        self.assertEqual("AMBIGUOUS",t.lookup({1:[((0,1),),((1,1),)]},1)[0])
        self.assertEqual(bytes([0,1,1,127]),t.catalog_bytes({1:[((63,2),)]}))

    def test_replay_rejects_rehash(self):
        r={"evidence":1}
        r["sha256"]=t.sha(t.canonical(r))
        forged={"evidence":2}
        forged["sha256"]=t.sha(t.canonical(forged))
        with tempfile.TemporaryDirectory() as tmp,patch.object(t,"receipt",return_value=(r,{})):
            p=Path(tmp)/"receipt.json"
            t.publish(p,t.canonical(r))
            self.assertEqual(r,t.verify(p))
            with self.assertRaises(FileExistsError):
                t.publish(p,t.canonical(forged))
            p.write_bytes(t.canonical(forged))
            with self.assertRaisesRegex(ValueError,"semantic replay"):
                t.verify(p)

    @unittest.skipUnless(t.BINARY.is_file(),"native lab not built")
    def test_native_dense_and_invalid_input(self):
        for m,name in enumerate(t.MODES):
            row="1"+"0"*62+"2"
            self.assertEqual([(t.dense_key(row,m),)],t.native(name,[row]))
        with self.assertRaises(ValueError):
            t.native("quadratic",["3"*64])


if __name__=="__main__":
    unittest.main()
