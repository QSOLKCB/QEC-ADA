"""Exact small-code joint likelihood, bounded BP/OSD, and held-out temporal evaluation."""
import argparse
from collections import Counter, defaultdict
from functools import lru_cache
import hashlib
import itertools
import json
from pathlib import Path
import random
import subprocess
import time
import tracemalloc
import qada502_verify as qec
import qada503_verify as geo
import qada506_verify as info
import qada504_verify as seal

POLICIES=("scalar","joint_map","bp_osd","pool_mass","geometry","scrambled","history","guarded")
def require(ok,msg):
    if not ok: raise ValueError(msg)

def local(site,label):
    x,z=label%4,label//4
    return ((x>>1)<<site)|((z>>1)<<(site+5))|((x&1)<<(site+10))|((z&1)<<(site+15))

@lru_cache(maxsize=1)
def model():
    words,synd,span,_,baseline=qec.model()
    # Actual stabilizer translates independently derive quotient, as in QADA-506.
    coset=[min(e^g for g in span) for e in range(1024)]
    coord={}
    for e,w in enumerate(words):
        sig=(synd[e],sum(c in "XY" for c in w)%2,sum(c in "ZY" for c in w)%2)
        old=coord.setdefault(coset[e],sig)
        require(old==sig,"inconsistent quotient")
    require(len(set(coord.values()))==64,"nonbijective quotient")
    lane=[coord[c] for c in coset]
    def cls(e):
        a,b=lane[e&1023],lane[e>>10]
        return 16*(a[0]+16*b[0])+a[1]+2*a[2]+4*b[1]+8*b[2]
    reps=[None]*4096
    for a,b in itertools.product(range(1024),repeat=2):
        e=a+1024*b
        c=cls(e)
        if reps[c] is None or e<reps[c]: reps[c]=e
    require(all(x is not None for x in reps),"class inventory")
    keys=tuple(tuple(cls(local(s,l)) for l in range(16)) for s in range(5))
    return cls,tuple(reps),keys,baseline,span

def prior(profile,l):
    return 30 if l==0 else 6 if profile==1 and l%4==0 else 1

@lru_cache(maxsize=2)
def static(profile):
    # Exhaustive pattern enumeration, independent of native class DP.
    cls,_,keys,_,_=model()
    masses=[0]*4096
    w=tuple(prior(profile,l) for l in range(16))
    for labels in itertools.product(range(16),repeat=5):
        a,b,c,d,e=labels
        k=keys[0][a]^keys[1][b]^keys[2][c]^keys[3][d]^keys[4][e]
        masses[k]+=w[a]*w[b]*w[c]*w[d]*w[e]
    require(sum(masses)==sum(w)**5,"mass conservation")
    return tuple(masses)

@lru_cache(maxsize=4)
def transition(profile):
    cls,_,_,_,_=model()
    # Build physical increment list before quotienting.
    events=[(0,90)]
    for s,l in itertools.product(range(5),range(1,16)):
        events.append((local(s,l),4 if profile==1 and l%4==0 else 1))
        if profile>=2:
            events.append((local(s,l)^local((s+(1 if profile==2 else 2))%5,l),2))
    return tuple(events)

@lru_cache(maxsize=4)
def kernel(profile):
    cls,*_=model()
    out=Counter()
    for e,w in transition(profile): out[cls(e)]+=w
    return tuple(sorted(out.items()))

