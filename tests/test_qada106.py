# SPDX-License-Identifier: MPL-2.0
"""Independent workload, native parity and evidence-tamper controls."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import qada106_observatory as obs
from test_qada102 import checks, syndrome, encode


class ObservatoryTests(unittest.TestCase):
    def test_workload_inventory_and_independent_oracle(self):
        for lx,ly in obs.SHAPES:
            tape = obs.workload(lx,ly)
            self.assertEqual(tape, obs.workload(lx,ly))
            lines = tape.splitlines()
            n = 2*lx*ly
            self.assertEqual(obs.COUNT,len(lines))
            self.assertEqual(1+8*n,len(set(lines[:1+8*n])))
            self.assertEqual(b"0"*(2*n),lines[0])
            self.assertTrue(all(sum(a!=48 or b!=48 for a,b in zip(row[:n],row[n:]))==1
                                for row in lines[1:1+8*n]))
            hx,hz = checks(lx,ly)
            oracle = b"".join((encode(syndrome(hx,hz,[a-48 for a in row[:n]],
                                [b-48 for b in row[n:]]))+"\n").encode("ascii")
                              for row in lines)
            fixture = json.loads((obs.ROOT/"fixtures/qutrit-css-decoupling-v1.json").read_bytes())
            self.assertEqual(oracle,obs.expected_output(tape,lx,ly,fixture))

    def test_full_output_rejects_mutation_and_bad_rss(self):
        expected = b"012\n210\n"
        good = b"prepare_ns=2\nkernel_ns=3\nrss_kib=1024\ncount=2\n"+expected
        self.assertEqual(obs.sha(expected),obs.parse_sample(good,expected,2)["output_sha256"])
        for bad in (good.replace(b"012\n",b"021\n"), good.replace(b"rss_kib=1024",b"rss_kib=0"),
                    good.replace(b"count=2",b"count=1"),good+b"extra\n"):
            with self.assertRaises(ValueError):
                obs.parse_sample(bad,expected,2)

    def test_balanced_observation_inventory_and_summary_tamper(self):
        cases = {"2x2":(2,2,b"input",b"result")}
        rows = [{"pair":i,"mode":m,"prepare_ns":10,"kernel_ns":20,
                 "rss_kib":1000,"process_ns":40,"output_sha256":obs.sha(b"result")}
                for i,order in enumerate(obs.ORDERS) for m in order]
        valid = {"2x2":{"samples":rows,"summary":obs.summary(rows)}}
        obs.validate_observations(valid,cases)
        for mutation in ("drop","reorder","summary","digest","zero"):
            changed = copy.deepcopy(valid)
            e = changed["2x2"]
            if mutation == "drop":
                e["samples"].pop()
            elif mutation == "reorder":
                e["samples"][0],e["samples"][1] = e["samples"][1],e["samples"][0]
            elif mutation == "summary":
                e["summary"]["opt"]["kernel_ns"]["median"] = 1
            elif mutation == "digest":
                e["samples"][0]["output_sha256"] = "0"*64
            else:
                e["samples"][0]["rss_kib"] = 0
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                obs.validate_observations(changed,cases)

    def test_atomic_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"receipt.json"
            with patch.object(obs.os,"fsync",side_effect=OSError("injected")):
                with self.assertRaises(OSError):
                    obs.publish(path,b"partial")
            self.assertFalse(path.exists())
            obs.publish(path,b"complete")
            with self.assertRaises(FileExistsError):
                obs.publish(path,b"replacement")
            self.assertEqual(b"complete",path.read_bytes())
            self.assertEqual([path],list(Path(d).iterdir()))

    @unittest.skipUnless(sys.platform == "linux" and obs.BINARY.is_file(),
                         "Linux native observatory not built")
    def test_native_three_path_full_corpus(self):
        for name,case in obs.corpus().items():
            for mode in obs.MODES:
                with self.subTest(shape=name,mode=mode):
                    r = obs.sample(mode,case)
                    self.assertEqual(obs.sha(case[3]),r["output_sha256"])
                    self.assertGreater(r["rss_kib"],0)


if __name__ == "__main__":
    unittest.main()
