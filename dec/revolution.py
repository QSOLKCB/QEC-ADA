# SPDX-License-Identifier: MPL-2.0
"""Guarded v6 candidate entry point; historical APIs and receipts are frozen."""
import json

from dec import glass_box as g
from dec import glass_reference as ref
from dec import observatory as obs
from dec import supervisor as sup
from routing import switchboard as sw

SCHEMA = "qada609.guard.v1"
LIMIT = 4194304


def require(ok, message):
    if not ok:
        raise ValueError(message)


def preflight(sources, native, future=None):
    """Exact expected receipt structure before replay, not native authentication."""
    require(type(sources) is tuple and 1 <= len(sources) <= obs.MAX_HISTORY
            and all(type(s) is obs.Source for s in sources), "history bound")
    require(type(native) is g.Native, "trusted native required")
    last = -1
    table = ref.representatives()
    for source in sources:
        epoch, rows = sw.decode_plan(source.plan)
        require(epoch > last, "history order")
        last = epoch
        allocations = sw.allocate(rows)
        wire = sw.decode_wire(source.plan, source.wire, rows)
        record = sw.load(source.receipt, sw.RECEIPT_LIMIT)
        sw.fields(record, "schema epoch plan_sha256 wire_sha256 native_sha256 rows scope proof receipt_sha256")
        require(type(record["rows"]) is list and len(record["rows"]) == len(rows), "receipt row count")
        expected_rows = []
        for row, claimed in zip(rows, record["rows"], strict=True):
            sw.fields(claimed, "id allocation transport execution glass")
            slot = allocations[row.id]
            transport = sw.continuity(row, slot, wire[row.id])
            execution = "NOT_RUN"
            nested = None
            if transport == "DELIVERED":
                # NATIVE_FAILURE is a claim that only actual replay can validate.
                execution = claimed["execution"]
                require(execution in ("COMPLETED", "NATIVE_FAILURE"), "execution status")
                if execution == "COMPLETED":
                    value = row.request
                    candidate = table.get(value.syndrome)
                    raw = f"{value.syndrome} {candidate if candidate is not None else -1}\n".encode("ascii")
                    request = value.record()
                    payload = {"schema": g.RECEIPT_SCHEMA, "request": request,
                               "request_sha256": g.digest(g.canonical(request)),
                               "native_sha256": native.sha256, "native_output_sha256": g.digest(raw),
                               "result": {"status": "FOUND" if candidate is not None else "NO_REPRESENTATIVE",
                                          "correction": candidate,
                                          "syndrome_consistent": True if candidate is not None else None,
                                          "logical_outcome": None},
                               "scope": "fixed-packed-radius-one", "proof": "NOT_RUN"}
                    nested = {**payload, "receipt_sha256": g.digest(g.canonical(payload))}
            expected_rows.append({"id": row.id, "allocation": slot.record() if slot else None,
                                  "transport": transport, "execution": execution, "glass": nested})
        payload = {"schema": sw.RECEIPT_SCHEMA, "epoch": epoch,
                   "plan_sha256": g.digest(source.plan), "wire_sha256": g.digest(source.wire),
                   "native_sha256": native.sha256, "rows": expected_rows,
                   "scope": "closed-logical-switchboard", "proof": "NOT_RUN"}
        expected = {**payload, "receipt_sha256": g.digest(g.canonical(payload))}
        require(source.receipt == g.canonical(expected), "historical receipt preflight mismatch")
    if future is not None:
        epoch, _ = sw.decode_plan(future)
        require(epoch > last, "future epoch must follow history")


def guard_proposal(future, proposal):
    """Reservation-subset gate, not a prediction of actual wire delivery."""
    if proposal["status"] != "PROPOSED_REVIEW_REQUIRED":
        return {"status": proposal["status"], "lost_reservations": [], "recommendation": None}
    original_epoch, original = sw.decode_plan(future)
    proposed_raw = g.canonical(proposal["plan"])
    proposed_epoch, proposed = sw.decode_plan(proposed_raw)
    require(proposal["plan_sha256"] == g.digest(proposed_raw), "proposal identity")
    require(original_epoch == proposed_epoch and len(original) == len(proposed), "proposal shape")
    for a,b in zip(original,proposed,strict=True):
        require((a.id,a.tick,a.ttl,a.request) == (b.id,b.tick,b.ttl,b.request)
                and b.route == "AUTO", "protected request changed")
    before = sw.allocate(original)
    after = sw.allocate(proposed)
    lost = [row.id for row in original if before[row.id] is not None and after[row.id] is None]
    return {"status": "WITHHELD_RESERVATION_LOSS" if lost else "REVIEW_REQUIRED",
            "lost_reservations": lost, "recommendation": None if lost else proposal["plan"],
            "original_reserved": sum(x is not None for x in before.values()),
            "proposed_reserved": sum(x is not None for x in after.values()),
            "scope": "simulated-reservations-only"}


def supervise(sources, native, future=None):
    preflight(sources,native,future)
    historical = sup.supervise(sources,native,future)
    payload = {"schema": SCHEMA, "historical_supervisor": historical,
               "guard": guard_proposal(future,historical["proposal"]),
               "execution_authority": False, "correction_authority": False,
               "scope": "optional-guarded-future-proposal", "proof": "NOT_RUN"}
    return {**payload,"receipt_sha256":g.digest(g.canonical(payload))}


def verify(sources,native,future,raw):
    require(type(raw) is bytes and 0 < len(raw) <= LIMIT,"guard receipt bound")
    require(raw == g.canonical(supervise(sources,native,future)),"guard replay mismatch")
    return True