@lru_cache(maxsize=128)
def temporal(profile,o1,o2,condition):
    # Sparse dictionary independent of native dense arrays.
    a={0:1}
    for r in range(3):
        b=defaultdict(int)
        for c,w in a.items():
            for k,v in kernel(profile): b[c^k]+=w*v
        if condition and r<2:
            obs=(o1,o2)[r]
            for c in b: b[c]*=2**(8-((c//16)^obs).bit_count())
        a=b
    return tuple(a.get(c,0) for c in range(4096))

def choose(masses,s,pool=None):
    classes=list(range(s*16,s*16+16)) if pool is None else sorted(set(pool))
    require(all(c//16==s for c in classes),"foreign candidate")
    if not classes: return None
    best=max(masses[c] for c in classes)
    winners=[c for c in classes if masses[c]==best]
    return winners[0] if best>0 and len(winners)==1 else None

def bp_osd(s,profile):
    # Joint 16-symbol min-sum, three fixed flooding iterations.
    cls,reps,keys,base,_=model()
    costs=[[0 if l==0 else 2 if profile==1 and l%4==0 else 4 for l in range(16)] for _ in range(5)]
    contrib=[[[((keys[v][l]//16)>>c)&1 for l in range(16)] for v in range(5)] for c in range(8)]
    edges=[(c,v) for c in range(8) for v in range(5) if any(contrib[c][v])]
    incoming={(c,v):costs[v][:] for c,v in edges}
    out={}
    for _ in range(3):
        for c,v in edges:
            dp=[0,1000000]
            for cc,u in edges:
                if cc!=c or u==v: continue
                dp=[min(dp[r^contrib[c][u][l]]+incoming[c,u][l] for l in range(16)) for r in range(2)]
            raw=[dp[((s>>c)&1)^contrib[c][v][l]] for l in range(16)]
            low=min(raw);out[c,v]=[min(63,x-low) for x in raw]
        incoming={}
        for c,v in edges:
            raw=[costs[v][l]+sum(out[cc,v][l] for cc,u in edges if u==v and cc!=c) for l in range(16)]
            low=min(raw);incoming[c,v]=[min(63,x-low) for x in raw]
    beliefs=[[costs[v][l]+sum(out[c,v][l] for c,u in edges if u==v) for l in range(16)] for v in range(5)]
    hard=0; gaps={}
    for v in range(5):
        best=min(range(16),key=lambda l:(beliefs[v][l],l))
        hard^=local(v,best)
        for j in range(20):
            if not any(local(v,l)>>j&1 for l in range(16)): continue
            z=min(beliefs[v][l] for l in range(16) if not(local(v,l)>>j&1))
            o=min(beliefs[v][l] for l in range(16) if local(v,l)>>j&1)
            gaps[j]=abs(z-o)
    # Reliability-ordered elimination on the eight binary constraints.
    rows=[sum((((cls(1<<j)//16)>>c)&1)<<j for j in range(20)) | (((s>>c)&1)<<20) for c in range(8)]
    order=sorted(range(20),key=lambda j:(gaps[j],j)); piv=[]
    for j in order:
        k=next((k for k in range(len(piv),8) if rows[k]>>j&1),None)
        if k is None: continue
        i=len(piv);rows[i],rows[k]=rows[k],rows[i]
        for k in range(8):
            if k!=i and rows[k]>>j&1: rows[k]^=rows[i]
        piv.append(j)
    require(len(piv)==8,"rank")
    free=[j for j in order if j not in piv]
    candidates=set()
    for w in range(3):
        for flips in itertools.combinations(free[:4],w):
            x=hard & sum(1<<j for j in free)
            for j in flips:x^=1<<j
            for row,j in zip(rows,piv):
                if ((row&x).bit_count()&1)!=(row>>20):x|=1<<j
            require(cls(x)//16==s,"OSD syndrome")
            candidates.add(x)
    if s in base:candidates.add(base[s])
    require(len(candidates)<=12,"pool bound")
    def cost(e):
        total=0
        for v in range(5):
            x=2*((e>>v)&1)+((e>>(v+10))&1)
            z=2*((e>>(v+5))&1)+((e>>(v+15))&1)
            total+=costs[v][x+4*z]
        return total
    low=min(map(cost,candidates)); winners={cls(e) for e in candidates if cost(e)==low}
    return {"pool":sorted({cls(e) for e in candidates}),"patterns":sorted(candidates),
            "selected":next(iter(winners)) if len(winners)==1 else None,"rounds":3}

def run(native,*args,check=True):
    return subprocess.run([str(Path(native).resolve()),*map(str,args)],capture_output=True,text=True,check=check,timeout=30)

def native_mass(native,command,*args):
    p=run(native,command,*args)
    rows=[tuple(map(int,r.split())) for r in p.stdout.splitlines()]
    require(all(len(r)==3 for r in rows),"native row")
    return rows

def native_policy(native,profile):
    rows=native_mass(native,"policy",profile)
    require([x[0] for x in rows]==list(range(256)),"policy coverage")
    return {s:(c,e) for s,c,e in rows}

def classify(error,c):
    cls,reps,_,_,span=model()
    if c is None:return "refused"
    residual=error^reps[c]
    # Never evaluate by syndrome cancellation alone.
    return "corrected" if (residual&1023) in span and (residual>>10) in span else "logical_failure"

def counts(rows):
    out={}
    for name in rows[0]["decisions"]:
        c=Counter(classify(r["error"],r["decisions"][name]) for r in rows)
        out[name]={k:c[k] for k in ("corrected","refused","logical_failure")}
    return out

def nexus_rows():
    # QADA-503 frozen seed split. Whole trajectories, never individual frames,
    # are separated. Fit counts on 0..63; evaluate 64..127 only.
    cls,*_=model()
    train=Counter(); held=[]
    for seed in range(128):
        a=geo.trace(2,16,seed,0,0)
        b=geo.trace(2,16,seed,seed%24,1+seed%3)
        for r in range(1,17):
            e=geo.pattern(geo.projected(a[r],b[r]))
            if seed<64: train[cls(e)]+=1
            else: held.append((seed,r,e))
    return train,held

def report(native=None,decoder=None):
    cls,reps,keys,base,span=model()
    if decoder:require(qec.native_table(decoder)==base,"baseline drift")
    tables=[static(p) for p in range(2)]
    native_rows=0
    for p,m in enumerate(tables):
        if native:
            require(native_mass(native,"static",p)==[(i,reps[i],v) for i,v in enumerate(m)],"native static mass")
            native_rows+=4096
    policy_rows=0
    admission_checks=0
    if native:
        for p,m in enumerate(tables):
            policy=native_policy(native,p)
            for s in range(256):
                c=choose(m,s)
                require(policy[s]==((-1,-1) if c is None else (c,reps[c])),"native MAP selection")
            policy_rows+=256
            for admission in range(4):
                for s in (0,17,255):
                    c=choose(m,s) if admission==0 else None
                    require(run(native,"query",p,s,admission).stdout==str(-1 if c is None else c)+"\n","native admission control")
                    admission_checks+=1
    # Fixed BP/OSD pool and full joint MAP under exactly the same priors/observations.
    pools={(p,s):bp_osd(s,p) for p in range(2) for s in range(256)}
    exact=[]
    for p,m in enumerate(tables):
        n=sum(m)
        policies={"scalar":[cls(base[s]) if s in base else None for s in range(256)],
                  "joint_map":[choose(m,s) for s in range(256)],
                  "bp_osd":[pools[p,s]["selected"] for s in range(256)],
                  "pool_mass":[choose(m,s,pools[p,s]["pool"]) for s in range(256)]}
        for name,decisions in policies.items():
            corrected=sum(m[c] for c in decisions if c is not None)
            refused=sum(sum(m[s*16:s*16+16]) for s,c in enumerate(decisions) if c is None)
            exact.append({"profile":p,"policy":name,"mass_total":n,"corrected_mass":corrected,
                          "refused_mass":refused,"logical_failure_mass":n-corrected-refused})
    train,held=nexus_rows()
    # Geometry/learned weights are advisory and explicitly same-pool.
    def shifted(m,step):
        offsets=[keys[s][l]^keys[(s+step)%5][l] for s in range(5) for l in range(1,16)]
        return [75*m[c]+sum(m[c^k] for k in offsets) for c in range(4096)]
    m=tables[0]; geometry=shifted(m,1); scrambled=shifted(m,2)
    historical=[m[c]*(1+train[c]) for c in range(4096)]
    rows=[]
    for seed,r,e in held:
        s=cls(e)//16
        pool=pools[0,s]["pool"]
        base_c=cls(base[s]) if s in base else None
        joint=choose(m,s); bounded=choose(m,s,pool)
        g=choose(geometry,s,pool); h=choose(historical,s,pool)
        guard=base_c if base_c is not None and all(x==base_c for x in (bounded,g,h)) else None
        decisions={"scalar":base_c,"joint_map":joint,"bp_osd":pools[0,s]["selected"],
                   "pool_mass":bounded,"geometry":g,"scrambled":choose(scrambled,s,pool),"history":h,"guarded":guard}
        rows.append({"seed":seed,"round":r,"error":e,"syndrome":s,"decisions":decisions})
    # Matched synthetic repeated-measurement histories: terminal ideal,
    # preceding readouts noisy or ideal. Same observations for all policies.
    temporal_rows=[]
    for family in range(3):
        rng=random.Random(50700+family)
        for trial in range(8):
            e=0; states=[]; observations=[]
            for r in range(3):
                events=transition(family)
                e^=rng.choices([x for x,w in events],weights=[w for x,w in events],k=1)[0]
                states.append(e)
                s=cls(e)//16
                if r<2 and trial%2:
                    s^=sum((rng.randrange(3)==0)<<i for i in range(8))
                observations.append(s)
            o1,o2,s=observations
            outputs={}
            for profile in (family,3 if family==2 else (1-family)):
                for cond in (False,True):
                    outputs[profile,cond]=temporal(profile,o1,o2,cond)
                if native:
                    expected=[(c,reps[c],outputs[profile,cond][c]) for cond in (False,True) for c in range(s*16,s*16+16)]
                    require(native_mass(native,"history",profile,o1,o2,s)==expected,"native temporal mass")
                    native_rows+=32
            independent=choose(outputs[family,False],s)
            history=choose(outputs[family,True],s)
            alt=choose(outputs[3 if family==2 else 1-family,True],s)
            base_c=cls(base[s]) if s in base else None
            temporal_rows.append({"family":family,"trial":trial,"readout":"phenomenological" if trial%2 else "ideal",
                "states":states,"error":e,"observations":observations,
                "decisions":{"scalar":base_c,"terminal_only":independent,"temporal":history,"alternate_prior":alt,
                             "guarded":base_c if base_c is not None and base_c==history==alt else None}})
    for r in rows+temporal_rows:
        s=cls(r["error"])//16
        require(all(c is None or c//16==s for c in r["decisions"].values()),"invalid correction syndrome")
        g=r["decisions"]["guarded"]
        require(g is None or g==r["decisions"]["scalar"],"guard changed baseline class")
    negatives=0
    if native:
        for args in (("static",2),("static","01"),("history",4,0,0,0),("history",0,256,0,0),
                     ("history",0,0,-1,0),("history",0,0,0),("query",0,0,4),("query",0,256,0),("unknown",)):
            r=run(native,*args,check=False)
            require(r.returncode!=0 and not r.stdout,"malformed admitted")
            negatives+=1
    # No automatic authority from harmonic confidence, geometry, or leakage.
    harmonic=info.harmonic_witnesses()
    require(len(harmonic["predecessor_substitutions"])==6,"lost harmonic refusal")
    result={"schema":"qada507.adaptive.v1","status":"PASS","native":"PASS" if native else "NOT_RUN",
      "decoder_table":"PASS" if decoder else "NOT_RUN","native_rows":native_rows,"native_policy_rows":policy_rows,"native_admission_checks":admission_checks,"negative_controls":negatives,
      "classes":4096,"patterns":1048576,"bp_rounds":3,"osd_free_limit":4,"osd_order":2,
      "pool_count":len(pools),"max_pool_patterns":max(len(x["patterns"]) for x in pools.values()),
      "pools":[{"profile":p,"syndrome":s,**x} for (p,s),x in pools.items()],
      "exact_static":exact,"nexus_train_seeds":list(range(64)),"nexus_heldout_seeds":list(range(64,128)),
      "nexus_train_counts":[[k,v] for k,v in sorted(train.items())],"nexus_rows":rows,"nexus_counts":counts(rows),
      "temporal_rows":temporal_rows,"temporal_counts":counts(temporal_rows),
      "temporal_by_readout":{k:counts([r for r in temporal_rows if r["readout"]==k]) for k in ("ideal","phenomenological")},
      "harmonic_refusals":harmonic["predecessor_substitutions"],"heralded_leakage":{"status":"REFUSE" if native else "NOT_RUN","model":"out-of-domain flag, separately tested native query"},
      "formal_proof":"NOT_RUN","circuit_level":"NOT_RUN","whole_code_family_holdout":"NOT_RUN",
      "correction_authority":"EXPERIMENTAL_ONLY","physical_claim":False}
    return {**result,"sha256":seal.sha(result)}

def verify(r,**kw):
    require(seal.canonical(r)==seal.canonical(report(**kw)),"adaptive receipt mismatch")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--native",type=Path,required=True)
    p.add_argument("--decoder",type=Path,required=True)
    p.add_argument("--verify",type=Path)
    p.add_argument("--performance",type=Path)
    a=p.parse_args()
    kw=dict(native=a.native,decoder=a.decoder)
    if a.verify:
        require(a.verify.stat().st_size<=16*1024*1024,"receipt bound")
        def unique(pairs):
            out={}
            for k,v in pairs:
                require(k not in out,"duplicate key")
                out[k]=v
            return out
        verify(json.loads(a.verify.read_text(),object_pairs_hook=unique),**kw)
        print("PASS: complete adaptive replay")
    else:
        if a.performance:tracemalloc.start()
        start=time.perf_counter_ns()
        r=report(**kw)
        elapsed=time.perf_counter_ns()-start
        if a.performance:
            _,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
            a.performance.write_text(json.dumps({"scope":"whole Python/native subprocess campaign; Python traced allocations only",
              "elapsed_ns":elapsed,"python_peak_traced_bytes":peak,"receipt_sha256":r["sha256"]},indent=2)+"\n")
        print(json.dumps(r,sort_keys=True,indent=2,allow_nan=False))
if __name__=="__main__":main()
