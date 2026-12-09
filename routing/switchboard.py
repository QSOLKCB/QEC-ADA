# SPDX-License-Identifier: MPL-2.0
"""QADA-602: closed, deterministic whole-request transport, not a decoder."""
import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import re
import sys

from dec import glass_box as glass

PLAN_SCHEMA = "qada602.plan.v1"
WIRE_SCHEMA = "qada602.wire.v1"
RECEIPT_SCHEMA = "qada602.receipt.v1"
MAX_REQUESTS = 64
MAX_FRAMES = 2 * MAX_REQUESTS
PLAN_LIMIT = 65536
WIRE_LIMIT = 196608
RECEIPT_LIMIT = 524288
DURATION = (("A", 1), ("B", 2))
FAULTS = ("drop", "duplicate", "corrupt", "misroute", "late")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def integer(value, low, high):
    require(type(value) is int and low <= value <= high, "integer outside bound")
    return value


def fields(value, keys):
    require(type(value) is dict and set(value) == set(keys.split()), "unexpected record fields")


def load(raw, limit):
    require(type(raw) is bytes and 0 < len(raw) <= limit, "record byte bound")
    obj = json.loads(raw.decode("ascii"))
    require(glass.canonical(obj) == raw, "noncanonical record")
    return obj


@dataclass(frozen=True, slots=True)
class Row:
    id: int
    tick: int
    ttl: int
    route: str
    request: glass.Request


@dataclass(frozen=True, slots=True)
class Allocation:
    route: str
    start: int
    finish: int

    def record(self):
        return {"route": self.route, "start": self.start, "finish": self.finish}


def decode_plan(raw):
    obj = load(raw, PLAN_LIMIT)
    fields(obj, "schema epoch requests")
    require(obj["schema"] == PLAN_SCHEMA, "unsupported plan schema")
    integer(obj["epoch"], 0, 65535)
    items = obj["requests"]
    require(type(items) is list and 0 <= len(items) <= MAX_REQUESTS, "batch size")
    rows = []
    seen = set()
    last = -1
    for item in items:
        fields(item, "id tick ttl route request")
        ident = integer(item["id"], 1, 65535)
        tick = integer(item["tick"], 0, 4095)
        ttl = integer(item["ttl"], 1, 16)
        route = item["route"]
        require(type(route) is str and route in ("A", "B", "AUTO"), "unsupported route")
        require(ident not in seen and tick >= last, "duplicate ID or unordered schedule")
        value = glass.decode_request(glass.canonical(item["request"]))
        rows.append(Row(ident, tick, ttl, route, value))
        seen.add(ident)
        last = tick
    return obj["epoch"], tuple(rows)


def allocate(rows):
    """Half-open lane reservations; earliest finish, then A before B."""
    free = {"A": 0, "B": 0}
    result = {}
    for row in rows:
        candidates = []
        for route, duration in DURATION:
            if row.route not in (route, "AUTO"):
                continue
            start = max(row.tick, free[route])
            finish = start + duration
            if finish <= row.tick + row.ttl:
                candidates.append((finish, route, start))
        if candidates:
            finish, route, start = min(candidates)
            result[row.id] = Allocation(route, start, finish)
            free[route] = finish
        else:
            result[row.id] = None
    return result


def simulate(plan, faults=None):
    """Local deterministic fault laboratory. Fault labels never reach intake."""
    _, rows = decode_plan(plan)
    slots = allocate(rows)
    faults = {} if faults is None else faults
    require(type(faults) is dict, "fault map required")
    for ident, fault in faults.items():
        require(type(ident) is int and ident in slots and slots[ident] is not None
                and type(fault) is str and fault in FAULTS, "invalid fault assignment")
    frames = []
    for row in rows:
        slot = slots[row.id]
        fault = faults.get(row.id)
        if slot is None or fault == "drop":
            continue
        payload = glass.canonical(row.request.record())
        if fault == "corrupt":
            payload = bytes([payload[0] ^ 1]) + payload[1:]
        frame = {"id": row.id, "route": slot.route, "tick": slot.finish,
                 "payload_hex": payload.hex()}
        if fault == "misroute":
            frame["route"] = "B" if slot.route == "A" else "A"
        if fault == "late":
            frame["tick"] = row.tick + row.ttl + 1
        frames.append(frame)
        if fault == "duplicate":
            frames.append(dict(frame))
    frames.sort(key=lambda item: item["tick"])
    return glass.canonical({"schema": WIRE_SCHEMA, "plan_sha256": glass.digest(plan),
                            "frames": frames})


