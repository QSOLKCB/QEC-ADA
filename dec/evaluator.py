# SPDX-License-Identifier: MPL-2.0
"""Evaluator-only truth boundary; never imported by decoder adapters."""
from .interface import digits, validate_result, require
from .reference import basis, span, reduce_vector, reference_syndrome


class Evaluator:
    def __init__(self,code):
        self.code=code
        self.pivots=basis(code)
        self.small_span=(span(code,self.pivots) if
                         code.p**len(self.pivots)<=243 else None)

    def classify(self,residual):
        residual=digits(residual,2*self.code.n,self.code.p)
        if any(reference_syndrome(self.code,residual)):
            return "DETECTED_UNRESOLVED"
        equivalent=(residual in self.small_span if self.small_span is not None
                    else not any(reduce_vector(residual,self.pivots,self.code.p)))
        return "STABILIZER_EQUIVALENT_SUCCESS" if equivalent else "NONTRIVIAL_LOGICAL"

    def evaluate(self,planted,target,result):
        planted=digits(planted,2*self.code.n,self.code.p)
        require(reference_syndrome(self.code,planted)==tuple(target),
                "planted error inconsistent with measured ideal syndrome")
        validate_result(self.code,target,result)
        if result.status!="FOUND":
            return "DETECTED_UNRESOLVED",None
        residual=tuple((a+b)%self.code.p for a,b in zip(planted,result.correction))
        return self.classify(residual),residual
