# SPDX-License-Identifier: MPL-2.0
"""Immutable history archive and bounded experimental proposal ranking."""
from dataclasses import dataclass
import hashlib
import sys
from .interface import answer, canonical, digits, require, loaded_source
from . import geometry as geo, spacetime as st
from .reference import reduce_vector

LOADED_SHA=loaded_source(__file__,sys._getframe().f_code)
CLASSES=("clean","single","adjacent_pair","nonmatched_pair","pair_readout",
         "separate_rounds","readout_only","pair_extra")
POLICIES=("global_frequency","conditional_history","shuffled_history","guarded_history")
TRAINING_MODELS=("binary-toric22","toric22")
MIN_SUPPORT=3
CAP=6


def feature(obs):
    return (min(2,sum(bool(x) for x in obs.terminal)),
            min(2,sum(bool(x) for x in obs.noisy[0])),
            min(2,sum(a!=b for a,b in zip(obs.noisy[-1],obs.terminal))))


@dataclass(frozen=True,slots=True)
class Record:
    model: str
    code_sha256: str
    sample: int
    p: int
    observation: st.Observation
    label: str

    def __post_init__(self):
        require(type(self.model) is str and self.model in TRAINING_MODELS,"training family")
        require(type(self.code_sha256) is str and len(self.code_sha256)==64
                and all(c in "0123456789abcdef" for c in self.code_sha256),"training code identity")
        require(type(self.sample) is int and 0<=self.sample<48,"training sample")
        require(type(self.p) is int and self.p==(2 if self.model==TRAINING_MODELS[0] else 3),
                "training field")
        require(type(self.observation) is st.Observation and len(self.observation.noisy)==2
                and len(self.observation.terminal)==8,"training observation shape")
        for row in (*self.observation.noisy,self.observation.terminal):
            digits(row,8,self.p)
        require(type(self.label) is str and self.label in CLASSES,"training label")

    def record(self):
        return {"model":self.model,"code_sha256":self.code_sha256,"sample":self.sample,
                "p":self.p,"noisy":self.observation.noisy,"terminal":self.observation.terminal,
                "label":self.label,"feature":feature(self.observation)}


@dataclass(frozen=True,slots=True)
class Archive:
    rows: tuple

    def __post_init__(self):
        require(type(self.rows) is tuple and 1<=len(self.rows)<=96
                and all(type(r) is Record for r in self.rows),"archive capacity")
        keys=tuple((r.model,r.sample) for r in self.rows)
        require(keys==tuple(sorted(set(keys))),"archive duplicate or noncanonical identity")
        for model in TRAINING_MODELS:
            require(len({r.code_sha256 for r in self.rows if r.model==model})<=1,
                    "inconsistent training code")

    def record(self):
        return {"schema":"qada405-history-v1","rows":[r.record() for r in self.rows]}

    @property
    def identity(self):
        return hashlib.sha256(canonical(self.record())).hexdigest()

    @classmethod
    def from_record(cls,record,expected_sha256):
        require(type(record) is dict and set(record)=={"schema","rows"}
                and record["schema"]=="qada405-history-v1"
                and type(record["rows"]) is list and 1<=len(record["rows"])<=96,
                "archive schema")
        rows=[]
        for r in record["rows"]:
            require(type(r) is dict and set(r)=={"model","code_sha256","sample","p",
                    "noisy","terminal","label","feature"},"archive record keys")
            require(type(r["noisy"]) in (list,tuple) and len(r["noisy"])==2 and
                    all(type(x) in (list,tuple) and len(x)==8 for x in r["noisy"]) and
                    type(r["terminal"]) in (list,tuple) and len(r["terminal"])==8,
                    "archive observation shape")
            rows.append(Record(r["model"],r["code_sha256"],r["sample"],r["p"],
                st.Observation(tuple(tuple(x) for x in r["noisy"]),tuple(r["terminal"])),
                r["label"]))
        archive=cls(tuple(rows))
        require(archive.identity==expected_sha256 and
                canonical(archive.record())==canonical(record),"archive replay or seal mismatch")
        return archive

    def counts(self,obs,policy):
        require(policy in POLICIES,"history policy")
        values=[0]*len(CLASSES)
        key=feature(obs)
        for row in self.rows:
            if policy=="global_frequency" or feature(row.observation)==key:
                i=CLASSES.index(row.label)
                if policy=="shuffled_history":
                    i=(i+1)%len(CLASSES)
                values[i]+=1
        return tuple(values)


