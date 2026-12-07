# SPDX-License-Identifier: MPL-2.0
"""Native batch adapter: input is model definition and syndromes only."""
from pathlib import Path
import subprocess
from .interface import answer, digits, require, loaded_source
import sys

LOADED_SHA=loaded_source(__file__,sys._getframe().f_code)
from .models import fixed, toric

ROOT=Path(__file__).resolve().parents[1]
BINARY=ROOT/"build/bin/qec_decoder_cli"
CLASSIFIER=ROOT/"build/bin/qec_binary_cli"
MAX_ROWS=8192


def word(row):
    return "".join(map(str,row))


def native_args(code):
    require(code.p==3,"native lookup supports GF(3) only")
    if code.name=="fixed5":
        require(code==fixed(),"fixed model definition mismatch")
        return ["fixed"]
    if code.name.startswith("config-"):
        require(code.n<=5 and len(code.rows)<=4,"configurable model outside bounds")
        return ["config",str(code.n),*map(word,code.rows)]
    if (len(code.name)==7 and code.name.startswith("toric")
            and all(c in "23456" for c in code.name[5:])):
        lx,ly=map(int,code.name[5:])
        require(code==toric(lx,ly),"toric model definition mismatch")
        return ["toric",str(lx),str(ly)]
    raise ValueError("unsupported native model")


def native_batch(code,targets):
    require(type(targets) in (tuple,list) and 0<len(targets)<=MAX_ROWS,
            "native batch outside bounds")
    targets=tuple(digits(t,len(code.rows),3) for t in targets)
    args=native_args(code)
    proc=subprocess.run([str(BINARY.resolve(strict=True)),*args],
                        input="".join(word(t)+"\n" for t in targets),
                        text=True,encoding="ascii",capture_output=True,check=True,
                        timeout=60,shell=False,cwd=ROOT)
    require(not proc.stderr,"unexpected native diagnostics")
    lines=proc.stdout.splitlines()
    prefix=["ROW "+word(row) for row in code.rows]
    require(lines[:len(prefix)]==prefix,"native ordered check definition mismatch")
    lines=lines[len(prefix):]
    require(len(lines)==len(targets)+1 and lines[0] in
            ("MODEL READY","MODEL CODE_REFUSED"),"invalid native model header")
    ready=lines[0]=="MODEL READY"
    results=[]
    for target,line in zip(targets,lines[1:]):
        parts=line.split(" ")
        require(parts[0] in ("FOUND","AMBIGUOUS","NO_REPRESENTATIVE","CODE_REFUSED")
                and (ready==(parts[0]!="CODE_REFUSED")),"invalid native disposition")
        correction=None
        if parts[0]=="FOUND":
            require(len(parts)==2 and len(parts[1])==2*code.n and
                    set(parts[1])<=set("012"),"malformed native correction")
            correction=tuple(map(int,parts[1]))
        else:
            require(len(parts)==1,"native refusal carries correction")
        results.append(answer(code,"native_radius_one",target,parts[0],correction))
    return tuple(results)


def binary_classify(code,residual):
    require(code.p==2,"native classifier requires GF(2)")
    residual=digits(residual,2*code.n,2)
    hx,hz=[],[]
    seen_z=False
    for row in code.rows:
        x,z=row[:code.n],row[code.n:]
        require(not(any(x) and any(z)) and (any(x) or any(z)),"non-CSS row")
        if any(z):
            seen_z=True
            hz.append(z)
        else:
            require(not seen_z,"CSS rows must be X then Z")
            hx.append(x)
    require(bool(hx) and bool(hz),"both CSS sectors required")
    p=subprocess.run([str(CLASSIFIER.resolve(strict=True)),str(code.n),str(len(hx)),
                      str(len(hz)),word(residual[:code.n]),word(residual[code.n:]),
                      *map(word,hx),*map(word,hz)],text=True,encoding="ascii",
                     capture_output=True,check=True,timeout=20,shell=False,cwd=ROOT)
    result=p.stdout.strip()
    require(not p.stderr and result in ("STABILIZER_EQUIVALENT_SUCCESS",
                "NONTRIVIAL_LOGICAL","DETECTED_UNRESOLVED"),"invalid classifier output")
    return result
