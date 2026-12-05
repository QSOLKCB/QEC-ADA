# SPDX-License-Identifier: MPL-2.0
import itertools
from dataclasses import replace
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import phase1i_css_pauli as css
import qada104_decoder as joint
import qada104_experiment as exp


def model(n):
    # One even-weight check on both components, k=n-2.
    edges = [(1,j) for j in range(1,3)]
    return css.prepare(n,1,edges,1,edges)


class JointTests(unittest.TestCase):
    def test_small_exact_oracle(self):
        m = model(4)
        for a,b in itertools.product(range(2),repeat=2):
            result = joint.decode(m,(a,),(b,))
            pairs = [(x,z) for x,z in itertools.product(range(16),repeat=2)
                     if (x&3).bit_count()%2 == a and (z&3).bit_count()%2 == b]
            expected = min(pairs,key=lambda p:((p[0]|p[1]).bit_count(),*p))
            self.assertEqual(expected,(result["x"],result["z"]))
        r = joint.decode(m,(1,),(1,))
        self.assertEqual(1,(r["x"]|r["z"]).bit_count())

    def test_affine_and_large_joint(self):
        m = model(8)
        for a,b in itertools.product(range(2),repeat=2):
            r = joint.decode(m,(a,),(b,))
            self.assertTrue(joint.feasible(m,(a,),(b,),(r["x"],r["z"])))
            self.assertEqual(r,joint.decode(m,(a,),(b,)))
        self.assertIsNone(joint.solve((3,3),(0,1),4))

    def test_noisy_and_pair_domains(self):
        rounds,majority = exp.noisy((0,1,0),"test",800,0,"x")
        self.assertEqual(3,len(rounds))
        self.assertEqual(majority,tuple(int(sum(c)>=2) for c in zip(*rounds)))
        for t in range(20):
            tape = dict(exp.correlated("test",t,10))
            for j in range(1,10,2):
                self.assertEqual(tape.get(j),tape.get(j+1))

    def test_inconsistent_readout_is_unresolved_not_placeholder_outcome(self):
        # Duplicate X checks make disagreeing measurements impossible.
        m = css.prepare(4, 2, [(1,1),(1,2),(2,1),(2,2)], 1, [(1,1),(1,2)])
        # Without the solved gate these would be success and logical fault.
        for tape in ([], [(3, "X")]):
            with self.subTest(tape=tape), patch.object(exp, "native") as native:
                result = exp.evaluate(m, tape, (0,), (0,1))
                self.assertFalse(result["candidate"]["solved"])
                self.assertEqual("INCONSISTENT", result["candidate"]["method"])
                self.assertEqual(exp.OUTCOMES[2], result["outcome"])
                native.assert_not_called()

    def test_solved_readout_still_classifies_actual_residual(self):
        m = model(4)
        with patch.object(exp, "native", return_value=exp.OUTCOMES[1]) as native:
            result = exp.evaluate(m, [(3, "X")], (0,), (0,))
            self.assertTrue(result["candidate"]["solved"])
            self.assertEqual(exp.OUTCOMES[1], result["outcome"])
            native.assert_called_once_with(m, 4, 0)

    @unittest.skipUnless(exp.BINARY.is_file(),"native classifier not built")
    def test_native_exhaustive_small_classification(self):
        m = model(4)
        for x,z in itertools.product(range(16),repeat=2):
            exp.native(m,x,z)
        self.assertEqual(exp.OUTCOMES[0],exp.native(m,3,0))
        self.assertEqual(exp.OUTCOMES[1],exp.native(m,4,0))
        self.assertEqual(exp.OUTCOMES[2],exp.native(m,1,0))


class NativeInvocationTests(unittest.TestCase):
    def test_only_fixed_executable_and_binary_data(self):
        m = model(4)
        with patch.object(exp.subprocess, "run", return_value=subprocess.CompletedProcess(
                [], 0, exp.OUTCOMES[0] + "\n", "")) as run:
            self.assertEqual(exp.OUTCOMES[0], exp.native(m, 0, 0))
            run.assert_called_once_with(
                ["qec_binary_cli", "4", "1", "1", "0000", "0000", "1100", "1100"],
                executable=str(exp.BINARY), cwd=exp.ROOT, shell=False,
                capture_output=True, text=True, timeout=30, check=False)

    def test_malformed_masks_never_reach_subprocess(self):
        m = model(4)
        for bad in (-1, 16, True, "--help", "1; echo invalid"):
            with self.subTest(bad=bad), patch.object(exp.subprocess, "run") as run:
                with self.assertRaises(ValueError):
                    exp.native(m, bad, 0)
                run.assert_not_called()
        with patch.object(exp.subprocess, "run") as run:
            with self.assertRaises(ValueError):
                exp.native(replace(m, xrows=(16,)), 0, 0)
            run.assert_not_called()


class ReceiptPublicationTests(unittest.TestCase):
    def test_failed_write_can_retry_and_never_overwrites(self):
        with tempfile.TemporaryDirectory() as td:
            target = Path(td) / "receipt.json"
            with patch.object(exp.os, "fsync", side_effect=OSError("injected write failure")):
                with self.assertRaises(OSError):
                    exp.publish_receipt(target, b"candidate")
            self.assertFalse(target.exists())
            self.assertEqual([], list(Path(td).iterdir()))
            exp.publish_receipt(target, b"complete")
            self.assertEqual(b"complete", target.read_bytes())
            with self.assertRaises(FileExistsError):
                exp.publish_receipt(target, b"replacement")
            self.assertEqual(b"complete", target.read_bytes())
            self.assertEqual([target], list(Path(td).iterdir()))

    def test_competing_publisher_is_preserved(self):
        with tempfile.TemporaryDirectory() as td:
            target = Path(td) / "receipt.json"
            real_link = exp.os.link

            def competing_link(source, destination):
                # Simulate a competing publisher after our complete write.
                destination.write_bytes(b"other publisher")
                real_link(source, destination)

            with patch.object(exp.os, "link", side_effect=competing_link):
                with self.assertRaises(FileExistsError):
                    exp.publish_receipt(target, b"ours")
            self.assertEqual(b"other publisher", target.read_bytes())
            self.assertEqual([target], list(Path(td).iterdir()))


if __name__ == "__main__":
    unittest.main()
