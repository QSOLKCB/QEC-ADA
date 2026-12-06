# SPDX-License-Identifier: MPL-2.0
"""Bounded independent controls; native tests also mandatory in dedicated CI."""
import copy
import hashlib
import itertools
import math
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import qada201_fault_lab as lab
import qada201_diagnostics as diag


class FaultLabTests(unittest.TestCase):
    def test_protocol_and_corpus(self):
        p = lab.protocol()
        self.assertEqual(p["seed"], lab.SEED)
        self.assertEqual(tuple(p["classes"]), lab.CLASSES)
        self.assertEqual(p["per_class"], lab.PER_CLASS)
        trials = lab.inputs()
        self.assertEqual(1596, len(trials))
        self.assertEqual(len(trials), len({t[0] for t in trials}))
        self.assertEqual(9996, sum(len(t[2]) for t in trials))
        self.assertEqual(trials, lab.inputs())

    def test_independent_oracle_simple_cases(self):
        self.assertEqual("0000000000000010000000", lab.oracle("0"*16))
        # All-one toric input has zero syndrome, no free routing slot.
        row = lab.oracle("1"*16)
        self.assertEqual("201201", row[:6])
        self.assertEqual("0"*12, row[6:18])
        self.assertEqual("1111", row[18:])

    def test_all_exhaustive_positions_detected(self):
        n = 0
        for trial in lab.inputs():
            if trial[1] != "exhaustive":
                continue
            expected = tuple(map(lab.oracle, trial[2]))
            observed = lab.inject(trial, expected)
            differences = sum(a != b for a,b in zip(expected[0], observed[0]))
            self.assertEqual(1, differences)
            self.assertTrue(lab.exact_scan(expected,observed,list(range(5)))["bad_lanes"])
            n += 1
        self.assertEqual(396,n)

    def test_cancellation_escapes_weak_not_exact(self):
        for trial in lab.inputs():
            if trial[1] != "cancellation":
                continue
            expected = tuple(map(lab.oracle,trial[2]))
            observed = lab.inject(trial,expected)
            self.assertNotEqual(expected,observed)
            self.assertTrue(all(not any(v) for v in lab.weak_streams(expected,observed)))
            self.assertTrue(lab.exact_scan(expected,observed,list(range(5)))["bad_lanes"])

    def test_all_binary_windows_exact_null(self):
        for bits in itertools.product((0,1),repeat=8):
            values, counts, size, conditioned = diag.diagnose(bits)
            self.assertEqual(7,len(values))
            self.assertEqual(math.comb(8,sum(bits)),size)
            self.assertEqual((size,size),counts[:2])
            self.assertTrue(all(1 <= c <= size for c in counts))
            self.assertTrue(1 <= conditioned[0] <= conditioned[1] <= size)
        # Alternating symbol stream: power at period two is 16.
        self.assertEqual(16,diag.statistics((0,1)*4)[0][-1])

    def test_rank_is_permutation_and_cannot_authorize(self):
        streams = [(0,)*8 for _ in range(5)]
        streams[3] = (1,0)*4
        order, report = diag.rank_lanes(streams)
        self.assertEqual(3,order[0])
        self.assertEqual(list(range(5)),sorted(order))
        self.assertFalse(any(r["significant"] for r in report))
        self.assertNotIn("authorization",report[3])
        with self.assertRaises(ValueError):
            diag.diagnose((1,)*7)

    def test_full_scan_does_not_stop_early(self):
        expected = ("0"*22,)
        observed = ("1"+"0"*20+"1",)
        result = lab.exact_scan(expected,observed,[4,3,2,1,0])
        self.assertEqual([0,4],result["bad_lanes"])
        self.assertEqual(1,result["checks_to_first"])
        self.assertEqual(5,result["full_lane_checks"])

    def test_native_inputs_rejected_before_launch(self):
        with patch.object(lab,"BINARY",ROOT/"scripts/qada201_fault_lab.py"), \
                patch.object(lab.subprocess,"run") as run:
            for mode,rows in (("shell",["0"*16]),("initial",["0"*17]),
                              ("retry",["0"*15+"x"]),("gate",["012"])):
                with self.subTest(mode=mode),self.assertRaises(ValueError):
                    lab.native(mode,rows)
            run.assert_not_called()

    @unittest.skipUnless(lab.BINARY.is_file(),"native laboratory not built")
    def test_native_batch_and_all_gate_flags(self):
        rows = tuple("".join(map(str,v))+"0"*12
                     for v in itertools.product(range(3),repeat=4))
        expected = list(map(lab.oracle,rows))
        self.assertEqual(expected,lab.native("initial",rows))
        self.assertEqual(expected,lab.native("retry",rows))
        flags = list(itertools.product((False,True),repeat=3))
        actual = lab.native("gate",["".join(str(int(v)) for v in row) for row in flags])
        self.assertEqual([lab.gate_oracle(*row) for row in flags],actual)

    def test_gate_contract_reference(self):
        self.assertEqual("SUSPECT REFUSED 0 FALSE",lab.gate_oracle(False,False,True))
        self.assertEqual("SUSPECT RECOVERING REFUSED 1 FALSE",
                         lab.gate_oracle(False,True,False))
        self.assertEqual("SUSPECT RECOVERING VERIFIED 1 TRUE",
                         lab.gate_oracle(False,True,True))

    def test_rehash_cannot_admit_changed_receipt(self):
        # Isolate the semantic equality check from expensive native reexecution.
        # Dedicated CI also performs actual create/verify on the whole corpus.
        body = {"schema":"qec-ada.qada201.receipt.v1","result":"refused"}
        actual = {**body,"receipt_sha256":lab.sha(lab.canonical(body))}
        forged = copy.deepcopy(body)
        forged["result"] = "verified"
        forged["receipt_sha256"] = hashlib.sha256(lab.canonical(forged)).hexdigest()
        with tempfile.TemporaryDirectory() as tmp, \
                patch.object(lab,"receipt",return_value=(actual,{})):
            p = Path(tmp)/"result.json"
            lab.publish(p,lab.canonical(actual))
            self.assertEqual(actual,lab.verify(p))
            with self.assertRaises(FileExistsError):
                lab.publish(p,lab.canonical(forged))
            p.write_bytes(lab.canonical(forged))
            with self.assertRaisesRegex(ValueError,"semantic receipt replay mismatch"):
                lab.verify(p)


if __name__ == "__main__":
    unittest.main()
