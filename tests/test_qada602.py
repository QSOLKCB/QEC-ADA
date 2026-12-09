# SPDX-License-Identifier: MPL-2.0
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import unittest
from unittest.mock import patch

from dec import glass_box as glass
from routing import switchboard as sw

ROOT = Path(__file__).resolve().parents[1]


def plan(rows, epoch=602):
    return glass.canonical({"schema": sw.PLAN_SCHEMA, "epoch": epoch, "requests": [
        {"id": ident, "tick": tick, "ttl": ttl, "route": route,
         "request": glass.request(syndrome).record()}
        for ident, tick, ttl, route, syndrome in rows]})


def oracle(rows):
    # Independent tick-by-tick occupancy enumeration, no free-time arithmetic.
    occupied = {"A": set(), "B": set()}
    answers = {}
    for ident, tick, ttl, route, _ in rows:
        choices = []
        for start in range(tick, tick + ttl):
            for lane, duration in (("A", 1), ("B", 2)):
                interval = set(range(start, start + duration))
                if ((route == lane or route == "AUTO") and start + duration <= tick + ttl
                        and not interval & occupied[lane]):
                    choices.append((start + duration, lane, start, interval))
        if choices:
            finish, lane, start, interval = min(choices, key=lambda item: item[:3])
            occupied[lane].update(interval)
            answers[ident] = {"route": lane, "start": start, "finish": finish}
        else:
            answers[ident] = None
    return answers


def configured():
    path = Path(sys.executable)
    return glass.Native(path, glass.file_digest(path))


