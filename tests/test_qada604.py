# SPDX-License-Identifier: MPL-2.0
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from dec import glass_box as glass
from dec import glass_reference as reference
from dec import observatory as obs
from dec import triple_lattice as lat
from routing import switchboard as sw

ROOT = Path(__file__).resolve().parents[1]


def plan(epoch, syndromes, route="A"):
    return glass.canonical({"schema": sw.PLAN_SCHEMA, "epoch": epoch, "requests": [
        {"id": i+1, "tick": 2*i, "ttl": 2, "route": route,
         "request": glass.request(s).record()} for i, s in enumerate(syndromes)]})


def fixture_native():
    path = Path(sys.executable)
    return glass.Native(path, glass.file_digest(path))


def fixture_execute(value, native):
    # Explicit simulated execution; actual native gate below is separate.
    s = value.syndrome
    candidate = reference.representatives().get(s)
    raw = f"{s} {candidate if candidate is not None else -1}\n".encode()
    payload = {"schema": glass.RECEIPT_SCHEMA, "request": value.record(),
               "request_sha256": glass.digest(glass.canonical(value.record())),
               "native_sha256": native.sha256, "native_output_sha256": glass.digest(raw),
               "result": {"status": "FOUND" if candidate is not None else "NO_REPRESENTATIVE",
                          "correction": candidate,
                          "syndrome_consistent": True if candidate is not None else None,
                          "logical_outcome": None}, "scope": "fixed-packed-radius-one", "proof": "NOT_RUN"}
    return {**payload, "receipt_sha256": glass.digest(glass.canonical(payload))}


def get_grid(record):
    return lat.decode(lat.canonical(record))


def values(grid):
    return [grid.get(i) for i in range(grid.n**3)]


def independent_cells(syndromes):
    out = []
    for s in syndromes:
        if s is None:
            out.extend([None]*8)
        else:
            digits = []
            for _ in range(4):
                s, digit = divmod(s, 4)
                digits.append(digit)
            out.extend(digits + [None]*4)
    return out + [None]*(512-len(out))


def independent_projection(cells, n):
    anchors = {3: (0, 3, 7), 5: (0, 1, 3, 5, 7)}[n]
    return [cells[x+8*y+64*z] for z in anchors for y in anchors for x in anchors]


def rehash(obj):
    obj.pop("receipt_sha256", None)
    obj["receipt_sha256"] = glass.digest(glass.canonical(obj))
    return glass.canonical(obj)


