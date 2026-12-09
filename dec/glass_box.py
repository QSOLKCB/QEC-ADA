# SPDX-License-Identifier: MPL-2.0
"""Optional typed boundary around the unchanged native packed decoder."""
import argparse
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

from . import glass_reference as reference

REQUEST_SCHEMA = "qada601.request.v1"
RECEIPT_SCHEMA = "qada601.receipt.v1"
MODEL = "packed-ququart.v1"
POLICY = "radius-one.v1"
LIMIT = 512
RECEIPT_LIMIT = 4096
HEX = re.compile(r"[0-9a-f]{64}")


def canonical(record):
    return (json.dumps(record, sort_keys=True, separators=(",", ":"),
                       ensure_ascii=True, allow_nan=False) + "\n").encode("ascii")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def model_definition():
    return {"model": MODEL, "sites": 5, "dimension": 4,
            "lane_generators": list(reference.GENERATORS),
            "encoding": "phase-free:lane0-X0..4-Z5..9;lane1-X10..14-Z15..19",
            "syndrome": "lane0-checks0..3;lane1-checks4..7",
            "correction": "xor"}


MODEL_SHA256 = digest(canonical(model_definition()))


@dataclass(frozen=True, slots=True)
class Request:
    model: str
    model_sha256: str
    policy: str
    syndrome: int

    def __post_init__(self):
        if (type(self.model) is not str or self.model != MODEL
                or type(self.model_sha256) is not str or self.model_sha256 != MODEL_SHA256
                or type(self.policy) is not str or self.policy != POLICY):
            raise ValueError("unsupported model, identity or policy")
        reference.bounded(self.syndrome, 256)

    def record(self):
        return {"schema": REQUEST_SCHEMA, "model": self.model,
                "model_sha256": self.model_sha256, "policy": self.policy,
                "syndrome": self.syndrome}


def request(syndrome):
    return Request(MODEL, MODEL_SHA256, POLICY, syndrome)


def decode_request(raw):
    if type(raw) is not bytes or not 0 < len(raw) <= LIMIT:
        raise ValueError("request byte bound")
    obj = json.loads(raw.decode("ascii"))
    if (type(obj) is not dict or set(obj) != {"schema", "model", "model_sha256", "policy", "syndrome"}
            or obj["schema"] != REQUEST_SCHEMA):
        raise ValueError("invalid request fields")
    value = Request(obj["model"], obj["model_sha256"], obj["policy"], obj["syndrome"])
    if raw != canonical(value.record()):
        raise ValueError("noncanonical request")
    return value


class NativeFailure(RuntimeError):
    """No result or receipt may be published for an execution failure."""


def file_digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


@dataclass(frozen=True, slots=True)
class Native:
    executable: Path
    sha256: str

    def __post_init__(self):
        if type(self.sha256) is not str or HEX.fullmatch(self.sha256) is None:
            raise ValueError("expected native executable SHA-256 required")
        object.__setattr__(self, "executable", Path(self.executable).resolve(strict=True))
        if not self.executable.is_file():
            raise ValueError("native executable must be a normal file")

    def check(self):
        if file_digest(self.executable) != self.sha256:
            raise NativeFailure("native executable identity mismatch")


def execute(value, native):
    """Admit only a typed syndrome, never physical errors or evaluator labels."""
    if type(value) is not Request or type(native) is not Native:
        raise ValueError("typed request and trusted native configuration required")
    # Revalidate even a locally reconstructed instance.
    value = decode_request(canonical(value.record()))
    native.check()
    try:
        run = subprocess.run([str(native.executable), "decode", MODEL, str(value.syndrome)],
                             stdin=subprocess.DEVNULL, capture_output=True, check=True,
                             timeout=10)
    except (OSError, subprocess.SubprocessError) as exc:
        raise NativeFailure("native execution failed") from exc
    native.check()
    candidate = reference.representatives().get(value.syndrome)
    expected = f"{value.syndrome} {candidate if candidate is not None else -1}\n".encode("ascii")
    if run.stdout != expected or run.stderr:
        raise NativeFailure("native/reference decision mismatch")
    if candidate is not None and reference.measure(candidate) != value.syndrome:
        raise NativeFailure("independent residual mismatch")
    result = {"status": "FOUND" if candidate is not None else "NO_REPRESENTATIVE",
              "correction": candidate,
              "syndrome_consistent": True if candidate is not None else None,
              "logical_outcome": None}
    payload = {"schema": RECEIPT_SCHEMA, "request": value.record(),
               "request_sha256": digest(canonical(value.record())),
               "native_sha256": native.sha256,
               "native_output_sha256": digest(run.stdout),
               "result": result, "scope": "fixed-packed-radius-one",
               "proof": "NOT_RUN"}
    return {**payload, "receipt_sha256": digest(canonical(payload))}


def verify(value, native, receipt):
    """Re-execute independently; a rehashed forged receipt is not sufficient."""
    if type(receipt) is not bytes or not 0 < len(receipt) <= RECEIPT_LIMIT:
        raise ValueError("receipt byte bound")
    if receipt != canonical(execute(value, native)):
        raise ValueError("receipt replay mismatch")
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native", type=Path, required=True)
    parser.add_argument("--native-sha256", required=True)
    parser.add_argument("--verify", type=Path)
    parser.add_argument("--request", type=int, metavar="SYNDROME",
                        help="emit a canonical request without invoking the decoder")
    args = parser.parse_args()
    try:
        if args.request is not None:
            if args.verify is not None:
                raise ValueError("request generation and verification are separate")
            output = canonical(request(args.request).record())
        else:
            value = decode_request(sys.stdin.buffer.read(LIMIT + 1))
            native = Native(args.native, args.native_sha256)
            if args.verify is not None:
                with args.verify.open("rb") as stream:
                    verify(value, native, stream.read(RECEIPT_LIMIT + 1))
                output = canonical({"status": "PASS", "scope": "semantic replay"})
            else:
                output = canonical(execute(value, native))
    except (ValueError, OSError, RuntimeError, RecursionError) as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return 1
    sys.stdout.buffer.write(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