class SwitchboardTests(unittest.TestCase):
    def test_schedule_oracle(self):
        rng = random.Random(602)
        for case in range(1000):
            tick = rng.randrange(4096)
            rows = []
            for i in range(rng.randrange(65)):
                tick = min(4095, tick + rng.randrange(3))
                rows.append((i + 1, tick, rng.randrange(1, 17),
                             rng.choice(("A", "B", "AUTO")), rng.randrange(256)))
            raw = plan(rows, case)
            slots = sw.allocate(sw.decode_plan(raw)[1])
            self.assertEqual({k: v.record() if v else None for k, v in slots.items()}, oracle(rows))
            self.assertEqual(sw.simulate(raw), sw.simulate(raw))

    def test_contention_and_boundary_ticks(self):
        rows = [(1, 4094, 1, "A", 0), (2, 4094, 1, "A", 0),
                (3, 4094, 2, "AUTO", 1), (4, 4095, 1, "A", 2)]
        slots = sw.allocate(sw.decode_plan(plan(rows))[1])
        self.assertEqual(slots[1].record(), {"route": "A", "start": 4094, "finish": 4095})
        self.assertIsNone(slots[2])
        self.assertEqual(slots[3].record(), {"route": "A", "start": 4095, "finish": 4096})
        self.assertIsNone(slots[4])
        self.assertEqual(sw.simulate(plan([])),
                         glass.canonical({"schema": sw.WIRE_SCHEMA,
                                          "plan_sha256": glass.digest(plan([])), "frames": []}))

    def test_fault_isolation_and_replay(self):
        raw = plan([(i, i * 3, 2, "A", i) for i in range(1, 7)]
                   + [(7, 30, 1, "B", 0), (8, 31, 2, "B", 0)])
        faults = dict(zip(range(1, 6), sw.FAULTS))
        wire = sw.simulate(raw, faults)
        native = configured()
        with patch.object(glass, "execute", side_effect=lambda value, _: {"syndrome": value.syndrome}) as call:
            result = sw.dispatch(raw, wire, native)
            self.assertEqual([row["transport"] for row in result["rows"]],
                             ["DROPPED", "DUPLICATE", "CORRUPT", "MISROUTED", "TIMEOUT",
                              "DELIVERED", "CAPACITY_TIMEOUT", "DELIVERED"])
            self.assertEqual([args.args[0].syndrome for args in call.call_args_list], [6, 0])
            for row in result["rows"]:
                self.assertEqual(row["execution"], "COMPLETED" if row["transport"] == "DELIVERED" else "NOT_RUN")
                if row["transport"] != "DELIVERED":
                    self.assertIsNone(row["glass"])
            self.assertTrue(sw.verify(raw, wire, native, glass.canonical(result)))
            forged = json.loads(glass.canonical(result))
            forged["rows"][0]["transport"] = "DELIVERED"
            forged.pop("receipt_sha256")
            forged["receipt_sha256"] = glass.digest(glass.canonical(forged))
            with self.assertRaises(ValueError):
                sw.verify(raw, wire, native, glass.canonical(forged))
        with patch.object(glass, "execute", side_effect=glass.NativeFailure("fixture")) as call:
            result = sw.dispatch(raw, wire, native)
            self.assertEqual(call.call_count, 2)
            self.assertEqual(result["rows"][5]["execution"], "NATIVE_FAILURE")
            self.assertIsNone(result["rows"][5]["glass"])
            self.assertEqual(result["rows"][5]["transport"], "DELIVERED")
        with self.assertRaises(ValueError):
            sw.simulate(raw, {7: "drop"})

    def test_wire_validation_and_no_partial_execution(self):
        raw = plan([(1, 0, 2, "A", 0), (2, 3, 2, "B", 1)])
        wire = sw.simulate(raw)
        native = configured()
        with patch.object(glass, "execute") as call:
            for update in ({"id": 99}, {"tick": True}, {"route": "C"}, {"payload_hex": "FF"},
                           {"payload_hex": "0"}, {"payload_hex": "00" * 513}, {"extra": 0}):
                obj = json.loads(wire)
                obj["frames"][-1].update(update)
                with self.assertRaises(ValueError):
                    sw.dispatch(raw, glass.canonical(obj), native)
            with self.assertRaises(ValueError):
                sw.dispatch(plan([(1, 0, 2, "A", 1)]), wire, native)
            for bad in (raw + b" ", b" " * (sw.PLAN_LIMIT + 1),
                        plan([(1, 0, 1, "A", 0), (1, 1, 1, "A", 0)]),
                        plan([(1, 1, 1, "A", 0), (2, 0, 1, "A", 0)]),
                        plan([(1, 0, 0, "A", 0)]),
                        plan([(1, 0, 1, "C", 0)]),
                        plan([(i+1, i, 1, "A", 0) for i in range(65)])):
                with self.assertRaises(ValueError):
                    sw.dispatch(bad, wire, native)
            obj = json.loads(raw)
            obj["requests"][-1]["request"]["error_truth"] = 1
            with self.assertRaises(ValueError):
                sw.dispatch(glass.canonical(obj), wire, native)
            call.assert_not_called()

    def test_unreserved_and_timing_mismatch(self):
        raw = plan([(1, 0, 1, "B", 0), (2, 3, 3, "A", 0)])
        obj = json.loads(sw.simulate(raw))
        obj["frames"].insert(0, {"id": 1, "route": "B", "tick": 1,
                                 "payload_hex": glass.canonical(glass.request(0).record()).hex()})
        obj["frames"][1]["tick"] += 1
        with patch.object(glass, "execute") as call:
            result = sw.dispatch(raw, glass.canonical(obj), configured())
            self.assertEqual([r["transport"] for r in result["rows"]],
                             ["UNRESERVED", "TIMING_MISMATCH"])
            call.assert_not_called()

    @unittest.skipUnless(os.environ.get("QADA602_NATIVE"), "native gate requires explicit executable")
    def test_native_route_equivalence_and_replay(self):
        path = Path(os.environ["QADA602_NATIVE"]).resolve()
        native = glass.Native(path, glass.file_digest(path))
        direct = [glass.execute(glass.request(s), native) for s in range(256)]
        records = []
        for route in ("A", "B"):
            for offset in range(0, 256, 64):
                raw = plan([(i + 1, 2*i, 2, route, offset+i) for i in range(64)], offset)
                wire = sw.simulate(raw)
                result = sw.dispatch(raw, wire, native)
                self.assertEqual([r["transport"] for r in result["rows"]], ["DELIVERED"] * 64)
                self.assertEqual([r["execution"] for r in result["rows"]], ["COMPLETED"] * 64)
                self.assertEqual([glass.canonical(r["glass"]) for r in result["rows"]],
                                 [glass.canonical(r) for r in direct[offset:offset+64]])
                self.assertTrue(sw.verify(raw, wire, native, glass.canonical(result)))
                records.append({"plan": json.loads(raw), "wire": json.loads(wire), "receipt": result})
        self.assertEqual(sum(r["result"]["status"] == "FOUND" for r in direct), 76)
        self.assertEqual(sum(r["result"]["status"] == "NO_REPRESENTATIVE" for r in direct), 180)
        raw = plan([(1, 0, 2, "A", 0), (2, 2, 2, "B", 0), (3, 4, 2, "A", 0)])
        wire = sw.simulate(raw, {1: "duplicate", 2: "corrupt"})
        result = sw.dispatch(raw, wire, native)
        self.assertEqual([r["execution"] for r in result["rows"]], ["NOT_RUN", "NOT_RUN", "COMPLETED"])
        self.assertEqual(result["rows"][2]["glass"], direct[0])
        self.assertTrue(sw.verify(raw, wire, native, glass.canonical(result)))
        records.append({"plan": json.loads(raw), "wire": json.loads(wire), "receipt": result})
        cmd = [sys.executable, "-m", "routing.switchboard", "--native", str(path),
               "--native-sha256", native.sha256]
        clean = plan([(1, 0, 2, "A", 0)])
        child = subprocess.run(cmd, input=clean, capture_output=True, check=True, cwd=ROOT)
        self.assertEqual(child.stdout, glass.canonical(sw.dispatch(clean, sw.simulate(clean), native)))
        bad = subprocess.run(cmd, input=b"{}", capture_output=True, cwd=ROOT)
        self.assertNotEqual(bad.returncode, 0)
        self.assertEqual(bad.stdout, b"")
        if os.environ.get("QADA602_EVIDENCE"):
            with Path(os.environ["QADA602_EVIDENCE"]).open("xb") as stream:
                stream.write(glass.canonical({"schema": "qada602.qualification.v1",
                                             "direct": direct, "batches": records}))


if __name__ == "__main__":
    unittest.main()
