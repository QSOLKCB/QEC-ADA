#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Independent bounded, read-only QAM-inspired structural adapter.

Local schema, not wire-compatible with the donor. No mathematical or
authorization authority is granted by a successful structural check.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile

import verify_qada200_sources as sources

MAX_BYTES = 262_144
MAX_RECORDS = 64
MAX_DEPTH = 8
KINDS = ("state", "layer", "op", "readout", "branch", "shell", "witness", "tensor")
RELATIONS = {
    "QClEq": ("state", "state"),
    "QAdmTransport": ("op", "state", "state"),
    "QRead": ("readout", "state", "witness"),
    "QTensorAdm": ("tensor", "tensor"),
}
SCHEMA = "qec-ada.qada200.context.v1"
REQUEST = "qec-ada.qada200.request.v1"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique_pairs(pairs):
    out = {}
    for key, value in pairs:
        require(key not in out, "duplicate JSON key")
        out[key] = value
    return out


def reject_number(_):
    raise ValueError("floating point/nonfinite JSON prohibited")


def parse(raw):
    require(type(raw) is bytes and len(raw) <= MAX_BYTES, "JSON size limit")
    # Bound structural nesting before calling the interpreter JSON parser.
    # Brackets within quoted strings and escaped quotes are not structure.
    depth = 0
    quoted = False
    escaped = False
    for byte in raw:
        if quoted:
            if escaped:
                escaped = False
            elif byte == 92:
                escaped = True
            elif byte == 34:
                quoted = False
        elif byte == 34:
            quoted = True
        elif byte in (91, 123):
            depth += 1
            require(depth <= MAX_DEPTH, "JSON depth limit")
        elif byte in (93, 125):
            depth -= 1
            require(depth >= 0, "invalid JSON nesting")
    try:
        return json.loads(raw.decode("ascii"), object_pairs_hook=unique_pairs,
                          parse_float=reject_number, parse_constant=reject_number)
    except (UnicodeError, RecursionError) as exc:
        raise ValueError("unsupported JSON") from exc


def canonical(value):
    # Restricted local schema uses ASCII, booleans, null and strings;
    # not a general RFC 8785 implementation for arbitrary JSON.
    return (json.dumps(value, ensure_ascii=True, sort_keys=True,
                       separators=(",", ":"), allow_nan=False) + "\n").encode("ascii")


def hash512(value):
    return hashlib.sha512(canonical(value)).hexdigest()


def fields(value, expected):
    require(type(value) is dict and set(value) == set(expected.split()), "unexpected fields")


def identifier(value):
    require(type(value) is str and re.fullmatch(r"[A-Za-z][A-Za-z0-9_.-]{0,63}", value),
            "invalid identifier")
    return value


def hexword(value, n):
    require(type(value) is str and re.fullmatch(r"[0-9a-f]{" + str(n) + "}", value),
            "invalid fixed-width hexadecimal value")


def records(value):
    require(type(value) is list and len(value) <= MAX_RECORDS, "record limit")
    return value


def text(value):
    require(type(value) is str and 0 < len(value) <= 256 and
            all(32 <= ord(ch) <= 126 for ch in value), "invalid evidence text")


def indexed(items, keys):
    out = {}
    for item in records(items):
        fields(item, keys)
        key = identifier(item["id"])
        require(key not in out, "duplicate record identifier")
        out[key] = item
    return out


def context_index(context):
    fields(context, "schema scope objects relations guards residuals")
    require(context["schema"] == SCHEMA, "context schema")
    require(context["scope"] in ("bounded", "local", "effective", "readout-dependent"),
            "invalid scope")
    objects = indexed(context["objects"], "id kind mask payload_sha512")
    for obj in objects.values():
        require(obj["kind"] in KINDS, "unknown object kind")
        hexword(obj["mask"], 16)  # 64 occupancy flags, not coefficient payload.
        hexword(obj["payload_sha512"], 128)
    relations = indexed(context["relations"], "id kind args status evidence")
    require(not set(objects) & set(relations), "ambiguous target")
    for rel in relations.values():
        require(type(rel["kind"]) is str and rel["kind"] in RELATIONS, "unknown relation")
        args = records(rel["args"])
        require(all(identifier(a) in objects for a in args), "unknown relation object")
        require(tuple(objects[a]["kind"] for a in args) == RELATIONS[rel["kind"]],
                "wrong relation signature")
        require(rel["status"] in ("declared", "open"), "invalid relation status")
        text(rel["evidence"])
    guards = indexed(context["guards"], "id target status evidence")
    for g in guards.values():
        require(identifier(g["target"]) in objects or g["target"] in relations,
                "unknown guard target")
        require(g["status"] in ("declared_clear", "open", "failed"), "invalid guard status")
        text(g["evidence"])
    residuals = indexed(context["residuals"], "id witness status evidence")
    for r in residuals.values():
        require(identifier(r["witness"]) in objects and
                objects[r["witness"]]["kind"] == "witness", "invalid residual witness")
        require(r["status"] in ("open", "declared_zero"), "invalid residual status")
        text(r["evidence"])
    return objects, relations, guards


