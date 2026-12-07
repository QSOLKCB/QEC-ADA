# SPDX-License-Identifier: MPL-2.0
"""Evaluator-only truth boundary; never imported by decoder adapters."""
from itertools import product
from .interface import digits, validate_result, require, rank, loaded_source
import sys

LOADED_SHA=loaded_source(__file__,sys._getframe().f_code)


class Evaluator:
    def __init__(self,code):
        self.code=code
        self.rank=rank(code.rows,2*code.n,code.p)
        # Small spans directly enumerate original generators, independently
        # of the candidate oracle's incremental pivot map.
        self.small_span=None
        if code.p**len(code.rows)<=243:
            self.small_span=frozenset(
                tuple(sum(c*r[i] for c,r in zip(coefficients,code.rows))%code.p
                      for i in range(2*code.n))
                for coefficients in product(range(code.p),repeat=len(code.rows)))

    def measured(self,error):
        error=digits(error,2*self.code.n,self.code.p)
        n,p=self.code.n,self.code.p
        # Explicit symplectic form, no call to decoder syndrome helper.
        return tuple(sum(row[i]*error[n+i]-row[n+i]*error[i]
                         for i in range(n))%p for row in self.code.rows)

    def classify(self,residual):
        residual=digits(residual,2*self.code.n,self.code.p)
        if any(self.measured(residual)):
            return "DETECTED_UNRESOLVED"
        equivalent=(residual in self.small_span if self.small_span is not None
                    else rank((*self.code.rows,residual),2*self.code.n,self.code.p)==self.rank)
        return "STABILIZER_EQUIVALENT_SUCCESS" if equivalent else "NONTRIVIAL_LOGICAL"

    def evaluate(self,planted,target,result):
        planted=digits(planted,2*self.code.n,self.code.p)
        require(self.measured(planted)==tuple(target),
                "planted error inconsistent with measured ideal syndrome")
        validate_result(self.code,target,result)
        if result.status!="FOUND":
            return "DETECTED_UNRESOLVED",None
        residual=tuple((a+b)%self.code.p for a,b in zip(planted,result.correction))
        return self.classify(residual),residual