def decode_wire(plan, wire, rows):
    obj = load(wire, WIRE_LIMIT)
    fields(obj, "schema plan_sha256 frames")
    require(obj["schema"] == WIRE_SCHEMA and obj["plan_sha256"] == glass.digest(plan),
            "wire/plan identity mismatch")
    frames = obj["frames"]
    require(type(frames) is list and len(frames) <= MAX_FRAMES, "wire frame bound")
    grouped = {row.id: [] for row in rows}
    last = -1
    for frame in frames:
        fields(frame, "id route tick payload_hex")
        ident = integer(frame["id"], 1, 65535)
        tick = integer(frame["tick"], 0, 4112)
        route = frame["route"]
        payload = frame["payload_hex"]
        require(ident in grouped and tick >= last, "unknown ID or unordered wire")
        require(type(route) is str and route in ("A", "B"), "invalid wire route")
        require(type(payload) is str and len(payload) <= 2 * glass.LIMIT
                and len(payload) % 2 == 0 and re.fullmatch(r"[0-9a-f]*", payload) is not None,
                "invalid wire payload encoding")
        grouped[ident].append((route, tick, bytes.fromhex(payload)))
        last = tick
    return grouped


def continuity(row, slot, frames):
    if slot is None:
        return "UNRESERVED" if frames else "CAPACITY_TIMEOUT"
    if not frames:
        return "DROPPED"
    if len(frames) != 1:
        return "DUPLICATE"
    route, tick, payload = frames[0]
    if route != slot.route:
        return "MISROUTED"
    if tick > row.tick + row.ttl:
        return "TIMEOUT"
    if tick != slot.finish:
        return "TIMING_MISMATCH"
    if payload != glass.canonical(row.request.record()):
        return "CORRUPT"
    return "DELIVERED"


def dispatch(plan, wire, native):
    """Validate the complete closed batch before invoking any native decoder."""
    require(type(native) is glass.Native, "trusted native configuration required")
    epoch, rows = decode_plan(plan)
    slots = allocate(rows)
    grouped = decode_wire(plan, wire, rows)
    records = []
    for row in rows:
        slot = slots[row.id]
        status = continuity(row, slot, grouped[row.id])
        records.append({"id": row.id, "allocation": slot.record() if slot else None,
                        "transport": status, "execution": "NOT_RUN", "glass": None})
    # Execute in declared plan order, not concurrent wall-clock arrival order.
    for row, record in zip(rows, records):
        if record["transport"] == "DELIVERED":
            try:
                receipt = glass.execute(row.request, native)
            except (glass.NativeFailure, OSError):
                record["execution"] = "NATIVE_FAILURE"
            else:
                record["execution"] = "COMPLETED"
                record["glass"] = receipt
    payload = {"schema": RECEIPT_SCHEMA, "epoch": epoch,
               "plan_sha256": glass.digest(plan), "wire_sha256": glass.digest(wire),
               "native_sha256": native.sha256, "rows": records,
               "scope": "closed-logical-switchboard", "proof": "NOT_RUN"}
    return {**payload, "receipt_sha256": glass.digest(glass.canonical(payload))}


def verify(plan, wire, native, receipt):
    require(type(receipt) is bytes and 0 < len(receipt) <= RECEIPT_LIMIT, "receipt byte bound")
    require(receipt == glass.canonical(dispatch(plan, wire, native)), "switchboard replay mismatch")
    return True


def read_file(path, limit):
    with path.open("rb") as stream:
        return stream.read(limit + 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native", type=Path)
    parser.add_argument("--native-sha256")
    parser.add_argument("--wire", type=Path, help="explicit observed wire; default clean simulation")
    parser.add_argument("--emit-wire", action="store_true")
    parser.add_argument("--verify", type=Path)
    args = parser.parse_args()
    try:
        plan = sys.stdin.buffer.read(PLAN_LIMIT + 1)
        if args.emit_wire:
            require(args.wire is None and args.verify is None
                    and args.native is None and args.native_sha256 is None, "wire-only mode")
            output = simulate(plan)
        else:
            require(args.native is not None and args.native_sha256 is not None, "native pin required")
            native = glass.Native(args.native, args.native_sha256)
            wire = read_file(args.wire, WIRE_LIMIT) if args.wire is not None else simulate(plan)
            if args.verify is None:
                output = glass.canonical(dispatch(plan, wire, native))
            else:
                verify(plan, wire, native, read_file(args.verify, RECEIPT_LIMIT))
                output = glass.canonical({"status": "PASS", "scope": "semantic replay"})
    except (ValueError, OSError, RuntimeError, RecursionError) as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return 1
    sys.stdout.buffer.write(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
