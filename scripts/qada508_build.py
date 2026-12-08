"""Compile and retain actual native executables at two GNAT optimization levels."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

ROOT=Path(__file__).resolve().parents[1]
PROJECTS={501:"qec_four_state_cli",502:"qec_ququart_oracle_cli",503:"qec_nexus_503_cli",
          504:"qec_switch_504_cli",505:"qec_harmonic_505_cli",506:"qec_information_506_cli",507:"qec_adaptive_507_cli"}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,default=ROOT/"build/qada508")
    a=p.parse_args()
    root=a.output.resolve()
    root.mkdir(parents=True,exist_ok=True)
    receipt={"gprbuild":subprocess.check_output(["gprbuild","--version"],text=True),
             "gnat":subprocess.check_output(["gnatls","-v"],text=True,stderr=subprocess.STDOUT),"builds":{}}
    for level in ("O0","O2"):
        dest=root/level
        dest.mkdir(exist_ok=True)
        records={}
        for n,binary in PROJECTS.items():
            cmd=["gprbuild","-f","-p","-P",f"qada{n}.gpr","-cargs:Ada","-"+level]
            log=subprocess.run(cmd,cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,check=False,timeout=120)
            (dest/f"qada{n}.log").write_bytes(log.stdout)
            if log.returncode:raise RuntimeError(f"build failed: {level} {n}; inspect {dest}")
            path=dest/binary
            shutil.copy2(ROOT/"build/bin"/binary,path)
            records[binary]={"command":cmd,"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),
                              "bytes":path.stat().st_size,"log_sha256":hashlib.sha256(log.stdout).hexdigest()}
        receipt["builds"][level]=records
    (root/"build.json").write_text(json.dumps(receipt,sort_keys=True,indent=2)+"\n")
    print(json.dumps({"status":"PASS","levels":["O0","O2"],"executables":14}))
if __name__=="__main__":main()