class ObservatoryTests(unittest.TestCase):
    def test_lazy_and_noninterference(self):
        p = plan(1, (0, 85, 255))
        w = sw.simulate(p)
        native = fixture_native()
        with patch.object(glass, "execute", side_effect=fixture_execute) as call:
            with patch.object(lat, "pack", wraps=lat.pack) as packing, \
                 patch.object(lat, "projection_receipt", wraps=lat.projection_receipt) as projection:
                off, disabled = obs.run(p, w, native)
                self.assertIsNone(disabled)
                packing.assert_not_called()
                projection.assert_not_called()
                self.assertEqual(call.call_count, 3)
                on, no_views = obs.run(p, w, native, ())
                self.assertEqual(off, on)
                packing.assert_not_called()
                projection.assert_not_called()
                self.assertEqual(call.call_count, 6)
                self.assertIsNone(no_views["steps"][0]["quantization"]["source_lattice_sha256"])
                full, record = obs.run(p, w, native, (8,))
                self.assertEqual(full, off)
                self.assertEqual(packing.call_count, 1)
                projection.assert_not_called()
                self.assertEqual(call.call_count, 9)
                partial, record = obs.run(p, w, native, (3, 5))
                self.assertEqual(partial, off)
                self.assertEqual([c.args[1] for c in projection.call_args_list], [3, 5])
                self.assertEqual(call.call_count, 12)
                self.assertEqual([v["side"] for v in record["steps"][0]["quantization"]["views"]], [3, 5])
            for bad in ((8, 3), (3, 3), (True,), (4,), [3]):
                with self.assertRaises(ValueError):
                    obs.run(p, w, native, bad)
            self.assertEqual(call.call_count, 12)

    def test_observed_digits_and_faults(self):
        p = plan(2, (0, 255, 64, 128, 42, 7, 9))
        w = sw.simulate(p, {2: "drop", 3: "duplicate", 4: "corrupt", 5: "misroute", 6: "late"})
        native = fixture_native()
        def execute(value, native):
            if value.syndrome == 9:
                raise glass.NativeFailure("fixture")
            return fixture_execute(value, native)
        with patch.object(glass, "execute", side_effect=execute) as call:
            source, record = obs.run(p, w, native, (3, 5, 8))
            self.assertEqual([c.args[0].syndrome for c in call.call_args_list], [0, 9])
            step = record["steps"][0]
            rows = step["observation"]["rows"]
            self.assertEqual([r["measured_syndrome"] for r in rows], [0, None, None, None, None, None, 9])
            counts = step["observation"]["counts"]
            self.assertEqual(counts, {"rows": 7, "delivered": 2, "found": 1, "refused": 0,
                                      "native_failure": 1, "transport_failure": 5})
            self.assertEqual(step["governed_control"], {"decision": "NO_ACTION",
                "advisories": ["REVIEW_TRANSPORT", "REVIEW_EXECUTION"],
                "correction_authority": False, "future_request": None})
            expected = independent_cells([0, None, None, None, None, None, 9])
            for v in step["quantization"]["views"]:
                grid = get_grid(v["lattice"])
                self.assertEqual(values(grid), expected if grid.n == 8 else independent_projection(expected, grid.n))
                self.assertEqual(v["lattice_sha256"], grid.identity())
            self.assertEqual(step["observation"]["switch_receipt_sha256"], glass.digest(source.receipt))
            self.assertTrue(obs.verify((source,), native, (3, 5, 8), glass.canonical(record)))

    def test_history_and_forgery(self):
        native = fixture_native()
        with patch.object(glass, "execute", side_effect=fixture_execute) as call:
            sources = tuple(obs.capture(p, sw.simulate(p), native) for p in
                            (plan(3, (0,)), plan(4, (255,)), plan(5, ())))
            result = obs.observe(sources, native, (8,))
            previous = None
            for i, step in enumerate(result["steps"]):
                self.assertEqual(step["temporal_memory"]["index"], i)
                self.assertEqual(step["temporal_memory"]["previous_step_sha256"], previous)
                body = dict(step)
                previous = body.pop("step_sha256")
                self.assertEqual(previous, glass.digest(glass.canonical(body)))
            self.assertEqual(result["head_sha256"], previous)
            self.assertEqual(result["steps"][-1]["temporal_memory"]["cumulative_counts"]["rows"], 2)
            self.assertTrue(obs.verify(sources, native, (8,), glass.canonical(result)))
            bad = json.loads(glass.canonical(result))
            bad["steps"][0]["governed_control"]["correction_authority"] = True
            with self.assertRaises(ValueError):
                obs.verify(sources, native, (8,), rehash(bad))
            with self.assertRaises(ValueError):
                obs.verify(sources, native, (), glass.canonical(result))
            forged = json.loads(sources[0].receipt)
            forged["rows"][0]["glass"]["result"]["logical_outcome"] = "CORRECTED"
            fake = obs.Source(sources[0].plan, sources[0].wire, rehash(forged))
            with self.assertRaises(ValueError):
                obs.observe((fake,), native)
            before = call.call_count
            for seq in ((), sources[::-1], (sources[0],)*2, (sources[0],)*9):
                with self.assertRaises(ValueError):
                    obs.observe(seq, native)
            self.assertEqual(call.call_count, before)
            with self.assertRaises(ValueError):
                obs.Source(b" "* (sw.PLAN_LIMIT+1), b"x", b"x")

    def test_empty_and_zero_distinct(self):
        native = fixture_native()
        with patch.object(glass, "execute", side_effect=fixture_execute):
            p = plan(0, ())
            _, empty = obs.run(p, sw.simulate(p), native, (8,))
            p = plan(0, (0,))
            _, zero = obs.run(p, sw.simulate(p), native, (8,))
        a = get_grid(empty["steps"][0]["quantization"]["views"][0]["lattice"])
        b = get_grid(zero["steps"][0]["quantization"]["views"][0]["lattice"])
        self.assertEqual(a.payload, b.payload)
        self.assertNotEqual(a.mask, b.mask)
        self.assertEqual(values(b)[:8], [0, 0, 0, 0, None, None, None, None])

    @unittest.skipUnless(os.environ.get("QADA604_NATIVE"), "native gate requires executable")
    def test_native_noninterference_and_replay(self):
        path = Path(os.environ["QADA604_NATIVE"]).resolve(strict=True)
        native = glass.Native(path, glass.file_digest(path))
        sources = []
        for epoch, offset in enumerate(range(0, 256, 64)):
            p = plan(epoch, tuple(range(offset, offset+64)), "A" if epoch%2 == 0 else "B")
            w = sw.simulate(p)
            off, none = obs.run(p, w, native)
            self.assertIsNone(none)
            on, record = obs.run(p, w, native, (3, 5, 8))
            self.assertEqual(off, on)
            step = record["steps"][0]
            expected = independent_cells(range(offset, offset+64))
            for v in step["quantization"]["views"]:
                grid = get_grid(v["lattice"])
                self.assertEqual(values(grid), expected if grid.n == 8 else independent_projection(expected, grid.n))
            sources.append(on)
        p = plan(4, (0, 255, 7))
        w = sw.simulate(p, {2: "duplicate", 3: "corrupt"})
        off, _ = obs.run(p, w, native)
        on, _ = obs.run(p, w, native, (8,))
        self.assertEqual(off, on)
        sources.append(on)
        sources = tuple(sources)
        history = obs.observe(sources, native, (3, 5, 8))
        self.assertTrue(obs.verify(sources, native, (3, 5, 8), glass.canonical(history)))
        counts = history["steps"][-1]["temporal_memory"]["cumulative_counts"]
        self.assertEqual(counts, {"rows": 259, "delivered": 257, "found": 77, "refused": 180,
                                  "native_failure": 0, "transport_failure": 2})
        with tempfile.TemporaryDirectory() as tmp:
            args = [sys.executable, "-m", "dec.observatory", "--native", str(path),
                    "--native-sha256", native.sha256, "--views", "3", "5", "8"]
            for i, source in enumerate(sources):
                names = []
                for label, raw in (("plan", source.plan), ("wire", source.wire), ("receipt", source.receipt)):
                    name = Path(tmp)/f"{i}-{label}.json"
                    name.write_bytes(raw)
                    names.append(str(name))
                args.extend(["--source", *names])
            run = subprocess.run(args, cwd=ROOT, capture_output=True, check=True, timeout=60)
            self.assertEqual(run.stdout, glass.canonical(history))
            self.assertEqual(run.stderr, b"")
        if os.environ.get("QADA604_EVIDENCE"):
            with Path(os.environ["QADA604_EVIDENCE"]).open("xb") as stream:
                stream.write(glass.canonical({"schema": "qada604.qualification.v1",
                    "sources": [{"plan": json.loads(s.plan), "wire": json.loads(s.wire),
                                 "switch_receipt": json.loads(s.receipt)} for s in sources],
                    "observation": history}))


if __name__ == "__main__":
    unittest.main()
