# SPDX-License-Identifier: MPL-2.0
import itertools
import json
import shutil
import stat
import subprocess
from fractions import Fraction
from pathlib import Path
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from io import StringIO
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import qada300_persistence as lab


class PersistenceTests(unittest.TestCase):
    def test_independent_pair_scores(self):
        for tape in ("010101010101", "001001001001", "000000000000",
                     "101110001011", "111111111111"):
            actual = lab.statistics(tape)
            for idx, period in enumerate(lab.PERIODS):
                pairs = [(a, b) for a in range(12) for b in range(a+1, 12)
                         if (b-a) % period == 0]
                expected = Fraction(sum(tape[a] == tape[b] for a, b in pairs),
                                    len(pairs))
                self.assertEqual(actual[1][idx], expected)
                repeated = [(a, b) for a in range(10) for b in range(a+3, 10)
                            if all(tape[a+k] == tape[b+k] for k in range(3))]
                self.assertEqual(actual[0][idx],
                                 Fraction(sum((b-a) % period == 0
                                              for a, b in repeated),
                                          len(repeated) or 1))
                overall = Fraction(tape.count("1"), 12)
                energy = Fraction(0)
                for phase in range(period):
                    part = tape[phase::period]
                    energy += len(part)*(Fraction(part.count("1"), len(part))
                                         - overall)**2
                self.assertEqual(actual[2][idx], energy)

    def test_null_partition_and_exact_friedman_tail(self):
        composition, markov, _ = lab.null_tables()
        self.assertEqual(sum(map(len, composition.values())), 4096)
        self.assertEqual(sum(map(len, markov.values())), 4096)
        tape = "001100110011"
        def transitions(s):
            return (s[0], tuple(sum(s[i:i+2] == pair for i in range(11))
                                for pair in ("00", "01", "10", "11")))
        def maximum(s):
            values = []
            for p in range(2, 7):
                pairs = [(i, j) for i in range(12) for j in range(i+p, 12, p)]
                values.append(Fraction(sum(s[i] == s[j] for i,j in pairs),
                                       len(pairs)))
            return max(values)
        target = maximum(tape)
        expected = {"composition": [0, 0], "markov": [0, 0]}
        for bits in itertools.product("01", repeat=12):
            s = "".join(bits)
            for name, matches in (
                ("composition", s.count("1") == tape.count("1")),
                ("markov", transitions(s) == transitions(tape)),
            ):
                if matches:
                    expected[name][1] += 1
                    expected[name][0] += maximum(s) >= target
        for name, counts in expected.items():
            result = lab.diagnose(tape)[name]["friedman"]
            self.assertEqual([result["tail"], result["size"]], counts)

    def test_degenerate_and_harmonic_ties(self):
        for tape in ("0"*12, "1"*12):
            for methods in lab.diagnose(tape).values():
                for item in methods.values():
                    self.assertFalse(item["flag"])
                    self.assertEqual(item["tail"], item["size"])
        periods = lab.diagnose("01"*6)["composition"]["friedman"]["periods"]
        self.assertEqual(periods, [2, 4, 6])

    def test_invalid_inputs(self):
        for tape in ("", "0"*13, "2"*12, "0"*11+"\n", 12, None):
            with self.assertRaises(ValueError):
                lab.diagnose(tape)
        for lane, index in (("unknown", 0), ("iid", -1), ("iid", True),
                            ("iid", 200)):
            with self.assertRaises(ValueError):
                lab.tape_for(lane, index)

    def test_complete_cohort_and_receipt(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/"receipt.json"
            digest = lab.create(path)
            self.assertEqual(lab.verify(path), digest)
            raw = path.read_bytes()
            self.assertEqual(raw, lab.receipt())
            record = json.loads(raw)
            self.assertEqual(record["schema"], "qada300-v2")
            self.assertEqual(record["algorithm"], "qada300-v1")
            self.assertEqual(record["provenance"]["commit"], lab.git_id("HEAD"))
            self.assertEqual(record["provenance"]["tree"], lab.git_id("HEAD^{tree}"))
            self.assertEqual(record["provenance"]["test_status"], "NOT_RUN_BY_RECEIPT")
            self.assertEqual(record["provenance"]["proof_status"],
                             "NOT_APPLICABLE_STDLIB_EXPERIMENT")
            self.assertEqual(len(record["rows"]), 1200)
            self.assertEqual(len({(r["lane"], r["index"])
                                  for r in record["rows"]}), 1200)
            self.assertEqual(record["rows_sha256"],
                             lab.sha(lab.canonical(record["rows"])))
            for lane in lab.LANES:
                for summary in record["summary"][lane].values():
                    self.assertEqual(summary["tapes"], 200)
                    self.assertLessEqual(summary["flagged_ambiguous"],
                                         summary["flags"])
            with self.assertRaises(FileExistsError):
                lab.create(path)
            self.assertEqual(path.read_bytes(), raw)
            record["rows"][0]["evaluator_period"] = 2
            record["rows_sha256"] = lab.sha(lab.canonical(record["rows"]))
            path.write_bytes(lab.canonical(record))
            with self.assertRaises(ValueError):
                lab.verify(path)

    def test_source_drift_refuses_publication(self):
        # Use a disposable Git checkout; never mutate the working repository.
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in lab.SOURCES:
                target = root/name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(lab.ROOT/name, target)
            def git(*args):
                subprocess.run(["git", "-C", str(root), *args],
                               check=True, capture_output=True, timeout=10)
            git("init")
            git("add", "--", *lab.SOURCES)
            git("-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                "-c", "commit.gpgsign=false", "commit", "-m", "fixture")
            protocol = root/lab.SOURCES[-1]
            original = protocol.read_bytes()
            output = root/"receipt.json"
            actual_diagnose = lab.diagnose
            def mutate(tape):
                protocol.write_bytes(original + b"\\nchanged\\n")
                return actual_diagnose(tape)
            with patch.object(lab, "ROOT", root):
                snapshot = lab.source_snapshot()
                self.assertEqual(snapshot["source_sha256"][lab.SOURCES[0]],
                                 lab._LOADED_SHA256)
                # First demonstrate drift before execution.
                protocol.write_bytes(original + b"\\nchanged\\n")
                with self.assertRaisesRegex(ValueError, "source differs"):
                    lab.create(output)
                protocol.write_bytes(original)
                # Then drift while the already-loaded computation runs.
                with patch.object(lab, "diagnose", side_effect=mutate):
                    with self.assertRaisesRegex(ValueError, "source differs"):
                        lab.create(output)
                self.assertFalse(output.exists())
                protocol.write_bytes(original)
                with patch.object(lab, "_LOADED_SHA256", "0"*64):
                    with self.assertRaisesRegex(ValueError, "loaded module differs"):
                        lab.source_snapshot()

    def test_provenance_replay_and_forgery(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/"receipt.json"
            lab.create(path)
            record = json.loads(path.read_bytes())
            # Compatible replay does not require the producer's OS string.
            record["provenance"]["environment"]["platform"] = "other-platform"
            path.write_bytes(lab.canonical(record))
            self.assertEqual(lab.verify(path), lab.sha(path.read_bytes()))
            record["provenance"]["tree"] = "0"*40
            path.write_bytes(lab.canonical(record))
            with self.assertRaisesRegex(ValueError, "provenance"):
                lab.verify(path)
            record["provenance"]["tree"] = lab.git_id("HEAD^{tree}")
            record["provenance"]["test_status"] = "PASS"
            path.write_bytes(lab.canonical(record))
            with self.assertRaisesRegex(ValueError, "provenance"):
                lab.verify(path)

    def test_directory_sync_failure_reports_published(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/"receipt.json"
            real_fsync = lab.os.fsync
            calls = []
            def sync(fd):
                is_dir = stat.S_ISDIR(lab.os.fstat(fd).st_mode)
                calls.append(is_dir)
                if is_dir:
                    raise OSError("injected directory sync failure")
                return real_fsync(fd)
            with patch.object(lab.os, "fsync", side_effect=sync):
                with self.assertRaisesRegex(OSError, "published; directory durability unconfirmed"):
                    lab.create(path)
            self.assertEqual(calls, [False, True])
            self.assertTrue(path.is_file())
            lab.verify(path)

    def test_cleanup_failure_does_not_mask_success_or_no_clobber(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/"receipt.json"
            stderr = StringIO()
            with (
                patch.object(lab.os, "unlink", side_effect=OSError("injected cleanup")),
                redirect_stderr(stderr),
            ):
                digest = lab.create(path)
                with self.assertRaises(FileExistsError):
                    lab.create(path)
            self.assertIn("temporary cleanup failed", stderr.getvalue())
            self.assertEqual(lab.verify(path), digest)
            self.assertEqual(len(list(Path(directory).glob(".qada300-*"))), 2)


if __name__ == "__main__":
    unittest.main()
