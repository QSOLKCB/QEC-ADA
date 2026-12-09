# SPDX-License-Identifier: MPL-2.0
"""QADA-604: optional read-only observation of completed switchboard batches."""
import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import sys

from dec import glass_box as glass
from dec import triple_lattice as lattice
from routing import switchboard as switch

SCHEMA = "qada604.observatory.v1"
MAX_HISTORY = 8
RECEIPT_LIMIT = 1048576
SIDES = (3, 5, 8)
COUNTERS = ("rows", "delivered", "found", "refused", "native_failure", "transport_failure")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def views_checked(views):
    require(type(views) is tuple and all(type(n) is int and n in SIDES for n in views)
            and views == tuple(sorted(set(views))), "views must be a sorted unique tuple of sides")
    return views


@dataclass(frozen=True, slots=True)
class Source:
    plan: bytes
    wire: bytes
    receipt: bytes

    def __post_init__(self):
        for raw, limit in ((self.plan, switch.PLAN_LIMIT), (self.wire, switch.WIRE_LIMIT),
                           (self.receipt, switch.RECEIPT_LIMIT)):
            require(type(raw) is bytes and 0 < len(raw) <= limit, "source byte bound")


def capture(plan, wire, native):
    """Perform normal switchboard execution; retain exact immutable source bytes."""
    return Source(plan, wire, glass.canonical(switch.dispatch(plan, wire, native)))


def _state(source):
    # Only called after local capture or explicit switchboard replay verification.
    epoch, planned = switch.decode_plan(source.plan)
    receipt = json.loads(source.receipt)
    rows = []
    counts = dict.fromkeys(COUNTERS, 0)
    for slot, (request, result) in enumerate(zip(planned, receipt["rows"], strict=True)):
        delivered = result["transport"] == "DELIVERED"
        nested = result["glass"]
        status = nested["result"]["status"] if nested is not None else None
        rows.append({"slot": slot, "id": request.id, "tick": request.tick,
                     "allocation": result["allocation"], "transport": result["transport"],
                     "execution": result["execution"], "decoder_status": status,
                     "measured_syndrome": request.request.syndrome if delivered else None,
                     "glass_receipt_sha256": nested["receipt_sha256"] if nested is not None else None})
        counts["rows"] += 1
        counts["delivered"] += int(delivered)
        if not delivered:
            counts["transport_failure"] += 1
        elif result["execution"] == "NATIVE_FAILURE":
            counts["native_failure"] += 1
        elif status == "FOUND":
            counts["found"] += 1
        elif status == "NO_REPRESENTATIVE":
            counts["refused"] += 1
        else:
            raise ValueError("unexpected verified result")
    require(counts["rows"] == sum(counts[k] for k in COUNTERS[2:]),
            "observation partition mismatch")
    return {"epoch": epoch, "plan_sha256": glass.digest(source.plan),
            "wire_sha256": glass.digest(source.wire), "switch_receipt_sha256": glass.digest(source.receipt),
            "switch_payload_sha256": receipt["receipt_sha256"],
            "native_sha256": receipt["native_sha256"], "rows": rows, "counts": counts,
            "measurement_scope": "delivered-ideal-syndrome-only"}


def _quantize(state, views):
    # A slot is eight consecutive cells: four base-4 digits, then four absent.
    # Categorical digits are representation codes, not inferred GF(4) physics.
    record = {"mapping": "slot8-lsb-base4.v1", "requested_sides": list(views),
              "source_lattice_sha256": None, "views": []}
    if not views:
        return record
    cells = [None] * 512
    for row in state["rows"]:
        s = row["measured_syndrome"]
        if s is not None:
            offset = 8 * row["slot"]
            cells[offset:offset+4] = [(s >> (2*k)) & 3 for k in range(4)]
    grid = lattice.pack(8, 2, cells)
    record["source_lattice_sha256"] = grid.identity()
    for n in views:
        if n == 8:
            record["views"].append({"side": 8, "lattice": grid.record(),
                                    "lattice_sha256": grid.identity(), "projection": None})
        else:
            projection = lattice.projection_receipt(grid, n)
            record["views"].append({"side": n, "lattice": projection["target"],
                                    "lattice_sha256": projection["target_sha256"],
                                    "projection": projection})
    return record


