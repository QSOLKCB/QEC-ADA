# SPDX-License-Identifier: MPL-2.0
import copy
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import qada_mine as mine


class MineTests(unittest.TestCase):
    def test_committed_catalogue_inventory(self):
        c,i,entries,_=mine.load()
        self.assertEqual(len(entries),2597)
        self.assertGreaterEqual(len(c["claims"]),16)
        for milestone in mine.MILESTONES:
            self.assertTrue(mine.dossier(c,milestone)["claims"])
        self.assertEqual(c["authority"],"NONE")

    def test_discovery_is_metadata_only_and_bounded(self):
        _,_,entries,_=mine.load()
        result=mine.discover(entries,"bp decoder",2)
        self.assertGreaterEqual(result["total"],2)
        self.assertEqual(len(result["paths"]),2)
        self.assertEqual(result["scope"],"PATH_METADATA_ONLY")
        for query,limit in (("",1),("bp",0),("bp",201)):
            with self.assertRaises(ValueError):
                mine.discover(entries,query,limit)

    def test_malformed_catalogue_refused(self):
        c,i,_,_=mine.load()
        for field,value in (("authority","PROMOTED"),("commit","0"*40)):
            bad=copy.deepcopy(c)
            bad[field]=value
            with self.assertRaises(ValueError):
                mine.check(bad,i)
        for field,value in (("blob","0"*40),("path","../LICENSE"),("line",True)):
            bad=copy.deepcopy(c)
            bad["claims"][0]["sources"][0][field]=value
            with self.assertRaises(ValueError):
                mine.check(bad,i)
        with self.assertRaises(ValueError):
            mine.parse(b'{"x":1,"x":2}')

    def test_bounded_determinism_counterexample(self):
        # Independent mathematical control, not execution of the donor.
        update=lambda x:1-x
        self.assertTrue(all(0<=update(x)<=1 and update(x)!=x for x in (0,1)))
        self.assertEqual(update(update(0)),0)

    def test_local_git_source_audit_and_tamper(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            def run(*args):
                subprocess.run(["git","-C",str(root),"-c","core.hooksPath=/dev/null",
                                *args],capture_output=True,check=True,timeout=20)
            run("init","-q")
            raw=b'def observation():\n    raise RuntimeError("must never execute")\n'
            (root/"source.py").write_bytes(raw)
            run("add","source.py")
            run("-c","user.name=Mine test","-c","user.email=test@example.invalid",
                "-c","commit.gpgsign=false","commit","-qm","fixture")
            commit=mine.git(root,"rev-parse","HEAD").decode().strip()
            tree=mine.git(root,"rev-parse","HEAD^{tree}").decode().strip()
            oid=mine.blob(raw)
            entries={"source.py":("100644","blob",oid)}
            c={"schema":"qada-mine-001-v1","repository":"test/local","commit":commit,
               "tree":tree,"authority":"NONE","claims":[{"id":"MINE-001",
               "kind":"IMPLEMENTATION","title":"Static source","milestones":list(mine.MILESTONES),
               "claim":"Function declaration","limit":"No execution","next_gate":"Test separately",
               "sources":[{"path":"source.py","blob":oid,"line":1,"anchor":"def observation():"}]}]}
            i={"schema":"qada-mine-inventory-v1","repository":"test/local","commit":commit,
               "tree":tree,"entries":[["source.py","100644","blob",oid]]}
            self.assertEqual(mine.check(c,i,("test/local",commit,tree,1)),entries)
            report=mine.audit_checkout(root,c,i,entries)
            self.assertEqual(report["execution"],"DONOR_NOT_EXECUTED")
            self.assertEqual(mine.symbols(root,"source.py",c,entries)["symbols"][0]["name"],
                             "observation")
            bad=copy.deepcopy(c)
            bad["claims"][0]["sources"][0]["line"]=2
            with self.assertRaisesRegex(ValueError,"anchor differs"):
                mine.audit_checkout(root,bad,i,entries)
            with self.assertRaisesRegex(ValueError,"inventory differs"):
                mine.audit_checkout(root,c,i,{})
            (root/"source.py").write_bytes(raw+b"# changed\n")
            with self.assertRaisesRegex(ValueError,"source bytes differ"):
                mine.audit_checkout(root,c,i,entries)
            (root/"source.py").unlink()
            (root/"elsewhere.py").write_bytes(raw)
            (root/"source.py").symlink_to(root/"elsewhere.py")
            with self.assertRaisesRegex(ValueError,"symlink"):
                mine.audit_checkout(root,c,i,entries)

    def test_actual_receipt_replay_and_rehashed_forgery(self):
        result={"schema":"qada-mine-audit-v1","result":{"authority":"NONE",
                "execution":"DONOR_NOT_EXECUTED"}}
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"receipt.json"
            with patch.object(mine,"audit",return_value=result):
                path.write_bytes(mine.canonical(result))
                self.assertEqual(mine.verify_receipt(Path(directory),path),
                    {"status":"PASS","receipt_sha256":mine.sha(path.read_bytes())})
                path.write_bytes(mine.canonical({"schema":"qada-mine-audit-v1",
                    "result":{"authority":"PROMOTED","execution":"DONOR_NOT_EXECUTED"}}))
                with self.assertRaisesRegex(ValueError,"replay differs"):
                    mine.verify_receipt(Path(directory),path)

    def test_receipt_canonical_replay_shape(self):
        c,_,_,_=mine.load()
        value=mine.dossier(c,"QADA-401")
        self.assertEqual(mine.canonical(value),mine.canonical(mine.parse(mine.canonical(value))))
        self.assertNotEqual(mine.canonical(value),mine.canonical({**value,"authority":"YES"}))


if __name__=="__main__":
    unittest.main()
