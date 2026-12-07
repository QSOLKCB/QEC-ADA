#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""QADA-305: bounded continuous refinement; never finite-field repair."""
from __future__ import annotations

import argparse
from collections import Counter
from decimal import Decimal as D, Context, ROUND_HALF_EVEN, localcontext
from functools import lru_cache, wraps
import json
import os
import stat
from pathlib import Path
import sys
import time

import qada303_archive as archive

ROOT = Path(__file__).resolve().parents[1]
BASELINE = "08a0599f9ba9b9306a93eb32fe935617e892b096"
SOURCES = ("scripts/qada305_newton.py", "tests/test_qada305.py",
           "research/QADA305_PROTOCOL.md") + archive.SOURCES
canonical, sha = archive.canonical, archive.sha
git, git_id = archive.git, archive.git_id
execution_provenance = archive.diagnostic.execution_provenance
validate_provenance = archive.diagnostic.validate_provenance
open_temp = archive.publication.open_temp
CONTEXT = Context(prec=40, rounding=ROUND_HALF_EVEN)
PI = D("3.141592653589793238462643383279502884197169399375105820974944592307816406286")
N = 16
FMIN, FMAX = D("0.4"), D("2.4")
DMIN, DMAX = D("0"), D("0.32")
COARSE_F, COARSE_D = D("0.4"), D("0.08")
FINE_F, FINE_D = D("0.05"), D("0.02")
GRAD_TOL = D("1e-8")
STEP_TOL = D("1e-12")
DET_TOL = D("1e-18")
OBJECTIVE_TOL = D("1e-28")
# Analytic evaluation bounds, not a parameter-estimation or convergence proof.
# See the separate truncation/rounding derivation in QADA305_PROTOCOL.md.
PRODUCTION_ERROR_BOUND = D("1e-24")
REFERENCE_ERROR_BOUND = D("1e-49")
HYPOTHESIS_STATUS = "EXPERIMENTAL"
MAX_ITER = 24
MAX_BACKTRACK = 12
MAX_RECEIPT = 2_000_000
QUANT = D("1e-12")
METHODS = ("grid", "gauss_newton")
LANES = ("clean", "noisy", "strong_noise", "boundary", "zero_amplitude", "off_model")

_loaded_bytes = Path(__file__).read_bytes()
_loaded_code = sys._getframe().f_code
if compile(_loaded_bytes, _loaded_code.co_filename, "exec",
           dont_inherit=True, optimize=sys.flags.optimize) != _loaded_code:
    raise RuntimeError("QADA-305 executing code differs from source snapshot")
LOADED_SHA = sha(_loaded_bytes)
del _loaded_bytes, _loaded_code


def demand(ok, message):
    if not ok:
        raise ValueError(message)


def number(x):
    demand(type(x) is D and x.is_finite(), "expected finite Decimal")
    return x


def validate(samples, amplitude):
    demand(type(samples) in (tuple,list) and len(samples)==N, "invalid sample count")
    demand(all(number(x).copy_abs()<=D(4) for x in samples), "sample exceeds bound")
    demand(number(amplitude) in (D(0),D(1)), "unsupported declared amplitude")


def validate_parameters(f, d):
    demand(FMIN<=number(f)<=FMAX and DMIN<=number(d)<=DMAX,
           "parameters outside search domain")


def validate_band(band):
    demand(type(band) in (tuple,list) and len(band)==2, "invalid frequency band")
    lo,hi = band
    demand(FMIN<=number(lo)<=number(hi)<=FMAX, "invalid frequency band")
    return lo,hi


def fixed_context(operation):
    @wraps(operation)
    def bounded(*args,**kwargs):
        with localcontext(CONTEXT):
            return operation(*args,**kwargs)
    return bounded


def encode(value):
    # Fixed decimal strings, not binary floating-point JSON.
    if isinstance(value,D):
        return format(value.quantize(QUANT),"f")
    if isinstance(value,dict):
        return {k:encode(v) for k,v in value.items()}
    if isinstance(value,(tuple,list)):
        return [encode(v) for v in value]
    return value


@lru_cache(maxsize=2048)
def factors(f,d):
    # Fixed series on the declared bounded domain; no platform libm.
    with localcontext(CONTEXT):
        cosine, sine, decay = D(1), f, D(1)
        ct, st, et = D(1), f, D(1)
        for k in range(1,36):
            ct *= -f*f / ((2*k-1)*(2*k))
            st *= -f*f / ((2*k)*(2*k+1))
            et *= -d / k
            cosine += ct
            sine += st
            decay += et
        return cosine,sine,decay


