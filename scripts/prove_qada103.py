#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Strict production primitive proof with exact-source receipts."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
ANALYZED = ("codes/qec_proof_kernel.ads", "codes/qec_proof_kernel.adb")
CALLERS = ("codes/qec_linear_gf3.adb", "codes/qec_finite_circuit.adb",
           "codes/qec_toric.adb")
POLICY = ("spark/qec_production.gpr", "scripts/prove_qada103.py",
          ".github/workflows/proof.yml")
ARGS = ("-P", "spark/qec_production.gpr", "-u", "qec_proof_kernel.adb",
        "--mode=all", "--level=2", "--report=all", "--checks-as-errors=on",
        "--warnings=error", "--output=oneline", "-f")
OPEN = (
    "whole rank and row-space elimination correctness",
    "complete circuit composition and symplectic preservation",
    "all caller-side preconditions, conversions and indexing",
    "whole prepared-cache invariant and collision completeness",
    "full syndrome-only decoder and logical-classification correctness",
)


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def git(*args: str) -> bytes:
    return subprocess.run(["git", *args], cwd=ROOT, check=True,
                          stdout=subprocess.PIPE).stdout


def identities(paths: tuple[str, ...]) -> dict[str, str]:
    result = {}
    for path in paths:
        raw = (ROOT / path).read_bytes()
        if raw != git("show", "HEAD:" + path):
            raise ValueError("proof source differs from HEAD: " + path)
        result[path] = digest(raw)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path,
                        help="new evidence directory (must not exist)")
    args = parser.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    receipt = {
        "schema": "qec-ada.qada103.production-proof.v1",
        "commit": git("rev-parse", "HEAD").decode().strip(),
        "tree": git("rev-parse", "HEAD^{tree}").decode().strip(),
        "analyzed_sha256": identities(ANALYZED),
        "caller_context_not_proved_sha256": identities(CALLERS),
        "policy_sha256": identities(POLICY),
        "command": ["gnatprove", *ARGS],
        "open_obligations": list(OPEN),
        "status": "NOT_RUN",
        "returncode": None,
        "tool_version": None,
    }
    tool = shutil.which("gnatprove")
    log = b"GNATprove unavailable; no formal proof executed.\n"
    if tool:
        # PATH is an operator/CI trust boundary. Use the same selected
        # absolute executable for both calls; no user-supplied arguments,
        # shell interpretation, or generic command-dispatch helper.
        executable = str(Path(tool).absolute())
        version = subprocess.run(
            ["gnatprove", "--version"], executable=executable,
            cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            shell=False, check=False)
        receipt["tool_version"] = version.stdout.decode("utf-8", "replace").strip()
        log = version.stdout
        if version.returncode == 0:
            proof = subprocess.run(
                ["gnatprove", "-P", "spark/qec_production.gpr",
                 "-u", "qec_proof_kernel.adb", "--mode=all", "--level=2",
                 "--report=all", "--checks-as-errors=on", "--warnings=error",
                 "--output=oneline", "-f"],
                executable=executable, cwd=ROOT, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, shell=False, check=False)
            receipt["command"] = proof.args
            log = proof.stdout
            receipt["returncode"] = proof.returncode
            receipt["status"] = ("PASS" if proof.returncode == 0 and log.strip()
                                 else "FAIL")
    (out / "gnatprove.log").write_bytes(log)
    receipt["log_sha256"] = digest(log)
    # Retain actual diagnostics, not an invented VC count.
    (out / "receipt.json").write_text(
        json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    sys.stdout.write(log.decode("utf-8", "replace"))
    print("QADA-103:", receipt["status"])
    return 0 if receipt["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