def _control(counts):
    # Advisory flags only; no proposal, policy change, or dispatch capability.
    flags = [name for key, name in (("transport_failure", "REVIEW_TRANSPORT"),
                                   ("native_failure", "REVIEW_EXECUTION"),
                                   ("refused", "REVIEW_REFUSAL")) if counts[key]]
    return {"decision": "NO_ACTION", "advisories": flags, "correction_authority": False,
            "future_request": None}


def _assemble(sources, views):
    steps = []
    totals = dict.fromkeys(COUNTERS, 0)
    previous = None
    last_epoch = -1
    for i, source in enumerate(sources):
        state = _state(source)
        require(state["epoch"] > last_epoch, "history epochs must strictly increase")
        last_epoch = state["epoch"]
        for key in COUNTERS:
            totals[key] += state["counts"][key]
        step = {"observation": state, "quantization": _quantize(state, views),
                "governed_control": _control(state["counts"]),
                "temporal_memory": {"index": i, "previous_step_sha256": previous,
                                    "cumulative_counts": dict(totals)}}
        previous = glass.digest(glass.canonical(step))
        steps.append({**step, "step_sha256": previous})
    payload = {"schema": SCHEMA, "steps": steps, "head_sha256": previous,
               "scope": "read-only-closed-batch-observation", "proof": "NOT_RUN"}
    return {**payload, "receipt_sha256": glass.digest(glass.canonical(payload))}


def run(plan, wire, native, views=None):
    """Observer off: untouched dispatch. On: observe only the completed local result."""
    if views is not None:
        views_checked(views)
    source = capture(plan, wire, native)
    return source, None if views is None else _assemble((source,), views)


def observe(sources, native, views=()):
    """External/history admission requires actual fresh replay of every source."""
    views_checked(views)
    require(type(sources) is tuple and 1 <= len(sources) <= MAX_HISTORY
            and all(type(s) is Source for s in sources), "history bound or type")
    require(type(native) is glass.Native, "trusted native configuration required")
    epochs = [switch.decode_plan(s.plan)[0] for s in sources]
    require(all(a < b for a, b in zip(epochs, epochs[1:])), "history epochs must strictly increase")
    for source in sources:
        switch.verify(source.plan, source.wire, native, source.receipt)
    return _assemble(sources, views)


def verify(sources, native, views, receipt):
    require(type(receipt) is bytes and 0 < len(receipt) <= RECEIPT_LIMIT, "receipt byte bound")
    require(receipt == glass.canonical(observe(sources, native, views)), "observatory replay mismatch")
    return True


def read(path, limit):
    with Path(path).open("rb") as stream:
        return stream.read(limit + 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native", type=Path, required=True)
    parser.add_argument("--native-sha256", required=True)
    parser.add_argument("--source", nargs=3, action="append", required=True,
                        metavar=("PLAN", "WIRE", "SWITCH_RECEIPT"))
    parser.add_argument("--views", nargs="*", type=int, default=[])
    parser.add_argument("--verify", type=Path)
    args = parser.parse_args()
    try:
        require(1 <= len(args.source) <= MAX_HISTORY, "history bound")
        views = views_checked(tuple(args.views))
        native = glass.Native(args.native, args.native_sha256)
        sources = tuple(Source(read(p, switch.PLAN_LIMIT), read(w, switch.WIRE_LIMIT),
                               read(r, switch.RECEIPT_LIMIT)) for p, w, r in args.source)
        if args.verify is None:
            result = observe(sources, native, views)
        else:
            verify(sources, native, views, read(args.verify, RECEIPT_LIMIT))
            result = {"status": "PASS", "scope": "semantic replay"}
        output = glass.canonical(result)
    except (ValueError, OSError, RuntimeError, RecursionError) as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return 1
    sys.stdout.buffer.write(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
