#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Deterministic GF(3) workload replay plus observational Linux measurements."""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import os
from pathlib import Path
import platform
import re
import statistics
import subprocess
import sys
import tempfile
import time

import verify_qada101_sources as provenance

ROOT = Path(__file__).resolve().parents[1]
BINARY = ROOT / "build/bin/qec_perf"
SCHEMA = "qec-ada.qada106.observatory.v1"
SHAPES = ((2, 2), (2, 3), (3, 2), (3, 3), (6, 6))
MODES = ("scalar", "cached", "opt")
ORDERS = tuple(itertools.permutations(MODES))
COUNT = 1024
SEED = "qada106-toric-v1"
BUILD = ("gprbuild", "-p", "-f", "-P", "qec_ada.gpr", "qec_perf.adb", "-cargs:Ada", "-O2")
SOURCE_PATHS = ("codes/qec_toric.ads", "codes/qec_toric.adb", "codes/qec_gf3.ads",
                "codes/qec_gf3.adb", "codes/qec_linear_gf3.ads", "codes/qec_linear_gf3.adb",
                "codes/qec_proof_kernel.ads", "codes/qec_proof_kernel.adb",
                "src/qec_perf.adb", "scripts/qada106_observatory.py", "qec_ada.gpr",
                "fixtures/qutrit-css-decoupling-v1.json",
                "fixtures/qada101_sources.json", "scripts/verify_qada101_sources.py",
                ".github/workflows/validate.yml")
METRICS = ("prepare_ns", "kernel_ns", "rss_kib", "process_ns")
LIMIT = 2_000_000


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("ascii")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def expanded(encoded, lx, ly):
    # Independent Laurent expansion: scatter each source column.
    rows, cols = encoded["rows"], encoded["cols"]
    m = [[0] * (cols*lx*ly) for _ in range(rows*lx*ly)]
    for r, c, terms in encoded["entries"]:
        for (dx, dy), weight in terms:
            for i, j in itertools.product(range(lx), range(ly)):
                a = (((i+dx)%lx)*ly + (j+dy)%ly)*rows+r
                b = (i*ly+j)*cols+c
                m[a][b] = (m[a][b]+weight)%3
    return m


def workload(lx, ly):
    """Identity, all single-site Paulis, then mixed-density deterministic tape."""
    if not all(type(v) is int and 2 <= v <= 6 for v in (lx, ly)):
        raise ValueError("period outside bounds")
    n = 2*lx*ly
    rows = [bytes(2*n)]
    for j in range(n):
        for a, b in itertools.product(range(3), repeat=2):
            if a or b:
                row = bytearray(2*n)
                row[j], row[n+j] = a, b
                rows.append(bytes(row))
    while len(rows) < COUNT:
        k = len(rows)
        density = (1, 10, 50, 100)[k % 4]
        row = bytearray(2*n)
        for j in range(n):
            h = hashlib.sha256(f"{SEED}:{lx}:{ly}:{k}:{j}".encode("ascii")).digest()
            if int.from_bytes(h[:2], "big") % 100 < density:
                value = 1 + h[2] % 8
                row[j], row[n+j] = divmod(value, 3)
        rows.append(bytes(row))
    return b"".join(bytes(v+48 for v in row)+b"\n" for row in rows)


def expected_output(tape, lx, ly, fixture):
    hx, hz = (expanded(fixture["toric"][side], lx, ly) for side in ("HX", "HZ"))
    n = 2*lx*ly
    output = []
    for line in tape.splitlines():
        if len(line) != 2*n or set(line)-set(b"012"):
            raise ValueError("invalid deterministic tape")
        x, z = [v-48 for v in line[:n]], [v-48 for v in line[n:]]
        s = [sum(a*b for a,b in zip(row,z))%3 for row in hx]
        s += [-sum(a*b for a,b in zip(row,x))%3 for row in hz]
        output.append(bytes(v+48 for v in s)+b"\n")
    return b"".join(output)


def corpus():
    provenance.audit()
    fixture = json.loads((ROOT / "fixtures/qutrit-css-decoupling-v1.json").read_bytes())
    cases = {}
    for lx, ly in SHAPES:
        tape = workload(lx, ly)
        out = expected_output(tape, lx, ly, fixture)
        cases[f"{lx}x{ly}"] = (lx, ly, tape, out)
    return cases


