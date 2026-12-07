# SPDX-License-Identifier: MPL-2.0
import copy
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import qada303_archive as lab


class RainbowArchiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bind = lab.binding()

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name)/"history.sqlite3"
        lab.provision(self.path,self.bind)

    def test_history_restart_and_exact_scan(self):
        history = lab.history_records()
        result = lab.append(self.path,self.bind,history)
        self.assertEqual(result["added"],256)
        self.assertEqual(lab.append(self.path,self.bind,history)["added"],0)
        with lab.read_snapshot(self.path,self.bind,result["root"]) as (db, rows, root):
            self.assertEqual(len(rows),256)
            for record in history:
                actual = lab.indexed_lookup(db,record["tape"])
                expected = sorted([r for r in history if r["tape"] == record["tape"]],
                                  key=lambda r:r["id"])
                self.assertEqual(actual["records"],expected)
                self.assertEqual(actual,lab.scan_lookup(rows,record["tape"]))
            plan = db.execute("EXPLAIN QUERY PLAN SELECT id FROM records "
                              "WHERE bucket=? ORDER BY id", ("0"*64,)).fetchall()
            self.assertTrue(any("observations" in row[-1] for row in plan))
        bench = lab.benchmark(self.path,self.bind)
        self.assertEqual(bench["semantic"]["queries"],128)
        self.assertTrue(bench["semantic"]["exact_scan_parity"])

    def test_unknown_negative_refused_and_ambiguous(self):
        tape = "010101010101"
        self.assertEqual(lab.lookup(self.path,self.bind,tape)["result"]["status"],"UNKNOWN")
        for i,status in enumerate(lab.NOTE_STATES):
            lab.append(self.path,self.bind,[lab.note(str(i),tape,status,"a"*64)])
            observed = lab.lookup(self.path,self.bind,tape)["result"]
            self.assertEqual(observed["status"],status if i == 0 else "AMBIGUOUS")
            self.assertEqual(observed["labels"],[])
            self.assertEqual(observed["authority"],"NONE")
        self.assertEqual(len(observed["records"]),3)

    def test_forced_hash_collision_does_not_merge_observations(self):
        with patch.object(lab,"bucket_for",return_value="f"*64):
            a = lab.note("a","0"*12,"NEGATIVE","1"*64)
            b = lab.note("b","1"*12,"REFUSED","2"*64)
            lab.append(self.path,self.bind,[a,b])
            result = lab.lookup(self.path,self.bind,"0"*12)["result"]
            self.assertEqual(result["records"],[a])
            self.assertEqual(result["hash_aliases"],1)
            self.assertEqual(result["status"],"NEGATIVE")
            unknown = lab.lookup(self.path,self.bind,"01"*6)["result"]
            self.assertEqual(unknown["status"],"UNKNOWN")
            self.assertEqual(unknown["hash_aliases"],2)

    def test_immutable_conflict_rolls_back_batch(self):
        old = lab.note("a","0"*12,"NEGATIVE","1"*64)
        root = lab.append(self.path,self.bind,[old])["root"]
        new = lab.note("b","1"*12,"UNKNOWN","2"*64)
        conflict = lab.note("a","0"*12,"REFUSED","1"*64)
        with self.assertRaisesRegex(ValueError,"immutable record conflict"):
            lab.append(self.path,self.bind,[new,conflict])
        with lab.read_snapshot(self.path,self.bind,root) as (_,rows,_):
            self.assertEqual(len(rows),1)
        self.assertEqual(lab.lookup(self.path,self.bind,"1"*12)["result"]["status"],
                         "UNKNOWN")

    def test_capacity_rolls_back_and_no_reprovision(self):
        records = [lab.note(str(i),"0"*12,"UNKNOWN","1"*64) for i in range(3)]
        with patch.object(lab,"MAX_ROWS",2):
            with self.assertRaisesRegex(ValueError,"capacity"):
                lab.append(self.path,self.bind,records)
        with lab.read_snapshot(self.path,self.bind) as (_,rows,_):
            self.assertEqual(rows,[])
        with self.assertRaises(FileExistsError):
            lab.provision(self.path,self.bind)

    def test_stale_binding_and_schema_refuse(self):
        for key in ("project","model","horizon","source"):
            changed = copy.deepcopy(self.bind)
            changed[key] = "different"
            with self.assertRaisesRegex(ValueError,"binding mismatch"):
                lab.lookup(self.path,changed,"0"*12)
        with sqlite3.connect(self.path) as db:
            db.execute("PRAGMA user_version=99")
        with self.assertRaisesRegex(ValueError,"explicit migration"):
            lab.lookup(self.path,self.bind,"0"*12)

    def test_corruption_and_external_anchor(self):
        root = lab.append(self.path,self.bind,
                          [lab.note("a","0"*12,"UNKNOWN","1"*64)])["root"]
        with self.assertRaisesRegex(ValueError,"external archive root"):
            lab.lookup(self.path,self.bind,"0"*12,"0"*64)
        with sqlite3.connect(self.path) as db:
            db.execute("UPDATE records SET digest=?",("0"*64,))
        with self.assertRaisesRegex(ValueError,"record identity"):
            lab.lookup(self.path,self.bind,"0"*12,root)

    def test_forged_historical_record_and_input_bounds(self):
        record = lab.history_records()[0]
        record["label"] = "forged"
        with self.assertRaisesRegex(ValueError,"historical record replay"):
            lab.append(self.path,self.bind,[record])
        for tape in ("0"*11,"0"*13,"2"*12,None):
            with self.assertRaises(ValueError):
                lab.note("a",tape,"UNKNOWN","1"*64)
        with self.assertRaises(ValueError):
            lab.note("a","0"*12,"VERIFIED_HISTORICAL","1"*64)
        with self.assertRaises(ValueError):
            lab.append(self.path,self.bind,[])
        with self.assertRaises(ValueError):
            lab.lookup(Path(self.directory.name)/"missing.db",self.bind,"0"*12)
        self.assertFalse((Path(self.directory.name)/"missing.db").exists())


if __name__ == "__main__":
    unittest.main()
