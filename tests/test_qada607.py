# SPDX-License-Identifier: MPL-2.0
import itertools
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from dec import glass_box as glass
from dec import glass_reference as ref
from dec import observatory as obs
from dec import supervisor as sup
from routing import switchboard as sw

ROOT = Path(__file__).resolve().parents[1]


def plan(epoch, values, route="A"):
    return glass.canonical({"schema": sw.PLAN_SCHEMA, "epoch": epoch, "requests": [
        {"id": i+1, "tick": 2*i, "ttl": 2, "route": route,
         "request": glass.request(v).record()} for i,v in enumerate(values)]})


def fixture_native():
    path = Path(sys.executable)
    return glass.Native(path, glass.file_digest(path))


def fixture_execute(value, native):
    candidate = ref.representatives().get(value.syndrome)
    output = f"{value.syndrome} {candidate if candidate is not None else -1}\n".encode()
    payload = {"schema": glass.RECEIPT_SCHEMA, "request": value.record(),
               "request_sha256": glass.digest(glass.canonical(value.record())),
               "native_sha256": native.sha256, "native_output_sha256": glass.digest(output),
               "result": {"status": "FOUND" if candidate is not None else "NO_REPRESENTATIVE",
                          "correction": candidate,
                          "syndrome_consistent": True if candidate is not None else None,
                          "logical_outcome": None}, "scope": "fixed-packed-radius-one", "proof": "NOT_RUN"}
    return {**payload, "receipt_sha256": glass.digest(glass.canonical(payload))}


def capture(native, epoch, values, faults=None):
    p = plan(epoch, values)
    return obs.capture(p, sw.simulate(p, faults), native)


def counts(kind):
    value = dict.fromkeys(obs.COUNTERS, 0)
    if kind == "empty":
        return value
    value["rows"] = 1
    if kind == "bad":
        value["transport_failure"] = 1
    else:
        value["delivered"] = 1
        value[{"clean": "found", "refusal": "refused", "native": "native_failure"}[kind]] = 1
    return value


def oracle(history):
    # Independently classify a prefix via most recent two-event trigger.
    if "native" in history:
        return "HOLD"
    nonempty = [x for x in history if x != "empty"]
    kinds = ["bad" if x == "bad" else "clean" for x in nonempty]
    triggers = [(i, kinds[i]) for i in range(1,len(kinds)) if kinds[i] == kinds[i-1]]
    if triggers and triggers[-1][1] == "bad":
        return "REVIEW"
    return "WATCH" if kinds and kinds[-1] == "bad" else "CLEAR"


def rehash(record):
    record.pop("receipt_sha256", None)
    record["receipt_sha256"] = glass.digest(glass.canonical(record))
    return glass.canonical(record)