def penalty(counts,label):
    maximum=max(counts)
    if sum(counts)<MIN_SUPPORT:
        return 0
    count=counts[CLASSES.index(label)] if label in CLASSES else 0
    return CAP*(maximum-count)//maximum


def archetype(code,obs,states,pairs):
    """Infer a fault-class label from a proposed, not planted, history."""
    p,n,m,t=st.admit(code,obs)
    states=digits(states,t*(n+m),p*p)
    require(not any(s>=p for s in states[t*n:]),"spectator state")
    data=tuple((r,i,states[r*n+i]) for r in range(t) for i in range(n)
               if states[r*n+i])
    readout=sum(bool(s) for s in states[t*n:])
    if not data:
        return "clean" if readout==0 else "readout_only" if readout==1 else "other"
    if len(data)==1:
        return "single" if not readout else "other"

    def matched(a,b):
        return a[2]==b[2] and tuple(sorted((a[1],b[1]))) in pairs

    if len(data)==2:
        a,b=data
        if a[0]==b[0] and a[2]==b[2]:
            if matched(a,b):
                return "adjacent_pair" if readout==0 else "pair_readout" if readout==1 else "other"
            if not readout:
                return "nonmatched_pair"
        if a[0]!=b[0] and matched(a,b) and not readout:
            return "separate_rounds"
    if len(data)==3 and not readout:
        for i in range(3):
            a,b=(data[j] for j in range(3) if j!=i)
            if a[0]==b[0]!=data[i][0] and matched(a,b):
                return "pair_extra"
    return "other"


@dataclass(frozen=True,slots=True)
class Decoder:
    geometry: geo.Decoder
    archive: Archive

    def __post_init__(self):
        require(type(self.geometry) is geo.Decoder and type(self.archive) is Archive,
                "admitted geometry decoder and archive")

    def select(self,obs,pool,policy):
        require(policy in POLICIES,"history policy")
        code=self.geometry.code
        base,detail=self.geometry.select(obs,pool,"pool_geometry")
        counts=self.archive.counts(obs,policy)
        support=sum(counts)
        ranked=[]
        for original,correction,states in detail["ranked"]:
            label=archetype(code,obs,states,self.geometry.geometry.pairs)
            extra=penalty(counts,label)
            ranked.append((original+extra,correction,states,original,label,extra))
        ranked=tuple(sorted(ranked))
        best=tuple(r for r in ranked if r[0]==ranked[0][0])
        cosets=tuple(sorted({reduce_vector(r[1],self.geometry.pivots,code.p) for r in best}))
        proposal="UNRESOLVED" if not best else "AMBIGUOUS" if len(cosets)>1 else "FOUND"
        changed=(base.status=="FOUND" and proposal=="FOUND" and
                 reduce_vector(base.correction,self.geometry.pivots,code.p)!=cosets[0])
        if base.status!="FOUND":
            status=base.status
            reason="BASE_REFUSAL"
        elif proposal!="FOUND":
            status=proposal
            reason="PROPOSAL_REFUSAL"
        elif policy=="guarded_history" and changed:
            status="UNRESOLVED"
            reason="COSET_CHANGE_REFUSED"
        else:
            status="FOUND"
            reason="ADMITTED"
        result=answer(code,policy,obs.terminal,status,best[0][1] if status=="FOUND" else None)
        return result,{"archive_sha256":self.archive.identity,"feature":feature(obs),
            "counts":counts,"support":support,"abstained":support<MIN_SUPPORT,
            "ranked":ranked,"proposal_status":proposal,"best_cosets":cosets,
            "changed_coset":changed,"reason":reason,
            "selected_history":best[0][2] if status=="FOUND" else None}