@fixed_context
def waveform(f,d,amplitude):
    validate_parameters(f,d)
    demand(number(amplitude) in (D(0),D(1)), "unsupported declared amplitude")
    # Repeated complex rotation and decay. Derivatives are analytic.
    cosine,sine,decay = factors(f,d)
    c,s = D(1),D(0)
    values = []
    for t in range(N):
        value = amplitude*c
        values.append((value,-t*amplitude*s,-t*value))
        c,s = decay*(c*cosine-s*sine),decay*(s*cosine+c*sine)
    return values


@fixed_context
def objective(samples, amplitude, f, d):
    validate(samples,amplitude)
    return sum((v-y)**2 for y,(v,_,_) in zip(samples,waveform(f,d,amplitude)))/N


def reference_objective(samples, amplitude, f, d):
    validate(samples,amplitude)
    validate_parameters(f,d)
    # Independent direct per-time evaluation: reduced-angle cosine series
    # and Decimal.exp, rather than the production rotation recurrence.
    with localcontext(Context(prec=60,rounding=ROUND_HALF_EVEN)):
        residuals = []
        for t,y in enumerate(samples):
            angle = (t*f) % (2*PI)
            if angle>PI:
                angle -= 2*PI
            term = cosine = D(1)
            for k in range(1,45):
                term = -term*angle*angle/((2*k-1)*(2*k))
                cosine += term
            predicted = amplitude*(-t*d).exp()*cosine
            residuals.append((predicted-y)**2)
        return sum(residuals)/N


@fixed_context
def normal_equations(samples,amplitude,f,d):
    validate(samples,amplitude)
    a=b=c=g=h=loss=D(0)
    for y,(v,jf,jd) in zip(samples,waveform(f,d,amplitude)):
        r=v-y
        a+=jf*jf
        b+=jf*jd
        c+=jd*jd
        g+=jf*r
        h+=jd*r
        loss+=r*r
    return a,b,c,g,h,loss/N


def axis(low,high,step):
    count=int((high-low)/step)
    points=[low+i*step for i in range(count+1)]
    if points[-1]!=high:
        points.append(high)
    return points


def choose_grid(samples,amplitude,lo,hi,fs,ds):
    best=None
    evaluations=0
    for f in axis(lo,hi,fs):
        for d in axis(DMIN,DMAX,ds):
            candidate=(objective(samples,amplitude,f,d),f,d)
            evaluations+=1
            if best is None or candidate<best:
                best=candidate
    return best,evaluations


@fixed_context
def select(samples,amplitude):
    validate(samples,amplitude)
    # Discrete selection uses observations only; evaluator truth is absent.
    (loss,f,d),count=choose_grid(samples,amplitude,FMIN,FMAX,COARSE_F,COARSE_D)
    lo=max(FMIN,f-COARSE_F/2)
    hi=min(FMAX,f+COARSE_F/2)
    return (lo,hi),(f,d),loss,count


def finish(samples,amplitude,params,status,iterations,evaluations,trace):
    f,d=params
    production=objective(samples,amplitude,f,d)
    reference=reference_objective(samples,amplitude,f,d)
    demand(abs(production-reference)<=OBJECTIVE_TOL,"independent objective mismatch")
    return {"status":status,"estimate":[f,d],"objective":production,
            "independent_objective":reference,"iterations":iterations,
            "objective_evaluations":evaluations+2,
            "production_objective_evaluations":evaluations+1,
            "reference_objective_evaluations":1,"trace":trace,
            "authority":"NONE"}


@fixed_context
def grid(samples,amplitude,band):
    validate(samples,amplitude)
    band=validate_band(band)
    if amplitude==0:
        return finish(samples,amplitude,(band[0],DMIN),"SINGULAR",0,0,[])
    (loss,f,d),count=choose_grid(samples,amplitude,*band,FINE_F,FINE_D)
    return finish(samples,amplitude,(f,d),"GRID_MINIMUM",0,count,[])


def clamp(value,low,high):
    return max(low,min(high,value))


