# SPDX-License-Identifier: MPL-2.0
"""QADA-406 exact routing and conservative experimental consensus."""
from dataclasses import dataclass
import sys
from .interface import answer, require, loaded_source
from . import joint, spacetime as st, geometry as geo, persistence as ps
from .reference import reduce_vector

LOADED_SHA=loaded_source(__file__,sys._getframe().f_code)
POLICIES=("adaptive_exact","adaptive_consensus")


@dataclass(frozen=True,slots=True)
class Decoder:
    geometry: geo.Decoder
    archive: ps.Archive | None = None

    def __post_init__(self):
        require(type(self.geometry) is geo.Decoder and
                (self.archive is None or type(self.archive) is ps.Archive),
                "admitted geometry and optional archive required")

    def _zero(self,obs,req):
        code=self.geometry.code
        require(not any(x for row in (*obs.noisy,obs.terminal) for x in row),
                "zero shortcut requires all observations zero")
        history=(0,)*len(req.priors)
        correction=(0,)*(2*code.n)
        require(st.reconstruct(code,obs,history)==(0,correction) and
                geo.cost(code,obs,history,self.geometry.geometry.pairs)==(0,correction)
                and joint.satisfied(req,history),"zero history validation")
        return answer(code,"adaptive_exact",obs.terminal,"FOUND",correction),{
            "route":"ZERO_HISTORY","native_calls":0,"history":history}

    def _full(self,obs,req,trace,policy):
        code=self.geometry.code
        temporal,_,pool,_=self.geometry.pool(obs,req,trace)
        base,detail=self.geometry.select(obs,pool,"pool_geometry")
        if policy=="adaptive_exact":
            return answer(code,policy,obs.terminal,base.status,base.correction),{
                "route":"GEOMETRY","native_calls":1,"history":detail["selected_history"]}
        require(self.archive is not None,"consensus requires frozen archive")
        history,_=ps.Decoder(self.geometry,self.archive).select(obs,pool,"guarded_history")
        if base.status!="FOUND":
            status,reason=base.status,"BASE_REFUSAL"
        elif any(r.status!="FOUND" for r in (temporal,history)):
            status,reason="UNRESOLVED","COMPARATOR_REFUSAL"
        else:
            keys={reduce_vector(r.correction,self.geometry.pivots,code.p)
                  for r in (base,temporal,history)}
            status,reason=("FOUND","AGREEMENT") if len(keys)==1 else (
                "UNRESOLVED","COSET_DISAGREEMENT")
        return answer(code,policy,obs.terminal,status,
                      base.correction if status=="FOUND" else None),{
            "route":"CONSENSUS","native_calls":1,"reason":reason,
            "geometry":base.record(),"temporal":temporal.record(),"guarded":history.record(),
            "history":detail["selected_history"] if status=="FOUND" else None}

    def select(self,obs,trace=None,policy="adaptive_exact"):
        """Select using a matched trace, or no trace for the exact zero route."""
        require(policy in POLICIES,"adaptive policy")
        req=st.prepare(self.geometry.code,obs)
        if policy=="adaptive_exact" and not any(x for row in (*obs.noisy,obs.terminal) for x in row):
            return self._zero(obs,req)
        require(type(trace) is dict,"full route requires trace")
        return self._full(obs,req,trace,policy)

    def decode(self,obs,policy="adaptive_exact",backend="native"):
        require(policy in POLICIES and backend in ("native","reference"),"policy/backend")
        req=st.prepare(self.geometry.code,obs)
        if policy=="adaptive_exact" and not any(x for row in (*obs.noisy,obs.terminal) for x in row):
            return self._zero(obs,req)
        trace=joint.native(req) if backend=="native" else joint.reference(req)
        result,detail=self._full(obs,req,trace,policy)
        # Counts describe factor-engine invocations, not subprocess launches
        # when the caller supplied a reference or already matched trace.
        return result,{**detail,"backend":backend}
