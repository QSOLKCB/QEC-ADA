"""QADA-503 independent coordinate derivation, full trace comparison and synthetic matched control."""
import argparse
from collections import Counter
from functools import lru_cache
import hashlib
import itertools
import json
from pathlib import Path
import random
import subprocess
import qada502_verify as qec

PIN="24c7b5bb8b158d84e08b10ccc8fdd16b6889b7e4"
TREE="77b25e6c53b8f946cabcceb16bd81ea1d0fc5831"
SOURCES={"src/ve/graph.rs":"ec67ee5478bfe31d16105bb8331c9eca12dc42b6",
         "src/ve/mod.rs":"b2ed9573861dfe531099595b9b4040cc44445fd1",
         "src/ve/lattice.rs":"ea4e22529a8b09bc6b24f58c0d5db0db17e0444d",
         "src/ve/atlas.rs":"2e1923cc2568232a8a1eafad70d166c155188344",
         "docs/LATTICE.md":"6a8c07730bef2c1d988397df087d41537d3d3b02",
         "docs/ATLAS.md":"edf467b281c319a9c25fa15134d40b41c4f05550",
         "LICENSE":"d0a1fa1482eea82e19510e7920cbe3a03e41f691"}
MASK=(1<<32)-1
require=qec.require
@lru_cache(maxsize=1)
def graph():
    v=tuple(p for p in itertools.product((-1,0,1),repeat=3) if p.count(0)==1)
    e=tuple((i,j) for i,j in itertools.combinations(range(12),2)
            if sum((a-b)**2 for a,b in zip(v[i],v[j]))==2)
    t=tuple(p for p in itertools.combinations(range(12),3)
            if all(pair in e for pair in itertools.combinations(p,2)))
    owners=tuple(tuple(i for i,f in enumerate(t) if set(pair)<=set(f)) for pair in e)
    require((len(v),len(e),len(t))==(12,24,8),"graph counts")
    require(all(len(x)==1 for x in owners),"face ownership")
    def search(k,used):
        if k==len(e): return ()
        a,b=e[k]
        for c in range(4):
            if c in used[a] or c in used[b]: continue
            nxt=list(used)
            nxt[a]=used[a]|{c}
            nxt[b]=used[b]|{c}
            tail=search(k+1,nxt)
            if tail is not None: return (c,)+tail
        return None
    colors=search(0,[frozenset() for _ in v])
    require(colors is not None,"no factorization")
    for c in range(4):
        require(sorted(x for i,p in enumerate(e) if colors[i]==c for x in p)==list(range(12)),"not a perfect matching")
    return v,e,t,colors,tuple(x[0] for x in owners)

def mix(x):
    x &= MASK
    x=((x^(x>>16))*0x21f0aaad)&MASK
    x=((x^(x>>15))*0x735a2d97)&MASK
    return x^(x>>15)

def plan(seed,r):
    h=mix((((seed<<7)|(seed>>25))&MASK)^((r*0x2545f491)&MASK)^0x734c4154)
    return h&3,bool(h&4),(h>>3)&7

def seeded(cells,seed):
    return tuple(mix(mix(seed^0x6e657875)+c*0x9e3779b1+v*0x7f4a7c15)&3
                 for c in range(cells) for v in range(12))

def step(state,seed,r,inverse=False):
    _,edges,faces,colors,owners=graph()
    cells=len(state)//12
    m,flip,f=plan(seed,r)
    # Implement coupling as a gather permutation, rather than in-place swaps.
    def couple(x):
        return tuple(x[12*((c+(1 if (c+r)%2==0 else -1))%cells)+v] if v in faces[f] else x[12*c+v]
                     for c in range(cells) for v in range(12))
    def local(x,sign):
        out=list(x)
        for i,(a,b) in enumerate(edges):
            if colors[i]!=m: continue
            if flip: a,b=b,a
            for c in range(cells):
                w=mix(seed+r*0x27d4eb2f+c*0x165667b1+owners[i]*0x9e3779b1)%3
                delta=1+(x[12*c+a]+w+i+c)%3
                out[12*c+b]=(x[12*c+b]+sign*delta)%4
        return tuple(out)
    return local(couple(state),-1) if inverse else couple(local(state,1))

def trace(cells,rounds,seed,slot,delta):
    state=list(seeded(cells,seed))
    state[slot]=(state[slot]+delta)%4
    rows=[tuple(state)]
    for r in range(rounds): rows.append(step(rows[-1],seed,r))
    for r in reversed(range(rounds)): rows.append(step(rows[-1],seed,r,True))
    require(rows[-1]==rows[0] and rows[rounds+1:]==list(reversed(rows[:rounds])),"inverse mismatch")
    return rows

def run_cli(native,*args,check=True):
    return subprocess.run([str(Path(native).resolve()),*map(str,args)],check=check,capture_output=True,text=True,timeout=30)
def native_trace(native,cells,rounds,seed,slot,delta):
    rows=trace(cells,rounds,seed,slot,delta)
    actual=run_cli(native,"trace",cells,rounds,seed,slot,delta).stdout
    expected="".join("".join(map(str,row))+"\n" for row in rows)
    require(actual==expected,"native state mismatch")
    return rows,actual.encode()

