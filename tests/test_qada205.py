# SPDX-License-Identifier: MPL-2.0
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import qada205_compression as q


class CompressionTests(unittest.TestCase):
    def test_frozen_protocol(self):
        p=q.protocol()
        self.assertEqual(list(q.DENSITIES),p["densities"])
        self.assertEqual(128,p["per_density"])

    def test_canonical_sizes_and_ties(self):
        for n in range(65):
            x=[1]*n+[0]*(64-n)
            sizes=[196,4+4*n,12+3*n]
            for m,size in zip(q.MODES,sizes):
                self.assertEqual(size,len(q.encode(x,m)))
            wire=q.encode(x,"adaptive")
            self.assertEqual(min(sizes),len(wire))
            self.assertEqual(sizes.index(min(sizes)),wire[2])
        self.assertEqual(1,q.encode([1]*8+[0]*56,"adaptive")[2])
        self.assertEqual(0,q.encode([1]*64,"adaptive")[2])

    def test_small_exhaustive_and_boundaries(self):
        for mode in q.MODES:
            self.assertEqual(81,len({q.encode(x,mode) for x in q.exhaustive()}))
        for n in q.DENSITIES:
            x=q.vector(n,1,"test")
            self.assertEqual(n,sum(v!=0 for v in x))
            self.assertEqual(x,q.vector(n,1,"test"))
        self.assertEqual(bytes.fromhex("510101013f000000"),
                         q.encode(q.algebra.basis(63,-1_000_000),"sparse"))
        with self.assertRaises(ValueError):
            q.encode(q.algebra.basis(0,1_000_001),"dense")

    def test_prelaunch_validation(self):
        with patch.object(q.subprocess,"run") as run:
            for mode,rows in (("unknown",["0"]),("dense",["0;echo"]),("dense",[])):
                with self.assertRaises(ValueError):
                    q.native(mode,rows)
            run.assert_not_called()

    @unittest.skipUnless(q.BINARY.is_file(),"native codec not built")
    def test_native_oracle_and_bad_wire(self):
        x=q.algebra.add(q.algebra.basis(0,1),q.algebra.basis(63,-1))
        for mode in q.MODES:
            q.check_codec([x],mode)
        wire=q.encode(x,"sparse")
        duplicate=bytearray(wire)
        duplicate[8]=duplicate[4]
        reverse=wire[:4]+wire[8:12]+wire[4:8]
        explicit_zero=wire[:5]+(1_000_000).to_bytes(3,"big")+wire[8:]
        invalid_value=wire[:5]+(2_000_001).to_bytes(3,"big")+wire[8:]
        invalid_index=wire[:4]+bytes([64])+wire[5:]
        mask=q.encode(x,"masked")
        dense=q.encode(x,"dense")
        cases=[
            ("sparse",wire[:-1]),("sparse",wire+b"\0"),("sparse",bytes(duplicate)),
            ("sparse",reverse),("sparse",explicit_zero),("sparse",invalid_value),
            ("sparse",invalid_index),("sparse",b"\x50"+wire[1:]),
            ("sparse",wire[:1]+b"\x02"+wire[2:]),
            ("sparse",wire[:2]+b"\x03"+wire[3:]),
            ("masked",mask[:3]+b"\x01"+mask[4:]),
            ("masked",mask[:4]+b"\x00"+mask[5:]),
            ("dense",dense[:3]+b"\x03"+dense[4:]),
            ("adaptive",dense),("dense",wire),
        ]
        for mode,raw in cases:
            with self.subTest(mode=mode,raw=raw.hex()[:32]),self.assertRaises(subprocess.CalledProcessError):
                q.native("decode_"+mode,[raw.hex()])

    @unittest.skipUnless(q.BINARY.is_file(),"native codec not built")
    def test_packed_noncanonical_and_overflow(self):
        for mode,row in (("decode_key","4ce3"),("decode_key","ffff"),
                         ("decode_trits","f3"+"00"*12),
                         ("decode_trits","00"*12+"51")):
            with self.subTest(mode=mode,row=row),self.assertRaises(subprocess.CalledProcessError):
                q.native(mode,[row])
        a=q.algebra.basis(0,1_000_000)
        b=q.algebra.basis(0,2)
        for mode in ("scalar","opt"):
            with self.assertRaises(subprocess.CalledProcessError):
                q.native(mode,[q.input_row(a)+q.input_row(b)])
            x=q.algebra.add(a,q.algebra.basis(40,1_000_000))
            y=q.algebra.add(a,q.algebra.basis(40,-1_000_000))
            got,_=q.native(mode,[q.input_row(x)+q.input_row(y)])
            self.assertEqual([q.input_row([0]*64)],got)

    @unittest.skipUnless(q.BINARY.is_file(),"native codec not built")
    def test_native_temporal(self):
        state=[i%3 for i in range(64)]
        rows=q.temporal.observation_rows("quadratic",18)
        obs=q.temporal.apply(rows,state)
        def packed(v):
            return b"".join(q.tomo.pack(v[i:i+9]).to_bytes(2,"big")
                            for i in range(0,162,9)).hex()
        good=packed(obs)
        _,selected=q.temporal.echelon(rows)
        j=next(i for i in range(162) if i not in selected)
        obs[j]=(obs[j]+1)%3
        got,_=q.native("reconstruct",[good,packed(obs)])
        self.assertEqual(["".join(map(str,state)),"INCONSISTENT"],got)

    def test_receipt_replay_and_no_overwrite(self):
        r={"result":"verified"}
        with tempfile.TemporaryDirectory() as tmp,patch.object(q,"receipt",return_value=(r,{})):
            p=Path(tmp)/"receipt.json"
            q.publish_many([(p,q.canonical(r))])
            self.assertEqual(r,q.verify(p))
            with self.assertRaises(FileExistsError):
                q.publish_many([(p,q.canonical({"result":"changed"}))])
            p.write_bytes(q.canonical({"result":"changed"}))
            with self.assertRaisesRegex(ValueError,"semantic replay"):
                q.verify(p)


if __name__=="__main__":
    unittest.main()
