# SPDX-License-Identifier: MPL-2.0
import itertools
from fractions import Fraction
from pathlib import Path
import sys
import tempfile
import unittest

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
        import json
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/"receipt.json"
            digest = lab.create(path)
            self.assertEqual(lab.verify(path), digest)
            raw = path.read_bytes()
            self.assertEqual(raw, lab.receipt())
            record = json.loads(raw)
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


if __name__ == "__main__":
    unittest.main()