def donor_check(root):
    # Object-only verification, no checkout, imports, network or Rust execution.
    import os
    env=dict(os.environ,GIT_NO_LAZY_FETCH="1",GIT_NO_REPLACE_OBJECTS="1",GIT_TERMINAL_PROMPT="0")
    def git(*args):
        return subprocess.run(["git","--no-replace-objects","-C",str(root),*args],env=env,
                              check=True,capture_output=True,timeout=30).stdout
    require(git("rev-parse",PIN+"^{commit}").decode().strip()==PIN,"donor commit")
    require(git("rev-parse",PIN+"^{tree}").decode().strip()==TREE,"donor tree")
    for path,sha in SOURCES.items():
        require(git("ls-tree",PIN,"--",path).decode().strip()==f"100644 blob {sha}\t{path}","donor path identity")
        raw=git("cat-file","blob",sha)
        require(hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==sha,"donor blob")
    return {"status":"PASS","files":len(SOURCES)}

def projected(a,b):
    # Five fixed vertices in the first two cells: differences mod 4 become
    # *labels* for X and Z masks; this is not a ring-to-field homomorphism.
    return tuple(((b[i]-a[i])%4)|(((b[12+i]-a[12+i])%4)<<2) for i in range(5))

def pattern(labels):
    return sum(((k>>1)&1)<<i | ((k>>3)&1)<<(i+5) |
               (k&1)<<(i+10) | ((k>>2)&1)<<(i+15) for i,k in enumerate(labels))

def experiment(native,decoder):
    v,e,t,colors,owners=graph()
    lines=["v "+" ".join(map(str,p)) for p in v]
    lines+=["e "+" ".join(map(str,(*p,colors[i],owners[i]))) for i,p in enumerate(e)]
    lines+=["t "+" ".join(map(str,p)) for p in t]
    require(run_cli(native,"graph").stdout=="\n".join(lines)+"\n","native graph mismatch")
    atlas=[]
    for d,l,r in itertools.product(range(12),range(3),range(1025)):
        end=4*((d//4+(l+1)*r)%3)+(d%4+r)%4
        atlas.append(f"{d} {l} {r} {end} {d}\n")
    require(run_cli(native,"atlas").stdout=="".join(atlas),"atlas mismatch")
    digest=hashlib.sha256()
    state_rows=registers=trajectories=0
    def checked(c,r,s,k,d):
        nonlocal state_rows,registers,trajectories
        rows,raw=native_trace(native,c,r,s,k,d)
        digest.update(f"{c}:{r}:{s}:{k}:{d}\n".encode()+raw)
        state_rows+=len(rows)
        registers+=len(rows)*c*12
        trajectories+=1
        return rows
    for c,r,s in [(2,1,0),(4,3,0xffffffff),(6,257,0x4e455853),(64,16,7),(2,1024,0)]:
        checked(c,r,s,0,0)
    # Freeze 128 synthetic paired histories; shuffle within round across seeds.
    cohort=[]
    for seed in range(128):
        a=checked(2,16,seed,0,0)
        b=checked(2,16,seed,seed%24,1+seed%3)
        cohort.append([projected(a[r],b[r]) for r in range(1,17)])
    words,synd,span,reps,expected=qec.model()
    table=qec.native_table(decoder)
    require(table==expected,"native decoder table mismatch")
    def classify(labels):
        p=pattern(labels)
        a,b=p&1023,p>>10
        s=synd[a]+16*synd[b]
        c=table.get(s)
        outcome="refused" if c is None else "corrected" if (a^(c&1023)) in span and (b^(c>>10)) in span else "logical_failure"
        return {"labels":labels,"pattern":p,"syndrome":s,"correction":c,"outcome":outcome}
    structured=[]; shuffled=[]
    rng=random.Random(503)
    for r in range(16):
        original=[row[r] for row in cohort]
        cols=[list(col) for col in zip(*original)]
        for col in cols: rng.shuffle(col)
        control=list(zip(*cols))
        require(all(Counter(x[i] for x in original)==Counter(x[i] for x in control) for i in range(5)),"marginal mismatch")
        for seed,(a,b) in enumerate(zip(original,control)):
            structured.append({"round":r+1,"seed":seed,**classify(a)})
            shuffled.append({"round":r+1,"seed":seed,**classify(b)})
    def counts(rows):
        c=Counter(x["outcome"] for x in rows)
        return {k:c[k] for k in ("corrected","refused","logical_failure")}
    negatives=[("trace",1,1,0,0,0),("trace",3,1,0,0,0),("trace",66,1,0,0,0),
               ("trace",2,0,0,0,0),("trace",2,1025,0,0,0),("trace",2,1,4294967296,0,0),
               ("trace",2,1,0,24,0),("trace",2,1,0,0,4),("trace",2,1,"-1",0,0)]
    for args in negatives:
        res=run_cli(native,*args,check=False)
        require(res.returncode!=0 and not res.stdout,"invalid trace admitted")
    return {"schema":"qada503.nexus.v1","status":"PASS","pin":PIN,"vertices":len(v),"edges":len(e),
            "triangles":len(t),"matchings":4,"atlas_rows":len(atlas),"trajectories":trajectories,
            "state_rows":state_rows,"register_comparisons":registers,"trace_sha256":digest.hexdigest(),
            "negative_controls":len(negatives),"marginal_checks":16*5,"structured_counts":counts(structured),
            "shuffled_counts":counts(shuffled),"structured":structured,"shuffled":shuffled,
            "decoder_authority":"unchanged QADA-502 table","rust_execution":"NOT_RUN","lean_proof":"NOT_RUN",
            "physical_claim":False}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--native",type=Path,required=True)
    p.add_argument("--decoder",type=Path,required=True)
    p.add_argument("--donor",type=Path)
    args=p.parse_args()
    r=experiment(args.native,args.decoder)
    r["donor_objects"]=donor_check(args.donor) if args.donor else {"status":"NOT_RUN"}
    print(json.dumps(r,sort_keys=True,indent=2,allow_nan=False))
if __name__=="__main__":
    main()
