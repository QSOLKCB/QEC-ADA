# SPDX-License-Identifier: MPL-2.0
"""Optional Lean execution gate. Missing tool is NOT_RUN, never PASS."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    source=ROOT/"formal/QADA608.lean"
    lean=shutil.which("lean")
    result={"schema":"qada608.proof.v1","source_sha256":hashlib.sha256(source.read_bytes()).hexdigest(),
            "scope":"abstract protected-field preservation and base4 arithmetic; no implementation refinement",
            "status":"NOT_RUN","refinement":"NOT_ESTABLISHED"}
    if lean is not None:
        try:
            version=subprocess.run([lean,"--version"],capture_output=True,check=True,timeout=30)
            run=subprocess.run([lean,str(source)],cwd=ROOT,capture_output=True,timeout=120)
            result.update(version=version.stdout.decode(errors="replace"),
                          output=(run.stdout+run.stderr).decode(errors="replace"),
                          status="PASS" if run.returncode==0 else "FAIL")
        except (OSError,subprocess.SubprocessError) as exc:
            result.update(status="FAIL",error=str(exc))
    with args.output.open("x") as out:
        json.dump(result,out,sort_keys=True,indent=2)
        out.write("\n")
    print(result["status"])
    return 1 if result["status"]=="FAIL" else 0


if __name__=="__main__":
    raise SystemExit(main())