@fixed_context
def gauss_newton(samples,amplitude,band,initial):
    validate(samples,amplitude)
    lo,hi=validate_band(band)
    demand(type(initial) in (tuple,list) and len(initial)==2, "invalid initial estimate")
    f,d=initial
    validate_parameters(f,d)
    demand(lo<=f<=hi, "initial frequency outside selected band")
    trace=[]
    evaluations=0
    for iteration in range(MAX_ITER+1):
        a,b,c,g,h,loss=normal_equations(samples,amplitude,f,d)
        evaluations+=1
        determinant=a*c-b*b
        if a<=0 or c<=0 or determinant<=DET_TOL*a*c:
            return finish(samples,amplitude,(f,d),"SINGULAR",iteration,evaluations,trace)
        # Projected gradient test handles stationary constrained boundaries.
        pgf=f-clamp(f-g/N,lo,hi)
        pgd=d-clamp(d-h/N,DMIN,DMAX)
        if max(abs(pgf),abs(pgd))<=GRAD_TOL:
            return finish(samples,amplitude,(f,d),"CONVERGED",iteration,evaluations,trace)
        if iteration==MAX_ITER:
            return finish(samples,amplitude,(f,d),"ITERATION_LIMIT",iteration,evaluations,trace)
        sf=(b*h-c*g)/determinant
        sd=(b*g-a*h)/determinant
        accepted=False
        for backtrack in range(MAX_BACKTRACK):
            scale=D(1)/(2**backtrack)
            nf=clamp(f+scale*sf,lo,hi)
            nd=clamp(d+scale*sd,DMIN,DMAX)
            if max(abs(nf-f),abs(nd-d))<=STEP_TOL:
                continue
            trial=objective(samples,amplitude,nf,nd)
            evaluations+=1
            if trial<loss:
                trace.append({"from":[f,d],"to":[nf,nd],"before":loss,
                              "after":trial,"backtracks":backtrack})
                f,d=nf,nd
                accepted=True
                break
        if not accepted:
            # No accepted uphill step; retain the last finite estimate.
            return finish(samples,amplitude,(f,d),"STALLED",iteration,evaluations,trace)
    raise AssertionError("iteration bound")


def solve(samples,amplitude):
    validate(samples,amplitude)
    with localcontext(CONTEXT):
        band,initial,loss,count=select(samples,amplitude)
        results={"grid":grid(samples,amplitude,band),
                 "gauss_newton":gauss_newton(samples,amplitude,band,initial)}
        return {"band":band,"initial":initial,"selection_loss":loss,
                "selection_evaluations":count,"methods":results}