def deterministic(cases):
    return {"seed": SEED, "count_per_shape": COUNT, "modes": list(MODES),
            "cases": {name: {"shape": [lx,ly], "input_sha256": sha(tape),
                             "output_sha256": sha(out), "inputs": COUNT}
                      for name,(lx,ly,tape,out) in cases.items()}}


def source_identity():
    # Record committed source, reject changes to tracked bytes.
    subprocess.run(["git", "diff", "--quiet", "HEAD", "--"], cwd=ROOT,
                   check=True, shell=False, timeout=30)
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
                            capture_output=True, text=True, shell=False, timeout=30).stdout.strip()
    tree = subprocess.run(["git", "rev-parse", "HEAD^{tree}"], cwd=ROOT, check=True,
                          capture_output=True, text=True, shell=False, timeout=30).stdout.strip()
    if not all(re.fullmatch(r"[0-9a-f]{40}", v) for v in (commit,tree)):
        raise ValueError("invalid Git identities")
    return {"commit": commit, "tree": tree,
            "files": {p: sha((ROOT/p).read_bytes()) for p in SOURCE_PATHS},
            "binary_sha256": sha(BINARY.read_bytes())}


def parse_sample(raw, expected, count):
    # Compare exact ordered output bytes (not a weak aggregate checksum).
    parts = raw.split(b"\n", 4)
    if len(parts) != 5 or parts[4] != expected:
        raise ValueError("native full syndrome output mismatch")
    names = ("prepare_ns", "kernel_ns", "rss_kib", "count")
    fields = {}
    for name, line in zip(names, parts[:4]):
        m = re.fullmatch(name.encode("ascii")+rb"=([1-9][0-9]*)", line)
        if m is None:
            raise ValueError("invalid native observation field: " + name)
        fields[name] = int(m[1])
    if fields.pop("count") != count:
        raise ValueError("native workload count mismatch")
    fields["output_sha256"] = sha(parts[4])
    return fields


def sample(mode, case):
    lx,ly,tape,expected = case
    if mode not in MODES or (lx,ly) not in SHAPES:
        raise ValueError("unknown benchmark case")
    start = time.perf_counter_ns()
    p = subprocess.run(["qec_perf", mode, str(lx), str(ly), str(COUNT)],
                       executable=str(BINARY), cwd=ROOT, input=tape,
                       capture_output=True, shell=False, check=False, timeout=60)
    elapsed = time.perf_counter_ns()-start
    if p.returncode or p.stderr:
        raise ValueError("native benchmark failed: " + p.stderr[:400].decode("utf-8","replace"))
    data = parse_sample(p.stdout, expected, COUNT)
    data["process_ns"] = elapsed
    return data