def evaluate(context, request):
    objects, relations, guards = context_index(context)
    fields(request, "schema instruction target args guards")
    require(request["schema"] == REQUEST, "request schema")
    require(type(request["instruction"]) is str, "invalid instruction type")
    args = records(request["args"])
    gids = records(request["guards"])
    for value in args + gids:
        identifier(value)
    require(len(set(gids)) == len(gids), "duplicate request guard")
    instruction = request["instruction"]
    status, reason = "reject", "unsupported instruction or target"
    relevant = []
    if instruction == "EXPORT":
        require(request["target"] is None and not args and not gids, "invalid EXPORT")
        relevant = sorted(guards)
        status, reason = "continue", "context view only"
    elif instruction == "SCRUB":
        target = identifier(request["target"])
        relation = relations.get(target)
        if relation is not None and args == relation["args"]:
            relevant = sorted(gid for gid, g in guards.items()
                              if g["target"] == target or g["target"] in args)
            if any(gid not in relevant for gid in gids):
                reason = "unrelated or unknown request guard"
            elif relation["status"] == "open":
                status, reason = "guard", "relation declaration open"
            elif not any(guards[g]["target"] == target for g in relevant):
                status, reason = "guard", "missing relation-scoped guard"
            else:
                status, reason = "continue", "declared structure only"
        else:
            reason = "missing relation or exact ordered argument mismatch"
    if status == "continue" and any(guards[g]["status"] != "declared_clear" for g in relevant):
        status, reason = "guard", "applicable guard open or failed"
    # Copy via canonical representation: no aliased mutable return values.
    return json.loads(canonical({
        "status": status, "reason": reason, "applicable_guards": relevant,
        "context": context, "closure_proved": False,
        "mathematical_relations_proved": False, "authorization_granted": False,
    }))


def receipt(context, request):
    sources.inventory()  # Fail closed on modified local reference metadata.
    result = evaluate(context, request)
    body = {
        "schema": "qec-ada.qada200.receipt.v2",
        "hash_algorithm": "sha512",
        "source_manifest_sha256": sources.MANIFEST_SHA256,
        "implementation_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "source_verifier_sha256": hashlib.sha256(
            Path(sources.__file__).read_bytes()).hexdigest(),
        "context_sha512": hash512(context), "request_sha512": hash512(request),
        "request": request, "result": result,
        "source_execution": "NOT_RUN", "independent_donor_bytes": "NOT_CHECKED_BY_ADAPTER",
    }
    return {**body, "receipt_sha512": hash512(body)}


def read_bounded(path, limit=MAX_BYTES):
    with Path(path).open("rb") as stream:
        raw = stream.read(limit + 1)
    require(len(raw) <= limit, "file size limit")
    return raw


def publish(path, raw):
    # Same directory, atomic no-overwrite link on a supporting filesystem.
    path = Path(path)
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".qada200-", delete=False) as stream:
        temporary = Path(stream.name)
        try:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
            os.link(temporary, path)
        finally:
            temporary.unlink()


def verify(context, request, raw):
    # Reconstruct the entire receipt; a rehashed forged result cannot pass.
    require(raw == canonical(receipt(context, request)), "receipt replay mismatch")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("create", "verify"))
    p.add_argument("context", type=Path)
    p.add_argument("request", type=Path)
    p.add_argument("receipt", type=Path)
    a = p.parse_args()
    try:
        context, request = parse(read_bounded(a.context)), parse(read_bounded(a.request))
        if a.action == "create":
            result = receipt(context, request)
            publish(a.receipt, canonical(result))
            print("QADA-200 structural status:", result["result"]["status"])
        else:
            verify(context, request, read_bounded(a.receipt, 1_048_576))
            print("PASS QADA-200 exact semantic replay; no proof or authorization")
    except (OSError, ValueError, TypeError, RecursionError) as exc:
        p.exit(1, f"FAIL QADA-200: {exc}\n")


if __name__ == "__main__":
    main()
