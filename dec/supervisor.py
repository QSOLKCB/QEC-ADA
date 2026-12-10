# SPDX-License-Identifier: MPL-2.0
"""QADA-607: bounded advisory governance; no future execution authority."""
import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import sys

from dec import coincidence as c
from dec import glass_box as glass
from dec import observatory as obs
from dec import spectral_invariant as spectral
from routing import switchboard as sw

SCHEMA = "qada607.supervisor.v1"
POLICY = "transport-hysteresis-2.v1"
LIMIT = 2097152
EXPORT_SCHEMA = "qada607.export.v1"


def require(ok, message):
    if not ok:
        raise ValueError(message)


@dataclass(frozen=True, slots=True)
class State:
    mode: str = "CLEAR"
    bad: int = 0
    clean: int = 0

    def __post_init__(self):
        require(type(self.mode) is str and self.mode in ("CLEAR", "WATCH", "REVIEW", "HOLD"),
                "invalid state")
        require(type(self.bad) is int and 0 <= self.bad <= 2
                and type(self.clean) is int and 0 <= self.clean <= 2
                and not (self.bad and self.clean), "invalid streak")

    def record(self):
        return {"mode": self.mode, "bad": self.bad, "clean": self.clean}


def advance(state, counts):
    """Pure finite transition; empty batches neither escalate nor clear."""
    require(type(state) is State, "typed state required")
    require(type(counts) is dict and set(counts) == set(obs.COUNTERS)
            and all(type(v) is int and 0 <= v <= 64 for v in counts.values()),
            "invalid observation counts")
    require(counts["rows"] == counts["found"] + counts["refused"] +
            counts["native_failure"] + counts["transport_failure"]
            and counts["delivered"] == counts["found"] + counts["refused"] +
            counts["native_failure"], "invalid observation partition")
    if state.mode == "HOLD" or counts["native_failure"]:
        return State("HOLD")
    if not counts["rows"]:
        return state
    if counts["transport_failure"]:
        bad = min(2, state.bad + 1)
        return State("REVIEW" if state.mode == "REVIEW" or bad == 2 else "WATCH", bad, 0)
    clean = min(2, state.clean + 1)
    if state.mode == "REVIEW" and clean < 2:
        return State("REVIEW", 0, clean)
    return State("CLEAR", 0, clean)


def evidence(sources, native):
    """Replay history once, compute both diagnostics over the identical stream."""
    history = obs.observe(sources, native, ())
    values = tuple(row["measured_syndrome"] for step in history["steps"]
                   for row in step["observation"]["rows"])
    diagnostic = c.diagnose(values, 256)
    invariant = spectral.diagnose(values, 256)
    # Full identities are retained; neither rendering is an extra vote.
    require(diagnostic["input_sha256"] == invariant["input_sha256"],
            "diagnostic input mismatch")
    return history, diagnostic, invariant


def _future(future, latest):
    if future is None:
        return None
    epoch, rows = sw.decode_plan(future)
    require(epoch > latest, "future epoch must follow the history")
    return epoch, rows


def _proposal(state, future, parsed):
    if state.mode == "HOLD":
        return {"status": "BLOCKED_NATIVE_FAILURE", "plan": None, "changed_ids": []}
    if future is None:
        return {"status": "NO_FUTURE_PLAN", "plan": None, "changed_ids": []}
    if state.mode != "REVIEW":
        return {"status": "NO_CHANGE", "plan": None, "changed_ids": []}
    epoch, rows = parsed
    changed = [row.id for row in rows if row.route != "AUTO"]
    if not changed:
        return {"status": "NO_CHANGE", "plan": None, "changed_ids": []}
    proposed = json.loads(future)
    for row in proposed["requests"]:
        row["route"] = "AUTO"
    raw = glass.canonical(proposed)
    new_epoch, new_rows = sw.decode_plan(raw)
    require(new_epoch == epoch and len(new_rows) == len(rows), "proposal shape mismatch")
    for old, new in zip(rows, new_rows):
        require((old.id, old.tick, old.ttl, old.request) ==
                (new.id, new.tick, new.ttl, new.request) and new.route == "AUTO",
                "proposal changes protected fields")
    return {"status": "PROPOSED_REVIEW_REQUIRED", "plan": proposed,
            "plan_sha256": glass.digest(raw), "changed_ids": changed}


