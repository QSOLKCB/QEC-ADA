# SPDX-License-Identifier: MPL-2.0
import copy
import fcntl
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from contextlib import closing, contextmanager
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
        with lab.read_snapshot(self.path,self.bind) as (db,rows,_):
            self.assertEqual(lab.indexed_lookup(db,tape),lab.scan_lookup(rows,tape))
        for tape,status in (("1"*12,"REFUSED"),("0"*12,"UNKNOWN")):
            lab.append(self.path,self.bind,[lab.note(status,tape,status,"a"*64)])
            actual = lab.lookup(self.path,self.bind,tape)["result"]
            self.assertEqual(actual["status"],status)
            self.assertEqual(len(actual["records"]),1)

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
            with lab.read_snapshot(self.path,self.bind) as (db,rows,_):
                for tape in ("0"*12,"1"*12,"01"*6):
                    self.assertEqual(lab.indexed_lookup(db,tape),lab.scan_lookup(rows,tape))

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
        # A nonempty archive makes destructive reprovision detectable.
        saved = lab.append(self.path,self.bind,[records[0]])
        original = self.path.read_bytes()
        with lab.read_snapshot(self.path,self.bind,saved["root"]) as (_,rows,_):
            before = list(rows)
        with self.assertRaises(FileExistsError):
            lab.provision(self.path,self.bind)
        self.assertEqual(self.path.read_bytes(),original)
        with lab.read_snapshot(self.path,self.bind,saved["root"]) as (_,rows,_):
            self.assertEqual(rows,before)

    def test_stale_binding_and_schema_refuse(self):
        for key in ("project","model","horizon","source"):
            changed = copy.deepcopy(self.bind)
            changed[key] = "different"
            with self.assertRaisesRegex(ValueError,"binding mismatch"):
                lab.lookup(self.path,changed,"0"*12)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("PRAGMA user_version=99")
        with self.assertRaisesRegex(ValueError,"explicit migration"):
            lab.lookup(self.path,self.bind,"0"*12)

    def test_corruption_and_external_anchor(self):
        root = lab.append(self.path,self.bind,
                          [lab.note("a","0"*12,"UNKNOWN","1"*64)])["root"]
        with self.assertRaisesRegex(ValueError,"external archive root"):
            lab.lookup(self.path,self.bind,"0"*12,"0"*64)
        with closing(sqlite3.connect(self.path)) as db, db:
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

    def test_benchmark_receipt_replay_and_tamper(self):
        lab.append(self.path,self.bind,lab.history_records())
        receipt = self.path.with_suffix(".json")
        digest = lab.create_benchmark_receipt(self.path,self.bind,receipt)
        original = receipt.read_bytes()
        self.assertEqual(lab.verify_benchmark_receipt(self.path,self.bind,receipt),digest)
        with self.assertRaises(FileExistsError):
            lab.create_benchmark_receipt(self.path,self.bind,receipt)
        self.assertEqual(receipt.read_bytes(),original)
        bad = json.loads(original)
        bad["semantic"]["queries"] = 1
        bad["semantic_sha256"] = lab.sha(lab.canonical(bad["semantic"]))
        receipt.write_bytes(lab.canonical(bad))
        with self.assertRaisesRegex(ValueError,"semantic replay"):
            lab.verify_benchmark_receipt(self.path,self.bind,receipt)

    def test_stale_source_binding_is_not_reusable(self):
        stale = copy.deepcopy(self.bind)
        stale["source"]["commit"] = "0"*40
        with self.assertRaisesRegex(ValueError,"binding mismatch"):
            lab.append(self.path,stale,[lab.note("a","0"*12,"UNKNOWN","1"*64)])
        with self.assertRaisesRegex(ValueError,"binding mismatch"):
            lab.provision(self.path.with_name("new.db"),stale)
        self.assertFalse(self.path.with_name("new.db").exists())

    def test_unexpected_schema_refuses_before_lookup(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("CREATE TABLE unexpected (x INTEGER)")
        with self.assertRaisesRegex(ValueError,"unexpected archive schema"):
            lab.lookup(self.path,self.bind,"0"*12)

    def test_reference_matcher_rejects_shared_status_mutation(self):
        # Include an actual conflicting historical label fixture where possible,
        # and an explicit historical-vs-refused conflict on a known tape.
        history = lab.history_records()
        tape = history[0]["tape"]
        lab.append(self.path,self.bind,history)
        lab.append(self.path,self.bind,[lab.note("conflict",tape,"REFUSED","a"*64)])
        with lab.read_snapshot(self.path,self.bind) as (db,rows,_):
            expected = lab.scan_lookup(rows,tape)
            self.assertEqual(expected["status"],"AMBIGUOUS")
            self.assertEqual(lab.indexed_lookup(db,tape),expected)
        real_describe = lab.describe

        def wrong_description(bucket_rows, raw):
            result = real_describe(bucket_rows,raw)
            result["authority"] = "FORGED"
            return result

        with patch.object(lab,"describe",side_effect=wrong_description):
            with self.assertRaisesRegex(ValueError,"lookup parity mismatch"):
                lab.benchmark(self.path,self.bind)

    def test_source_lock_blocks_all_write_operations(self):
        other = self.path.with_name("other.sqlite3")
        receipt = self.path.with_suffix(".json")
        record = lab.note("a","0"*12,"UNKNOWN","1"*64)
        with lab.source_write_lock():
            for call in (
                lambda: lab.provision(other,self.bind),
                lambda: lab.append(self.path,self.bind,[record]),
                lambda: lab.create_benchmark_receipt(self.path,self.bind,receipt),
            ):
                with self.assertRaisesRegex(ValueError,"already active"):
                    call()
        self.assertFalse(other.exists())
        self.assertFalse(receipt.exists())
        with lab.read_snapshot(self.path,self.bind) as (_,rows,_):
            self.assertEqual(rows,[])

    def test_source_lock_held_through_commit_and_receipt_link(self):
        real_transaction = lab.transaction
        real_link = os.link
        checked = []

        def assert_locked():
            fd = os.open(lab.lock_path(),os.O_RDWR)
            try:
                with self.assertRaises(BlockingIOError):
                    fcntl.flock(fd,fcntl.LOCK_EX | fcntl.LOCK_NB)
            finally:
                os.close(fd)

        @contextmanager
        def observe_commit(db,write=False):
            with real_transaction(db,write):
                yield
                if write:
                    assert_locked()
                    checked.append("before_commit")
            if write:
                assert_locked()
                checked.append("after_commit")

        def observe_link(*args,**kwargs):
            assert_locked()
            checked.append("link")
            return real_link(*args,**kwargs)

        with (
            patch.object(lab,"transaction",side_effect=observe_commit),
            patch.object(lab.os,"link",side_effect=observe_link),
        ):
            lab.provision(self.path.with_name("other.sqlite3"),self.bind)
            lab.append(self.path,self.bind,[lab.note("a","0"*12,"UNKNOWN","1"*64)])
            lab.create_benchmark_receipt(self.path,self.bind,self.path.with_suffix(".json"))
        self.assertEqual(checked,["before_commit","after_commit",
                                  "before_commit","after_commit","link"])
        # Lock is released at successful return.
        with lab.source_write_lock():
            pass

    def test_noncooperating_postcommit_drift_reports_committed(self):
        record = lab.note("a","0"*12,"UNKNOWN","1"*64)
        real_require = lab.require_binding
        calls = 0

        def drift(bind):
            nonlocal calls
            calls += 1
            if calls == 4:
                raise ValueError("injected source change after commit")
            return real_require(bind)

        with patch.object(lab,"require_binding",side_effect=drift):
            with self.assertRaisesRegex(ValueError,"write completed under recorded"):
                lab.append(self.path,self.bind,[record])
        self.assertEqual(lab.lookup(self.path,self.bind,"0"*12)["result"]["records"],[record])

    def test_fixed_sqlite_settings(self):
        with lab.read_snapshot(self.path,self.bind) as (db,_,_):
            self.assertEqual(db.execute("PRAGMA application_id").fetchone(),(lab.APPLICATION_ID,))
            self.assertEqual(db.execute("PRAGMA user_version").fetchone(),(lab.VERSION,))
            self.assertEqual(db.execute("PRAGMA page_size").fetchone(),(4096,))
        with closing(lab.connect(self.path,True)) as db:
            self.assertEqual(db.execute("PRAGMA max_page_count").fetchone(),(8192,))


if __name__ == "__main__":
    unittest.main()
