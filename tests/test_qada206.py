# SPDX-License-Identifier: MPL-2.0
from contextlib import closing
import multiprocessing
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import qada206_integrated as q
import qada206_journal as j


def die_before_commit(path):
    # Actual process death after a write in an uncommitted transaction.
    with closing(j.open_existing(path)) as c:
        c.execute("BEGIN IMMEDIATE")
        c.execute("UPDATE jobs SET result=?,result_sha=? WHERE id=1",
                  (b"not committed",j.digest(b"not committed")))
        os._exit(73)


class IntegratedTests(unittest.TestCase):
    def test_protocol_and_released_kernel(self):
        self.assertEqual(100,q.protocol()["per_class"])
        self.assertEqual(9,len(q.original_kernel()))

    def test_bridge_and_fault_cohort(self):
        b=q.bridge_controls()
        self.assertEqual("guard",b["guard"]["result"]["status"])
        self.assertFalse(b["continue"]["result"]["authorization_granted"])
        records=q.corpus(b)
        self.assertEqual(1200,len(records))
        self.assertEqual(records,q.corpus(b))
        for kind,index in (("combined_kernel",1),("quadratic_kernel",2)):
            group=[r for r in records if r["class"]==kind]
            self.assertTrue(all(r["initial"]!=r["expected"] and
                               r["result"][index]=="0" and
                               r["result"][4]=="1" for r in group))
        self.assertTrue(all(r["result"].endswith(" REFUSED") for r in records
                            if r["class"] in ("persistent","checkpoint","blocked","guard")))

    def test_independent_toric_reference(self):
        fixture=q.json.loads((ROOT/"fixtures/qutrit-css-decoupling-v1.json").read_bytes())
        rows=["0"*36]
        for i in range(36):
            for d in ("1","2"):
                rows.append("0"*i+d+"0"*(35-i))
        tape=("\n".join(rows)+"\n").encode()
        self.assertEqual([q.oracle(r)[:18] for r in rows],
            q.legacy.expected_output(tape,3,3,fixture).decode().splitlines())

    def test_journal_monotonic_and_immutable(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"journal.sqlite3"
            j.provision(p,"binding")
            with self.assertRaises(FileExistsError):
                j.provision(p,"binding")
            with closing(j.open_existing(p)) as c:
                with self.assertRaises(ValueError):
                    j.stage(c,"binding",2,b"b")
                self.assertEqual("STAGED",j.stage(c,"binding",1,b"a"))
                with self.assertRaises(ValueError):
                    j.stage(c,"binding",2,b"b")
                with self.assertRaises(ValueError):
                    j.stage(c,"binding",1,b"changed")
                with self.assertRaises(ValueError):
                    j.finish(c,"wrong",1,b"a",b"result")
                with self.assertRaises(ValueError):
                    j.finish(c,"binding",1,b"changed",b"result")
                with self.assertRaises(InterruptedError):
                    j.finish(c,"binding",1,b"a",b"result",interrupt=True)
                self.assertEqual(1,j.audit(c,"binding",[(b"a",b"result")],True))
            with closing(j.open_existing(p)) as c:
                self.assertEqual("COMMITTED",j.finish(c,"binding",1,b"a",b"result"))
                self.assertEqual("EXISTING",j.finish(c,"binding",1,b"a",b"result"))
                j.audit(c,"binding",[(b"a",b"result")])
                # An internally rehashed forgery is not semantic evidence.
                c.execute("UPDATE jobs SET result=?,result_sha=? WHERE id=1",
                          (b"forged",j.digest(b"forged")))
                with self.assertRaises(ValueError):
                    j.audit(c,"binding",[(b"a",b"result")])
            with self.assertRaises(FileNotFoundError):
                j.open_existing(Path(tmp)/"missing.sqlite3")

    def test_explicit_init_and_missing_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"journal.sqlite3"
            records=[(b"snapshot",b"result")]
            with self.assertRaisesRegex(ValueError,"missing journal"):
                q.persist("resume",p,"binding",records)
            self.assertFalse(p.exists())
            first,_=q.persist("init",p,"binding",records)
            self.assertEqual({"STAGED":1,"COMMITTED":1},first)
            with self.assertRaisesRegex(ValueError,"already exists"):
                q.persist("init",p,"binding",records)
            replay,_=q.persist("resume",p,"binding",records)
            self.assertEqual({"EXISTING":2},replay)

    def test_actual_process_death_and_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"journal.sqlite3"
            j.provision(p,"binding")
            with closing(j.open_existing(p)) as c:
                j.stage(c,"binding",1,b"a")
            proc=multiprocessing.get_context("spawn").Process(target=die_before_commit,args=(p,))
            proc.start()
            proc.join(15)
            if proc.is_alive():
                proc.kill()
                proc.join()
                self.fail("crash control did not terminate")
            self.assertEqual(73,proc.exitcode)
            with closing(j.open_existing(p)) as c:
                self.assertEqual((None,None),c.execute(
                    "SELECT result,result_sha FROM jobs WHERE id=1").fetchone())
                self.assertEqual("COMMITTED",j.finish(c,"binding",1,b"a",b"ok"))
                j.audit(c,"binding",[(b"a",b"ok")])

    def test_invalid_prelaunch(self):
        with patch.object(q.subprocess,"run") as run:
            for mode,rows in (("unknown",[]),("scalar",["0;echo"]),("gate",["0"])):
                with self.assertRaises(ValueError):
                    q.native(mode,rows)
            run.assert_not_called()

    @unittest.skipUnless(q.BINARY.is_file(),"native integrated CLI not built")
    def test_native_gate_and_classes(self):
        records=q.corpus(q.bridge_controls())
        self.assertEqual(["0"]*63+["1"],q.native("gate")[0])
        # A stale output needs its preceding clean computation.
        rows=[r for r in records if r["id"]%100==1 and r["class"]!="stale"]
        for mode in ("scalar","opt"):
            self.assertEqual([r["result"] for r in rows],
                             q.native(mode,[r["tape"] for r in rows])[0])
        with self.assertRaises(subprocess.CalledProcessError):
            q.native("opt",["99"+"1"+"0"*136])
        with self.assertRaises(subprocess.CalledProcessError):
            q.native("opt",["00"+"1"+"0"*135+"3"])

    def test_no_overwrite_and_semantic_replay(self):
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
