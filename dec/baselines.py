# SPDX-License-Identifier: MPL-2.0
"""Syndrome-only adapters to frozen binary research comparators."""
from pathlib import Path
import sys
from .interface import answer, digits, require, loaded_source

LOADED_SHA=loaded_source(__file__,sys._getframe().f_code)

# Frozen research modules use script-local absolute imports.
SCRIPTS=Path(__file__).resolve().parents[1]/"scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0,str(SCRIPTS))
import phase1i_css_pauli as css
import qada104_decoder as joint


class BinaryBaseline:
    def __init__(self,code,policy):
        require(code.p==2 and policy in ("phase1i","qada104"),"invalid binary baseline")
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
        def edges(rows):
            return [(i+1,j+1) for i,row in enumerate(rows) for j,v in enumerate(row) if v]
        self.code,self.policy=code,policy
        self.model=css.prepare(code.n,len(hx),edges(hx),len(hz),edges(hz))
        self.mx=len(hx)

    def decode(self,target):
        target=digits(target,len(self.code.rows),2)
        sx,sz=target[:self.mx],target[self.mx:]
        m=self.model
        if self.policy=="phase1i":
            x=css.decode_syndrome(m.n,m.zrows,m.hz,sz,14)
            z=css.decode_syndrome(m.n,m.xrows,m.hx,sx,14)
            if not (x["solved"] and z["solved"]):
                return answer(self.code,self.policy,target,"UNRESOLVED")
            xx=sum(1<<(v-1) for v in x["correction_sites"])
            zz=sum(1<<(v-1) for v in z["correction_sites"])
        else:
            result=joint.decode(m,sz,sx)
            if not result["solved"]:
                return answer(self.code,self.policy,target,"UNRESOLVED")
            xx,zz=result["x"],result["z"]
        correction=tuple((value>>i)&1 for value in (xx,zz) for i in range(m.n))
        return answer(self.code,self.policy,target,"FOUND",correction)