class SupervisorTests(unittest.TestCase):
    def test_exhaustive_governance(self):
        kinds = ("empty", "bad", "clean", "refusal", "native")
        for sequence in itertools.product(kinds, repeat=5):
            state = sup.State()
            for i, event in enumerate(sequence):
                state = sup.advance(state, counts(event))
                self.assertEqual(state.mode, oracle(sequence[:i+1]))
                self.assertLessEqual(state.bad, 2)
                self.assertLessEqual(state.clean, 2)
        with self.assertRaises(ValueError):
            sup.advance(sup.State(), {**counts("clean"), "rows": 2})
        with self.assertRaises(ValueError):
            sup.State("CLEAR", True, 0)

    def test_proposal_only_and_replay(self):
        native = fixture_native()
        future = plan(4, (101,102), "B")
        with patch.object(glass, "execute", side_effect=fixture_execute) as call:
            sources = (capture(native,1,(0,1),{2:"drop"}),
                       capture(native,2,(0,1),{2:"duplicate"}),
                       capture(native,3,()))
            call.reset_mock()
            result = sup.supervise(sources,native,future)
            self.assertEqual([a.args[0].syndrome for a in call.call_args_list],[0,0])
            self.assertEqual(result["state"]["mode"],"REVIEW")
            self.assertEqual(result["proposal"]["status"],"PROPOSED_REVIEW_REQUIRED")
            self.assertEqual(result["proposal"]["changed_ids"],[1,2])
            expected = json.loads(future)
            for row in expected["requests"]:
                row["route"] = "AUTO"
            self.assertEqual(result["proposal"]["plan"],expected)
            self.assertFalse(result["execution_authority"])
            self.assertFalse(result["correction_authority"])
            self.assertEqual(result["evidence_family"]["independent_votes"],0)
            self.assertEqual(result["diagnostic"]["input"]["slots"],[0,None,0,None])
            self.assertEqual(result["diagnostic"]["input_sha256"],result["spectral"]["input_sha256"])
            raw = glass.canonical(result)
            self.assertTrue(sup.verify(sources,native,future,raw))
            exported = sup.export(sources,native,future,raw)
            self.assertFalse(exported["execution_authority"])
            self.assertIn("OWNER_REVIEW",exported["open_obligations"])
            self.assertNotIn("plan",exported)
            for field, value in (("execution_authority",True),("correction_authority",True)):
                forged = json.loads(raw)
                forged[field] = value
                with self.assertRaises(ValueError):
                    sup.verify(sources,native,future,rehash(forged))
            forged = json.loads(raw)
            forged["proposal"]["plan"]["requests"][0]["request"]["syndrome"] = 7
            with self.assertRaises(ValueError):
                sup.verify(sources,native,future,rehash(forged))
            with self.assertRaises(ValueError):
                sup.verify(sources,native,plan(5,(101,102)),raw)
            self.assertTrue(all(a.args[0].syndrome == 0 for a in call.call_args_list))
            previous = None
            for step in result["trace"]:
                body = dict(step)
                ident = body.pop("step_sha256")
                self.assertEqual(body["previous_sha256"],previous)
                self.assertEqual(glass.digest(glass.canonical(body)),ident)
                previous = ident
            self.assertEqual(result["head_sha256"],previous)

    def test_native_failure_and_no_statistical_authority(self):
        native = fixture_native()
        def execute(value, native):
            if value.syndrome == 7:
                raise glass.NativeFailure("fixture")
            return fixture_execute(value,native)
        with patch.object(glass,"execute",side_effect=execute):
            sources = (capture(native,1,(7,)),capture(native,2,(0,1),{2:"drop"}),
                       capture(native,3,(0,1),{2:"drop"}))
            result = sup.supervise(sources,native,plan(4,(9,)))
            self.assertEqual(result["state"]["mode"],"HOLD")
            self.assertEqual(result["proposal"]["status"],"BLOCKED_NATIVE_FAILURE")
            self.assertIsNone(result["proposal"]["plan"])
        with patch.object(glass,"execute",side_effect=fixture_execute):
            sources = (capture(native,1,(0,1,2,3)*8),capture(native,2,(0,1,2,3)*8))
            result = sup.supervise(sources,native,plan(3,(9,)))
            self.assertEqual(result["state"]["mode"],"CLEAR")
            self.assertEqual(result["proposal"]["status"],"NO_CHANGE")
            self.assertEqual(sup.supervise(sources,native)["proposal"]["status"],"NO_FUTURE_PLAN")
            # Positive recurrence diagnostics cannot become a routing trigger.
            self.assertEqual(result["evidence_family"]["independent_votes"],0)

    def test_admission_before_replay(self):
        native = fixture_native()
        with patch.object(glass,"execute",side_effect=fixture_execute) as call:
            a = capture(native,1,(0,))
            b = capture(native,2,(0,))
            call.reset_mock()
            for sources,future in (((),None),((b,a),None),((a,a),None),((a,)*9,None),
                                   ((a,),plan(1,(7,))),((a,),b"{}"),((a,),plan(0,(7,)))):
                with self.assertRaises(ValueError):
                    sup.supervise(sources,native,future)
            call.assert_not_called()
            bad = json.loads(a.receipt)
            bad["rows"][0]["glass"]["result"]["logical_outcome"] = "CORRECTED"
            forged = obs.Source(a.plan,a.wire,rehash(bad))
            with self.assertRaises(ValueError):
                sup.supervise((forged,),native,plan(3,(7,)))
            self.assertEqual([x.args[0].syndrome for x in call.call_args_list],[0])

    def test_all_historical_wires_preflight_before_replay(self):
        native = fixture_native()
        with patch.object(glass, "execute", side_effect=fixture_execute) as call:
            a = capture(native, 1, (0,))
            b = capture(native, 2, (7, 9))
            future = plan(3, (101,))
            wrong_plan = json.loads(b.wire)
            wrong_plan["plan_sha256"] = glass.digest(a.plan)
            unknown_id = json.loads(b.wire)
            unknown_id["frames"][-1]["id"] = 65535
            invalid_payload = json.loads(b.wire)
            invalid_payload["frames"][-1]["payload_hex"] = "gg"
            unordered = json.loads(b.wire)
            unordered["frames"].reverse()
            bad_wires = (
                ("missing fields", b"{}\n"),
                ("wrong plan binding", glass.canonical(wrong_plan)),
                ("unknown request", glass.canonical(unknown_id)),
                ("malformed last frame", glass.canonical(invalid_payload)),
                ("unordered frames", glass.canonical(unordered)),
                ("noncanonical bytes", b.wire + b" "),
            )
            for label, wire in bad_wires:
                with self.subTest(label=label):
                    invalid = obs.Source(b.plan, wire, b.receipt)
                    call.reset_mock()
                    with self.assertRaises(ValueError):
                        sup.supervise((a, invalid), native, future)
                    call.assert_not_called()
            # A well-formed wire containing a genuine transport fault is admissible.
            dropped = capture(native, 2, (7, 9), {2: "drop"})
            call.reset_mock()
            result = sup.supervise((a, dropped), native, future)
            self.assertEqual([x.args[0].syndrome for x in call.call_args_list], [0, 7])
            self.assertEqual(result["state"]["mode"], "WATCH")
            self.assertEqual(result["diagnostic"]["input"]["slots"], [0, 7, None])

    def test_prior_owner_evidence(self):
        a = json.loads((ROOT/"fixtures/qada605_owner_outcomes.json").read_text())
        b = json.loads((ROOT/"fixtures/qada606_owner_qualification.json").read_text())
        self.assertEqual(b["regenerated_qada605_file_sha256"],a["experiment_file_sha256"])
        self.assertTrue(b["owner_file_digest_matches"])
        self.assertEqual(b["numeric_bins_compared"],18240)

    @unittest.skipUnless(os.environ.get("QADA607_NATIVE"), "native gate requires executable")
    def test_native_proposal_and_isolation(self):
        path = Path(os.environ["QADA607_NATIVE"]).resolve(strict=True)
        native = glass.Native(path,glass.file_digest(path))
        sources = (capture(native,1,(0,255,7),{2:"drop"}),
                   capture(native,2,(0,255,7),{2:"duplicate"}))
        future = plan(3,tuple(range(64)),"B")
        result = sup.supervise(sources,native,future)
        self.assertEqual(result["proposal"]["status"],"PROPOSED_REVIEW_REQUIRED")
        self.assertEqual(result["diagnostic"]["input"]["slots"],[0,None,7,0,None,7])
        raw = glass.canonical(result)
        self.assertTrue(sup.verify(sources,native,future,raw))
        # Explicit evaluator, outside the supervisor, dispatches both plans.
        proposed = glass.canonical(result["proposal"]["plan"])
        original_result = sw.dispatch(future,sw.simulate(future),native)
        proposed_result = sw.dispatch(proposed,sw.simulate(proposed),native)
        self.assertEqual([r["transport"] for r in original_result["rows"]],["DELIVERED"]*64)
        self.assertEqual([r["transport"] for r in proposed_result["rows"]],["DELIVERED"]*64)
        self.assertEqual([glass.canonical(r["glass"]) for r in original_result["rows"]],
                         [glass.canonical(r["glass"]) for r in proposed_result["rows"]])
        self.assertTrue(all(r["glass"] is not None for r in original_result["rows"]))
        self.assertTrue(all(r["glass"]["result"]["logical_outcome"] is None for r in proposed_result["rows"]))
        exported = sup.export(sources,native,future,raw)
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            args = [sys.executable,"-m","dec.supervisor","--native",str(path),
                    "--native-sha256",native.sha256]
            for i,source in enumerate(sources):
                names = []
                for label,data in (("p",source.plan),("w",source.wire),("r",source.receipt)):
                    name = tmp/f"{i}-{label}.json"
                    name.write_bytes(data)
                    names.append(str(name))
                args.extend(["--source",*names])
            (tmp/"future.json").write_bytes(future)
            (tmp/"receipt.json").write_bytes(raw)
            args.extend(["--future",str(tmp/"future.json")])
            child = subprocess.run(args,cwd=ROOT,capture_output=True,check=True,timeout=60)
            self.assertEqual(child.stdout,raw)
            child = subprocess.run(args+["--export",str(tmp/"receipt.json")],cwd=ROOT,
                                   capture_output=True,check=True,timeout=60)
            self.assertEqual(child.stdout,glass.canonical(exported))
        if os.environ.get("QADA607_EVIDENCE"):
            with Path(os.environ["QADA607_EVIDENCE"]).open("xb") as out:
                out.write(glass.canonical({"schema":"qada607.qualification.v1",
                    "sources":[{"plan":json.loads(x.plan),"wire":json.loads(x.wire),
                                "receipt":json.loads(x.receipt)} for x in sources],
                    "future":json.loads(future),"supervisor":result,"export":exported,
                    "explicit_evaluator":{"original":original_result,"proposed":proposed_result}}))


if __name__ == "__main__":
    unittest.main()