def supervise(sources, native, future=None):
    """Historical replay is allowed; future plan is validated but never executed."""
    require(type(sources) is tuple and 1 <= len(sources) <= obs.MAX_HISTORY
            and all(type(x) is obs.Source for x in sources), "history bound")
    require(type(native) is glass.Native, "trusted native required")
    plans = [sw.decode_plan(x.plan) for x in sources]
    epochs = [epoch for epoch, _ in plans]
    require(all(a < b for a,b in zip(epochs, epochs[1:])), "history order")
    parsed = _future(future, epochs[-1])
    # Admit every historical wire before any source can launch native replay.
    # Valid transport faults remain observations; do not require clean delivery.
    for source, (_, rows) in zip(sources, plans, strict=True):
        sw.decode_wire(source.plan, source.wire, rows)
    history, diagnostic, invariant = evidence(sources, native)
    state = State()
    trace = []
    previous = None
    for step in history["steps"]:
        observation = step["observation"]
        before = state
        state = advance(state, observation["counts"])
        entry = {"epoch": observation["epoch"], "observation_step_sha256": step["step_sha256"],
                 "before": before.record(), "after": state.record(),
                 "counts": observation["counts"], "previous_sha256": previous}
        previous = glass.digest(glass.canonical(entry))
        trace.append({**entry, "step_sha256": previous})
    decisions = diagnostic["decisions"]
    advisories = []
    if any(d["status"] in ("HARMONIC_CANDIDATE", "AMBIGUOUS") for d in decisions.values()):
        advisories.append("REVIEW_RECURRENCE")
    if any(d["status"] == "INSUFFICIENT" for d in decisions.values()):
        advisories.append("INSUFFICIENT_DIAGNOSTIC_EVIDENCE")
    if decisions["friedman"]["status"] != decisions["kasiski"]["status"] or (
            decisions["friedman"]["candidate"] != decisions["kasiski"]["candidate"]):
        advisories.append("DETECTOR_DISAGREEMENT")
    payload = {"schema": SCHEMA, "policy": POLICY, "history": history,
               "diagnostic": diagnostic, "spectral": invariant,
               "evidence_family": {"id": diagnostic["input_sha256"],
                                   "independent_votes": 0, "statistical_authority": False},
               "advisories": advisories, "trace": trace, "head_sha256": previous,
               "state": state.record(), "future_plan_sha256": glass.digest(future) if future is not None else None,
               "proposal": _proposal(state, future, parsed),
               "correction_authority": False, "execution_authority": False,
               "scope": "closed-history-transport-proposal", "proof": "NOT_RUN"}
    return {**payload, "receipt_sha256": glass.digest(glass.canonical(payload))}


def verify(sources, native, future, raw):
    require(type(raw) is bytes and 0 < len(raw) <= LIMIT, "supervisor receipt bound")
    require(raw == glass.canonical(supervise(sources, native, future)), "supervisor replay mismatch")
    return True


def export(sources, native, future, raw):
    """Optional plain-data adapter; replay required, no external framework dependency."""
    verify(sources, native, future, raw)
    record = json.loads(raw)
    payload = {"schema": EXPORT_SCHEMA, "supervisor_receipt_sha256": record["receipt_sha256"],
               "evidence_family": record["evidence_family"], "state": record["state"],
               "advisories": record["advisories"], "proposal_status": record["proposal"]["status"],
               "execution_authority": False, "correction_authority": False,
               "open_obligations": ["OWNER_REVIEW", "FUTURE_ADMISSION", "NO_FORMAL_PROOF"]}
    return {**payload, "export_sha256": glass.digest(glass.canonical(payload))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native", type=Path, required=True)
    parser.add_argument("--native-sha256", required=True)
    parser.add_argument("--source", nargs=3, action="append", required=True,
                        metavar=("PLAN", "WIRE", "SWITCH_RECEIPT"))
    parser.add_argument("--future", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--verify", type=Path)
    mode.add_argument("--export", type=Path)
    args = parser.parse_args()
    try:
        require(1 <= len(args.source) <= obs.MAX_HISTORY, "history bound")
        native = glass.Native(args.native, args.native_sha256)
        sources = tuple(obs.Source(obs.read(p, sw.PLAN_LIMIT), obs.read(w, sw.WIRE_LIMIT),
                                   obs.read(r, sw.RECEIPT_LIMIT)) for p,w,r in args.source)
        future = obs.read(args.future, sw.PLAN_LIMIT) if args.future is not None else None
        if args.verify is not None:
            verify(sources, native, future, obs.read(args.verify, LIMIT))
            output = {"status": "PASS", "scope": "semantic replay"}
        elif args.export is not None:
            output = export(sources, native, future, obs.read(args.export, LIMIT))
        else:
            output = supervise(sources, native, future)
        raw = glass.canonical(output)
    except (ValueError, OSError, RuntimeError, RecursionError) as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return 1
    sys.stdout.buffer.write(raw)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
