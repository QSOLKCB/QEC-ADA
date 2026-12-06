# SPDX-License-Identifier: MPL-2.0
import itertools
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import qada203_network as q


class HilbertTests(unittest.TestCase):
    def test_protocol(self):
        self.assertEqual(1024,q.protocol()["cycles"])
        self.assertEqual(199,len(q.clock_oracle()))

    def test_reference_routes_and_detour(self):
        g=q.Graph()
        for s,t in itertools.product(range(64),repeat=2):
            r=g.route(3,s,t)
            self.assertEqual((s^t).bit_count(),len(r[3])-1)
            self.assertEqual(sum(a+1 for a in range(6) if (s^t)&(1<<a)),r[1])
        g.command("G 0 1 0")
        self.assertEqual("GREEDY_BLOCKED",g.route(0,0,1)[0])
        self.assertEqual("GREEDY_BLOCKED",g.route(1,0,1)[0])
        self.assertEqual((0,2,3,1),g.route(3,0,1)[3])
        self.assertEqual((1,0),g.route(3,1,0)[3])

    def test_unreachable_and_zero_mask(self):
        g=q.Graph()
        g.configure(31,2,q.FULL)
        self.assertEqual("UNREACHABLE",g.route(2,0,32)[0])
        g.configure(63,2,"0"*64)
        self.assertEqual("BLOCKED",g.route(2,0,0)[0])

    def test_stale_and_forged_admission(self):
        g=q.Graph()
        data=q.payload(1)
        g.command("D 2 0 1")
        g.command("G 0 1 0")
        self.assertEqual("INVALID_PATH",g.command("A 1 "+data))
        g.command("G 0 1 1")
        g.command("T 0 1 4 3 0 1 0 1")
        self.assertEqual("INVALID_PATH",g.command("A 1 "+data))
        g.command("D 2 0 1")
        self.assertEqual("ACCEPTED",g.command("A 1 "+data))
        self.assertEqual("DUPLICATE_OR_STALE",g.command("A 1 "+data))
        self.assertEqual("RELEASED "+data,g.command("F 1"))
        self.assertEqual("UNKNOWN",g.command("F 1"))
        self.assertEqual((3712,0,0,384,0,0,1,0,0),g.stats())

    def test_coverage_partition_and_signed_alias(self):
        g=q.Graph()
        g.command("G 0 1 0")
        self.assertEqual((3712,1,0,383),g.stats()[:4])
        self.assertEqual(4096,sum(g.stats()[:4]))
        f=((0,1),(10,1),(20,1))
        self.assertEqual(0,q.tomo.key(f,3))
        self.assertNotEqual(0,q.tomo.key(f,4))

    def test_invalid_input_before_launch(self):
        with patch.object(q.subprocess,"run") as run:
            with self.assertRaises(ValueError):
                q.native("session",["R 0 0 1;echo"])
            with self.assertRaises(ValueError):
                q.native("unknown")
            run.assert_not_called()

    @unittest.skipUnless(q.BINARY.is_file(),"native Hilbert lab not built")
    def test_native_clock_and_invalid_commands(self):
        self.assertEqual(q.clock_oracle(),q.native("clocks"))
        for cmd in ("R 2 64 0","R 5 0 1","C 64 2 "+q.FULL,"C 63 0 "+q.FULL,
                    "C 63 2 "+"1"*63,"G 0 0 1","R 2 0 1 extra","A 0 "+q.payload(1)):
            with self.subTest(cmd=cmd),self.assertRaises(subprocess.CalledProcessError):
                q.native("session",[cmd])

    @unittest.skipUnless(q.BINARY.is_file(),"native Hilbert lab not built")
    def test_native_adversarial_admission(self):
        data=q.payload(1)
        tape=["D 2 0 1","G 0 1 0","A 1 "+data,"G 0 1 1",
              "T 0 1 4 3 0 1 0 1","A 1 "+data,"D 2 0 1","A 1 "+data,
              "G 0 1 0","F 1","F 1","S","U"]
        expected,_=q.compare(tape)
        self.assertEqual("INVALID_PATH",expected[2])
        self.assertEqual("INVALID_PATH",expected[5])
        self.assertEqual("ACCEPTED",expected[7])
        self.assertEqual("RELEASED "+data,expected[9])
        self.assertEqual("0"*4096,expected[-1])
        with self.assertRaises(subprocess.CalledProcessError):
            q.native("session",["D 2 0 0","A 1 "+data,"C 63 2 "+q.FULL])

    def test_replay_rejects_changed_receipt(self):
        original={"schema":"qec-ada.qada203.receipt.v1","result":"verified"}
        forged={**original,"result":"forged"}
        with tempfile.TemporaryDirectory() as tmp,patch.object(q,"receipt",return_value=(original,{})):
            p=Path(tmp)/"receipt"
            q.publish_many([(p,q.canonical(original))])
            self.assertEqual(original,q.verify(p))
            with self.assertRaises(FileExistsError):
                q.publish_many([(p,q.canonical(forged))])
            p.write_bytes(q.canonical(forged))
            with self.assertRaisesRegex(ValueError,"semantic replay"):
                q.verify(p)


if __name__=="__main__":
    unittest.main()
