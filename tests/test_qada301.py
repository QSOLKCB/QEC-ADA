# SPDX-License-Identifier: MPL-2.0
from collections import defaultdict
import itertools
import json
import os
import stat
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import qada301_compensator as lab


class CompensatorTests(unittest.TestCase):
    def test_exhaustive_independent_coordinate_oracle(self):
        projections = {name: lab.projectors(j) for name, j in lab.models().items()}
        for x in itertools.product(range(3), repeat=6):
            u, v, w, z, s, t = x
            p, q, r = (2*(u+v)) % 3, (2*(w+z)) % 3, (2*(s+t)) % 3
            expected = {
                "left_swap": (p, p, q, q, r, r),
                "kernel_sign": (u, v, 0, 0, 0, 0),
                "right_swap": (p, p, (w-q)%3, (z-q)%3, (s-r)%3, (t-r)%3),
                "oblique": ((u+2*v)%3, 0, w, z, s, t),
            }
            for name, (c, a) in projections.items():
                self.assertEqual(lab.mv(c, x), expected[name])
                self.assertEqual(lab.mv(a, x),
                                 tuple((i-j)%3 for i,j in zip(x, expected[name])))

    def test_reject_invalid_involution(self):
        for j in ([], [[0]*6]*6, [[True]*6]*6, [[3]*6]*6):
            with self.assertRaises(ValueError):
                lab.projectors(j)
        for x in ([0]*5, [0]*5+[True], [0]*5+[3], "000000"):
            with self.assertRaises(ValueError):
                lab.vector(x)

    def test_rank_collision_and_oblique_controls(self):
        result = lab.analyze()
        self.assertEqual(result["states"], 729)
        self.assertEqual(result["family_order"], 4)
        expected_ranks = {"left_swap": (3, 3, 6), "kernel_sign": (2, 4, 3),
                          "right_swap": (3, 3, 6), "oblique": (5, 1, 4)}
        for name, (c_rank, a_rank, measured_rank) in expected_ranks.items():
            report = result["models"][name]
            maps = report["maps"]
            for key, r in (("C", c_rank), ("A", a_rank), ("raw_full", 6),
                           ("both_full", 6), ("raw_partial", 3),
                           ("recoded_partial", 3),
                           ("independently_observed_sectors", measured_rank)):
                self.assertEqual(maps[key]["rank"], r)
                self.assertEqual(maps[key]["classes"], 3**r)
                self.assertEqual(maps[key]["fiber_sizes"], {3**(6-r): 3**r})
            self.assertTrue(report["full_partition_preserved"])
            self.assertTrue(report["recoded_partition_preserved"])
            self.assertEqual(report["nonorthogonal_witness"] is not None,
                             name == "oblique")
            self.assertEqual(report["partial_observation_split_witness"] is not None,
                             name != "kernel_sign")
        self.assertEqual(result["pairwise_C_agreement_counts"],
                         {"left_swap:kernel_sign": 27,
                          "left_swap:right_swap": 9,
                          "kernel_sign:right_swap": 27})

    def test_receipt_replay_and_rehashed_result_tamper(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/"receipt.json"
            digest = lab.create(path)
            original = path.read_bytes()
            self.assertEqual(lab.verify(path), digest)
            self.assertEqual(lab.receipt(), original)
            with self.assertRaises(FileExistsError):
                lab.create(path)
            self.assertEqual(path.read_bytes(), original)
            record = json.loads(original)
            self.assertEqual(record["provenance"]["commit"], lab.git_id("HEAD"))
            self.assertEqual(record["provenance"]["tree"], lab.git_id("HEAD^{tree}"))
            self.assertEqual(record["donor_reference"]["schema"], "qada301-source-v1")
            record["result"]["models"]["left_swap"]["maps"]["C"]["rank"] = 6
            record["result_sha256"] = lab.sha(lab.canonical(record["result"]))
            path.write_bytes(lab.canonical(record))
            with self.assertRaises(ValueError):
                lab.verify(path)


    def test_independent_observation_partitions(self):
        states = tuple(itertools.product(range(3), repeat=6))

        def fibers(observe):
            groups = defaultdict(set)
            for x in states:
                groups[observe(x)].add(x)
            return {frozenset(group) for group in groups.values()}

        def evaluate(m, x):
            return tuple(sum(row[i]*x[i] for i in range(6)) % 3 for row in m)

        full = fibers(lambda x: x)
        partial = fibers(lambda x: (x[0], x[2], x[4]))
        for name, j in lab.models().items():
            with self.subTest(model=name):
                c, a = lab.projectors(j)
                maps = lab.observation_maps(c, a)
                for key, expected in (("raw_full", full), ("both_full", full),
                                      ("raw_partial", partial),
                                      ("recoded_partial", partial)):
                    self.assertEqual(fibers(lambda x: evaluate(maps[key], x)),
                                     expected)

        # An equally ranked but different partial observation must fail.
        real_maps = lab.observation_maps

        def wrong_maps(c, a):
            maps = real_maps(c, a)
            maps["recoded_partial"] = (lab.eye()[1], lab.eye()[2], lab.eye()[4])
            return maps

        with patch.object(lab, "observation_maps", side_effect=wrong_maps):
            with self.assertRaisesRegex(ValueError, "lossless partition mismatch"):
                lab.analyze()

    def test_transient_manifest_read_cannot_change_receipt(self):
        snapshot = lab.source_snapshot()
        expected = json.loads(lab.git("cat-file", "blob",
                                      snapshot["commit"] + ":" + lab.MANIFEST))
        real_read = Path.read_bytes

        def transient_read(path):
            # Simulate a substituted read between the two snapshot checks.
            # Snapshot reads still see the committed bytes.
            if (path == lab.ROOT/lab.MANIFEST
                    and sys._getframe(1).f_code.co_name == "experiment"):
                return b'{"schema":"transient-forgery"}'
            return real_read(path)

        with patch.object(Path, "read_bytes", transient_read):
            record = lab.experiment(snapshot)
        self.assertEqual(record["donor_reference"], expected)

    def test_directory_replacement_keeps_publication_and_sync_together(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            original = root/"target"
            moved = root/"moved"
            original.mkdir()
            inode = original.stat().st_ino
            real_open, real_sync = os.open, os.fsync
            synced = []

            def open_and_replace(path, flags, *args, **kwargs):
                fd = real_open(path, flags, *args, **kwargs)
                if path == original and not moved.exists():
                    original.rename(moved)
                    original.mkdir()
                return fd

            def sync(fd):
                info = os.fstat(fd)
                if stat.S_ISDIR(info.st_mode):
                    synced.append(info.st_ino)
                return real_sync(fd)

            with (
                patch.object(lab.os, "open", side_effect=open_and_replace),
                patch.object(lab.os, "fsync", side_effect=sync),
            ):
                digest = lab.create(original/"receipt.json")
            self.assertEqual(synced, [inode])
            self.assertEqual(list(original.iterdir()), [])
            self.assertEqual(list(moved.iterdir()), [moved/"receipt.json"])
            self.assertEqual(lab.verify(moved/"receipt.json"), digest)

    def test_pinned_manifest_blob_digest_mismatch_refuses(self):
        snapshot = lab.source_snapshot()
        real_git = lab.git
        seen = 0

        def wrong_blob(*args):
            nonlocal seen
            if args == ("cat-file", "blob", snapshot["commit"] + ":" + lab.MANIFEST):
                seen += 1
                if seen == 2:
                    return b'{"schema":"wrong-blob"}'
            return real_git(*args)

        with patch.object(lab, "git", side_effect=wrong_blob):
            with self.assertRaisesRegex(ValueError, "manifest differs"):
                lab.experiment(snapshot)


if __name__ == "__main__":
    unittest.main()