def summary(samples):
    out = {}
    for mode in MODES:
        group = [r for r in samples if r["mode"] == mode]
        out[mode] = {}
        for key in METRICS:
            values = sorted(r[key] for r in group)
            if len(values) != len(ORDERS) or any(type(v) is not int or v <= 0 for v in values):
                raise ValueError("invalid observation inventory")
            out[mode][key] = {"min": values[0], "median": statistics.median(values),
                              "p95_nearest_rank": values[(95*len(values)+99)//100-1],
                              "max": values[-1]}
    out["median_kernel_ratio_scalar_over_opt"] = (
        out["scalar"]["kernel_ns"]["median"] / out["opt"]["kernel_ns"]["median"])
    out["median_kernel_ratio_cached_over_opt"] = (
        out["cached"]["kernel_ns"]["median"] / out["opt"]["kernel_ns"]["median"])
    return out


def validate_observations(observations, cases):
    if set(observations) != set(cases):
        raise ValueError("missing observation case")
    for name, entry in observations.items():
        if set(entry) != {"samples", "summary"}:
            raise ValueError("invalid observation membership")
        samples = entry["samples"]
        expected_order = [(i, mode) for i, order in enumerate(ORDERS) for mode in order]
        if [(r["pair"],r["mode"]) for r in samples] != expected_order:
            raise ValueError("unbalanced or missing trials")
        for row in samples:
            if (set(row) != {"pair","mode","output_sha256",*METRICS}
                    or type(row["pair"]) is not int
                    or row["output_sha256"] != sha(cases[name][3])
                    or any(type(row[k]) is not int or row[k] <= 0 for k in METRICS)
                    or row["process_ns"] < row["prepare_ns"] + row["kernel_ns"]):
                raise ValueError("invalid sample identity or measurement")
        if canonical(entry["summary"]) != canonical(summary(samples)):
            raise ValueError("summary does not match raw observations")


def environment():
    compiler = subprocess.run(["gnat", "--version"], cwd=ROOT, check=True,
                              capture_output=True, text=True, shell=False, timeout=30).stdout
    cpu = next((line.partition(":")[2].strip() for line in
                Path("/proc/cpuinfo").read_text().splitlines()
                if line.startswith("model name")), "unknown")
    return {"platform": platform.platform(), "machine": platform.machine(),
            "cpu": cpu, "affinity": sorted(os.sched_getaffinity(0)),
            "python": platform.python_version(), "gnat_version": compiler,
            "clock": "Ada.Real_Time.Clock; Python perf_counter_ns for subprocess",
            "rss": "Linux VmHWM inside native process after workload before output"}


def measure():
    # Build fresh with fixed flags; all paths in the same executable.
    subprocess.run(["git", "diff", "--quiet", "HEAD", "--"], cwd=ROOT,
                   check=True, shell=False, timeout=30)
    build = subprocess.run(
        ["gprbuild", "-p", "-f", "-P", "qec_ada.gpr", "qec_perf.adb", "-cargs:Ada", "-O2"],
        cwd=ROOT, check=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        shell=False, timeout=180)
    identity = source_identity()
    cases = corpus()
    observations = {}
    for name, case in cases.items():
        # One complete untimed-in-report warmup process per mode.
        for mode in MODES:
            sample(mode, case)
        rows = []
        for i, order in enumerate(ORDERS):
            for mode in order:
                rows.append({"pair": i, "mode": mode, **sample(mode,case)})
        observations[name] = {"samples": rows, "summary": summary(rows)}
    validate_observations(observations, cases)
    if source_identity() != identity:
        raise ValueError("source or binary changed during measurement")
    evidence = deterministic(cases)
    data = {"schema": SCHEMA, "source": identity, "build": list(BUILD),
            "build_log": build.stdout.decode("utf-8","replace"),
            "environment": environment(), "deterministic": evidence,
            "deterministic_sha256": sha(canonical(evidence)), "observations": observations}
    return {**data, "sha256": sha(canonical(data))}


def verify(raw):
    if len(raw) > LIMIT:
        raise ValueError("oversize observatory receipt")
    data = json.loads(raw)
    if (type(data) is not dict or set(data) != {"schema","source","build","build_log",
            "environment","deterministic","deterministic_sha256","observations","sha256"}
            or data["schema"] != SCHEMA or canonical(data)+b"\n" != raw):
        raise ValueError("invalid receipt schema/canonical bytes")
    if data["sha256"] != sha(canonical({k:v for k,v in data.items() if k != "sha256"})):
        raise ValueError("receipt hash mismatch")
    if data["source"] != source_identity() or data["build"] != list(BUILD):
        raise ValueError("source, binary or build protocol mismatch")
    cases = corpus()
    evidence = deterministic(cases)
    if (data["deterministic"] != evidence
            or data["deterministic_sha256"] != sha(canonical(evidence))):
        raise ValueError("deterministic workload evidence mismatch")
    validate_observations(data["observations"], cases)
    for case in cases.values():
        for mode in MODES:
            sample(mode, case)
    # Timings are observations, not semantically reproducible or authenticated.
    return data


def publish(path, raw):
    temp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".qada106-",
                                         delete=False) as handle:
            temp = Path(handle.name)
            if handle.write(raw) != len(raw):
                raise OSError("incomplete receipt write")
            handle.flush()
            os.fsync(handle.fileno())
        os.link(temp, path)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("measure","verify"))
    p.add_argument("path", type=Path)
    a = p.parse_args()
    try:
        if sys.platform != "linux":
            raise ValueError("native VmHWM observation requires Linux")
        if a.action == "measure":
            data = measure()
            publish(a.path, canonical(data)+b"\n")
        else:
            if a.path.is_symlink() or not a.path.is_file() or a.path.stat().st_size > LIMIT:
                raise ValueError("invalid receipt path or size")
            data = verify(a.path.read_bytes())
        for name, entry in data["observations"].items():
            print(name, json.dumps(entry["summary"], sort_keys=True))
        print("PASS QADA-106 deterministic workload replay; timing observations not certified",
              data["deterministic_sha256"])
        return 0
    except (OSError, ValueError, TypeError, KeyError, ArithmeticError,
            subprocess.SubprocessError) as exc:
        print("FAIL QADA-106:", exc, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