def case_for(lane,index):
    demand(lane in LANES and type(index) is int and 0<=index<6,"invalid case identity")
    with localcontext(CONTEXT):
        raw=bytes.fromhex(sha(f"qada305-v1:{lane}:{index}".encode("ascii")))
        f=D("0.47")+D(raw[0]%180)/100
        d=D("0.03")+D(raw[1]%25)/100
        amplitude=D(0) if lane=="zero_amplitude" else D(1)
        if lane=="boundary":
            f=(FMIN,FMAX)[index%2]
            d=(DMIN,DMAX)[(index//2)%2]
        noise={"clean":D(0),"noisy":D("0.04"),"strong_noise":D("0.25"),
               "boundary":D("0.01"),"zero_amplitude":D("0.02"),"off_model":D("0.04")}[lane]
        # Generator uses the independent direct expression for observations.
        # Off-model lane deliberately adds a second undamped oscillation.
        samples=[]
        with localcontext(Context(prec=60,rounding=ROUND_HALF_EVEN)):
            for t in range(N):
                def direct(freq, damping):
                    angle=(t*freq)%(2*PI)
                    if angle>PI:
                        angle-=2*PI
                    term=cosine=D(1)
                    for k in range(1,45):
                        term=-term*angle*angle/((2*k-1)*(2*k))
                        cosine+=term
                    return (-t*damping).exp()*cosine
                value=amplitude*direct(f,d)
                if lane=="off_model":
                    value+=D("0.65")*direct(D("2.1"),D(0))
                value+=noise*(D(raw[t+2])-D("127.5"))/D("127.5")
                samples.append(value.quantize(QUANT))
        truth=None if lane in ("zero_amplitude","off_model") else [f,d]
        return {"id":f"{lane}:{index}","lane":lane,"samples":samples,
                "amplitude":amplitude,"truth":truth}


def assess(case,solution):
    # Evaluator truth is used only after both policies have returned.
    truth=case["truth"]
    for result in solution["methods"].values():
        f,d=result["estimate"]
        status=result["status"]
        result["abstained"]=status not in ("GRID_MINIMUM","CONVERGED")
        result["frequency_error"]=None if truth is None else abs(f-truth[0])
        result["damping_error"]=None if truth is None else abs(d-truth[1])
        result["wrong_basin"]=None if truth is None else abs(f-truth[0])>D("0.2")
        result["truth_outside_band"]=None if truth is None else not (
            solution["band"][0]<=truth[0]<=solution["band"][1])
    return solution


def analyze():
    rows=[]
    timings={method:0 for method in ("selection",)+METHODS}
    with localcontext(CONTEXT):
        for lane in LANES:
            for index in range(6):
                case=case_for(lane,index)
                samples,amp=case["samples"],case["amplitude"]
                validate(samples,amp)
                start=time.perf_counter_ns()
                band,initial,loss,count=select(samples,amp)
                timings["selection"]+=time.perf_counter_ns()-start
                results={}
                for method in METHODS:
                    start=time.perf_counter_ns()
                    results[method]=(grid(samples,amp,band) if method=="grid"
                                     else gauss_newton(samples,amp,band,initial))
                    timings[method]+=time.perf_counter_ns()-start
                solution=assess(case,{"band":band,"initial":initial,"selection_loss":loss,
                                      "selection_evaluations":count,"methods":results})
                rows.append({"case":case,"solution":solution})
        summaries={}
        for method in METHODS:
            summaries[method]={}
            for lane in ("all",)+LANES:
                selected=[row["solution"]["methods"][method] for row in rows
                          if lane=="all" or row["case"]["lane"]==lane]
                identifiable=[r for r in selected if r["frequency_error"] is not None]
                summaries[method][lane]={"cases":len(selected),
                    "statuses":dict(sorted(Counter(r["status"] for r in selected).items())),
                    "abstained":sum(r["abstained"] for r in selected),
                    "wrong_basin":sum(r["wrong_basin"] for r in identifiable),
                    "truth_outside_band":sum(r["truth_outside_band"] for r in identifiable),
                    "identifiable_cases":len(identifiable),
                    "frequency_error_sum":(sum((r["frequency_error"] for r in identifiable),D(0))
                                           if identifiable else None),
                    "damping_error_sum":(sum((r["damping_error"] for r in identifiable),D(0))
                                         if identifiable else None),
                    "objective_evaluations":sum(r["objective_evaluations"] for r in selected),
                    "production_objective_evaluations":sum(r["production_objective_evaluations"] for r in selected),
                    "reference_objective_evaluations":sum(r["reference_objective_evaluations"] for r in selected)}
        result=encode({"rows":rows,"summary":summaries,
                       "cohort_sha256":sha(canonical(encode([r["case"] for r in rows]))),
                       "hypothesis_status":HYPOTHESIS_STATUS,
                       "evaluation_error_bounds":{
                           "production_waveform_jacobian_objective":"1e-24",
                           "reference_objective":"1e-49",
                           "serialized_objective":"5.001e-13"},
                       "authority":"NONE"})
    return result,timings


def source_snapshot():
    commit=git_id("HEAD")
    tree=git_id(commit+"^{tree}")
    hashes={}
    for path in SOURCES:
        raw=(ROOT/path).read_bytes()
        demand(raw==git("cat-file","blob",commit+":"+path),"source differs: "+path)
        hashes[path]=sha(raw)
    demand(hashes[SOURCES[0]]==LOADED_SHA,"loaded source mismatch")
    archived=archive.source_snapshot()
    demand(archived["commit"]==commit and archived["tree"]==tree
           and all(hashes[p]==h for p,h in archived["source_sha256"].items()),
           "archive dependency snapshot mismatch")
    demand(git_id("HEAD")==commit,"Git HEAD changed")
    return {"commit":commit,"tree":tree,"source_sha256":hashes}


def require_snapshot(snapshot):
    demand(source_snapshot()==snapshot,"source snapshot changed")


def experiment(snapshot=None):
    if snapshot is None:
        snapshot=source_snapshot()
    require_snapshot(snapshot)
    result,timing=analyze()
    require_snapshot(snapshot)
    return {"schema":"qada305-v2","algorithm":"bounded-decimal-gauss-newton-v1",
            "baseline":BASELINE,"source_sha256":snapshot["source_sha256"],
            "result":result,"result_sha256":sha(canonical(result)),
            "observations_ns":timing}


def receipt(snapshot=None):
    if snapshot is None:
        snapshot=source_snapshot()
    result=experiment(snapshot)
    result["provenance"]=execution_provenance(snapshot)
    require_snapshot(snapshot)
    return canonical(result)


def create(path):
    snapshot = source_snapshot()
    data = receipt(snapshot)
    if len(data) > MAX_RECEIPT:
        raise ValueError("receipt exceeds bound")
    if path.name in ("", ".", ".."):
        raise ValueError("expected a receipt filename")
    # All operations refer to the originally opened directory inode, even
    # if its pathname is subsequently renamed or replaced.
    with archive.source_write_lock():
        require_snapshot(snapshot)
        return publish(path, data, snapshot)


def identity(info):
    return info.st_dev,info.st_ino


def require_destination(path,directory,fd=None):
    try:
        parent_ok=identity(path.parent.stat())==identity(os.fstat(directory))
        file_ok=(fd is None or identity(path.lstat())==identity(os.fstat(fd)))
    except OSError:
        parent_ok=file_ok=False
    demand(parent_ok and file_ok,
           "requested receipt path no longer identifies publication directory/inode")


def publish(path, data, snapshot):
    # Linux procfs linkat follows the *open file*, not the temporary name.
    # Owner-controlled output directory excludes other unprivileged principals.
    directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        info=os.fstat(directory)
        demand(info.st_uid==os.geteuid() and not info.st_mode & (stat.S_IWGRP|stat.S_IWOTH),
               "receipt output directory must be owner-controlled and not group/world writable")
        require_destination(path,directory)
        fd,name=open_temp(directory)
        linked=False
        try:
            with os.fdopen(fd,"wb",closefd=False) as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            require_snapshot(snapshot)
            require_destination(path,directory)
            # src_dir_fd forces linkat, whose AT_SYMLINK_FOLLOW resolves the
            # procfs descriptor symlink; keep fd open until all checks finish.
            os.link(f"/proc/self/fd/{fd}",path.name,src_dir_fd=directory,
                    dst_dir_fd=directory,follow_symlinks=True)
            linked=True
            try:
                os.fsync(directory)
            except OSError as exc:
                raise OSError("receipt published in opened directory; "
                              "directory durability unconfirmed: "+path.name) from exc
            try:
                require_snapshot(snapshot)
                require_destination(path,directory,fd)
            except (ValueError,OSError) as exc:
                raise ValueError("receipt published under recorded source in opened "
                                 "directory; requested path or source changed; "
                                 f"preserve inode {identity(os.fstat(fd))}") from exc
        finally:
            try:
                # Do not unlink a replacement entry that is not our own inode.
                if identity(os.stat(name,dir_fd=directory,follow_symlinks=False))==identity(os.fstat(fd)):
                    os.unlink(name,dir_fd=directory)
            except FileNotFoundError:
                pass
            except OSError as exc:
                print(f"QADA-305: warning: temporary cleanup failed: {name}: {exc}",
                      file=sys.stderr)
            finally:
                os.close(fd)
        # The cleanup itself must not turn a renamed directory into success.
        if linked:
            try:
                require_destination(path,directory)
            except ValueError as exc:
                raise ValueError("receipt published in opened directory; requested path changed") from exc
    finally:
        os.close(directory)
    return sha(data)


def verify(path):
    with path.open("rb") as stream:
        data = stream.read(MAX_RECEIPT+1)
    if len(data) > MAX_RECEIPT:
        raise ValueError("receipt exceeds bound")
    try:
        recorded = json.loads(data)
    except (ValueError, RecursionError) as exc:
        raise ValueError("invalid receipt JSON") from exc
    if type(recorded) is not dict:
        raise ValueError("invalid receipt object")
    snapshot = source_snapshot()
    provenance = recorded.get("provenance")
    validate_provenance(provenance, snapshot)
    expected = experiment(snapshot)
    # Historical environment is descriptive metadata, not replay-authenticated.
    # The exact checked-out commit/tree and source bytes are still mandatory.
    expected["provenance"] = provenance
    timings = recorded.get("observations_ns")
    demand(type(timings) is dict and set(timings)==set(expected["observations_ns"])
           and all(type(v) is int and 0<=v<2**63 for v in timings.values()),
           "invalid historical timing observations")
    expected["observations_ns"] = timings
    require_snapshot(snapshot)
    if canonical(expected) != data:
        raise ValueError("receipt differs from complete semantic replay")
    return sha(data)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="command",required=True)
    for command in ("create","verify"):
        sub.add_parser(command).add_argument("path",type=Path)
    sub.add_parser("summary")
    args=parser.parse_args()
    try:
        if args.command=="summary":
            report=experiment()
            print(canonical({"summary":report["result"]["summary"],
                             "observations_ns":report["observations_ns"]}).decode("ascii"),end="")
        elif args.command=="create":
            print(create(args.path))
        else:
            print(verify(args.path))
    except (ValueError,OSError) as exc:
        parser.exit(1,f"QADA-305: {exc}\n")


if __name__=="__main__":
    main()
