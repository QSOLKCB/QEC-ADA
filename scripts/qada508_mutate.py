"""Compile isolated one-change native mutants; compilation failure is NOT a kill."""
import hashlib
from pathlib import Path
import shutil
import subprocess
import tempfile

MUTANTS=(
 ("compiled_field_ring",501,"qec_four_state.adb",
  "return GF4'Val (Natural ((L xor H) or (2 * (M xor H))));",
  "return GF4'Val (Natural ((X * Y) mod 4));"),
 ("compiled_phase_sign",501,"qec_four_state.adb",
  "P => Shift_Phase (O.P, Z4'Pos (Mul (O.B, Z4'Val (Bits'Pos (J))))),",
  "P => Shift_Phase (O.P, 4 - Z4'Pos (Mul (O.B, Z4'Val (Bits'Pos (J))))),"),
 ("compiled_trace_dual",501,"qec_four_state.adb",
  "Bits'Val (2 * H + L)","Bits'Val (2 * L + H)"),
 ("compiled_packed_endian",501,"qec_four_state.adb",
  "return C0 or (2 * C1);","return C1 or (2 * C0);"),
 ("compiled_inverse_order",503,"qec_nexus_503.adb",
  "if Inverse then\n         Couple;\n         Local;",
  "if Inverse then\n         Local;\n         Couple;"),
 ("compiled_rank",502,"qec_ququart_oracle.adb",
  "(201, 402, 773, 554)","(201, 402, 773, 201)"),
 ("compiled_logical_residual",502,"qec_ququart_oracle.adb",
  "(Stabilizers (E and 1023) and Stabilizers (E / 1024));",
  "(Measure (E) = 0);"),
)
PROJECTS={
 501:("qec_four_state_cli",("qec_four_state.ads","qec_four_state.adb","qec_four_state_cli.adb")),
 502:("qec_ququart_oracle_cli",("qec_four_state.ads","qec_four_state.adb","qec_ququart_oracle.ads","qec_ququart_oracle.adb","qec_ququart_oracle_cli.adb")),
 503:("qec_nexus_503_cli",("qec_four_state.ads","qec_four_state.adb","qec_nexus_503.ads","qec_nexus_503.adb","qec_nexus_503_cli.adb")),
}
def require(ok,why):
    if not ok: raise RuntimeError(why)

def run(root,algebra_expected,trace_expected,census_hash):
    records=[]
    for name,n,file,old,new in MUTANTS:
        with tempfile.TemporaryDirectory(prefix="qada508-mutant-") as tmp:
            work=Path(tmp)
            (work/"dec").mkdir()
            binary,files=PROJECTS[n]
            for f in files:shutil.copyfile(root/"dec"/f,work/"dec"/f)
            shutil.copyfile(root/f"qada{n}.gpr",work/f"qada{n}.gpr")
            path=work/"dec"/file
            original=path.read_text()
            require(original.count(old)==1,"mutation anchor drift: "+name)
            changed=original.replace(old,new,1)
            require(changed!=original,"unchanged compiled mutant")
            path.write_text(changed)
            build=subprocess.run(["gprbuild","-p","-P",f"qada{n}.gpr","-cargs:Ada","-O2"],
                                 cwd=work,capture_output=True,timeout=120)
            require(build.returncode==0,"mutant did not compile: "+name+" "+build.stderr.decode(errors="replace"))
            exe=work/"build/bin"/binary
            require(exe.is_file(),"mutant executable missing")
            if name=="compiled_field_ring":
                result=subprocess.run([str(exe),"compose","gf4.v1","0","0","2","gf4.v1","0","2","0"],capture_output=True,timeout=30)
                require(result.returncode==0 and result.stdout==b" 0 2 2\n","unexpected ring substitution witness")
                killed=result.stdout!=b" 2 2 2\n"
                reason="GF(4) trace pairing for 2*2 requires phase 2, not ring phase 0"
                observed=hashlib.sha256(result.stdout).hexdigest()
            elif n==501:
                result=subprocess.run([str(exe),"dump"],capture_output=True,timeout=30)
                require(result.returncode==0,"algebra mutant did not produce transcript: "+name)
                killed=result.stdout!=algebra_expected
                reason="complete algebra differential"
                observed=hashlib.sha256(result.stdout).hexdigest()
            elif n==503:
                result=subprocess.run([str(exe),"trace","2","4","7","0","1"],capture_output=True,timeout=30)
                require(result.returncode==0,"inverse mutant did not produce trace")
                killed=result.stdout!=trace_expected
                reason="complete forward/inverse trace differential"
                observed=hashlib.sha256(result.stdout).hexdigest()
            elif name=="compiled_rank":
                result=subprocess.run([str(exe),"table"],capture_output=True,timeout=30)
                killed=result.returncode!=0 and not result.stdout and b"dependent checks" in result.stderr.lower()
                reason="native rank rejection before table output"
                observed=None
            else:
                census=work/"census.bin"
                result=subprocess.run([str(exe),"census",str(census)],capture_output=True,timeout=30)
                require(result.returncode==0 and census.is_file(),"residual mutant did not produce census")
                raw=census.read_bytes()
                require(len(raw)==5*1048576,"residual mutant incomplete census")
                observed=hashlib.sha256(raw).hexdigest()
                killed=observed!=census_hash
                reason="complete census logical-residual differential"
            require(killed,"SURVIVED compiled mutation: "+name)
            records.append({"id":name,"status":"KILLED","reason":reason,"compiled":True,
                            "source_sha256":hashlib.sha256(changed.encode()).hexdigest(),"observed_sha256":observed})
    return records
