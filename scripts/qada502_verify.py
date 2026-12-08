"""Independent exact packed-ququart evaluator, with bytewise native comparison."""
import argparse
import hashlib
import itertools
import json
from pathlib import Path
import subprocess
import tempfile
from fractions import Fraction
import qada500_fer as frozen

WORDS = ("XZZXI", "IXZZX", "XIXZZ", "ZXIXZ")
PATTERNS = 16**5
REFUSAL = 0xffffff
def require(condition, message):
    if not condition:
        raise RuntimeError(message)

def lane_word(e):
    return tuple("IXZY"[((e >> i)&1) + 2*((e >> (i+5))&1)] for i in range(5))

def syndrome_word(word):
    return sum((sum(a != b and a != "I" and b != "I" for a,b in zip(word,g)) % 2) << i
               for i,g in enumerate(WORDS))

def encode(word):
    return sum(((c in "XY") << i) + ((c in "ZY") << (i+5)) for i,c in enumerate(word))

def support(word):
    return sum((c != "I") << i for i,c in enumerate(word))

def model():
    words = tuple(lane_word(e) for e in range(1024))
    synd = tuple(map(syndrome_word, words))
    span = {0}
    for g in WORDS:
        require(syndrome_word(g)==0, "noncommuting generators")
        span |= {e ^ encode(g) for e in span}
    require(len(span)==16,"dependent generators")
    dist=min(support(words[e]).bit_count() for e in range(1024) if synd[e]==0 and e not in span)
    require(dist==3,"distance")
    reps={}
    for e,w in enumerate(words):
        if support(w).bit_count()<=1:
            require(synd[e] not in reps,"collision")
            reps[synd[e]]=e
    require(len(reps)==16,"incomplete lane table")
    table={}
    for a,b in itertools.product(range(16), repeat=2):
        x,y=reps[a],reps[b]
        if (support(words[x])|support(words[y])).bit_count()<=1:
            table[a+16*b]=x+1024*y
    require(len(table)==76,"radius-one table")
    logical_x, logical_z=encode("XXXXX"),encode("ZZZZZ")
    require(synd[logical_x]==synd[logical_z]==0 and logical_x not in span and logical_z not in span
            and sum(a!=b for a,b in zip("XXXXX","ZZZZZ"))%2==1,"logical operators")
    return words,synd,span,reps,table

def native_table(native):
    result=subprocess.run([str(Path(native).resolve()),"table"],check=True,capture_output=True,text=True,timeout=30)
    rows=[tuple(map(int,line.split())) for line in result.stdout.splitlines()]
    require([s for s,c in rows]==list(range(256)),"native table coverage/order")
    return {s:c for s,c in rows if c!=-1}

def audit(native):
    words,synd,span,reps,table=model()
    require(native_table(native)==table,"syndrome table mismatch")
    support_masks=tuple(map(support,words))
    historical=frozen.model()
    census=[[0]*3 for _ in range(6)]
    digest=hashlib.sha256()
    controls={}
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/"census.bin"
        subprocess.run([str(Path(native).resolve()),"census",str(path)],check=True,timeout=120)
        require(path.stat().st_size==5*PATTERNS,"native census length")
        with path.open("rb") as f:
            for b in range(1024):
                expected=bytearray()
                for a in range(1024):
                    s=synd[a]+16*synd[b]
                    c=table.get(s,REFUSAL)
                    outcome=1 if c==REFUSAL else 0 if (a^(c&1023)) in span and (b^(c>>10)) in span else 2
                    w=(support_masks[a]|support_masks[b]).bit_count()
                    require(outcome==frozen.classify(historical[a],historical[b]),"frozen outcome mismatch")
                    if w==2 and outcome in (1,2):
                        controls.setdefault(str(outcome),a+1024*b)
                    census[w][outcome]+=1
                    expected.extend((s,c&255,(c>>8)&255,c>>16,outcome))
                actual=f.read(len(expected))
                require(actual==expected,f"native pattern discrepancy in block {b}")
                digest.update(actual)
            require(not f.read(1),"trailing bytes")
    require(tuple(map(tuple,census))==frozen.EXPECTED,"historical aggregate mismatch")
    negatives=[("decode","packed-ququart.v1","256"),("decode","packed-ququart.v1","-1"),
               ("decode","packed-ququart.v1","01"),("decode","gf4.v1","0"),
               ("decode","packed-ququart.v1","1.0"),("decode","packed-ququart.v1")]
    for args in negatives:
        r=subprocess.run([str(Path(native).resolve()),*args],capture_output=True,timeout=10)
        require(r.returncode!=0 and not r.stdout,"invalid decode accepted")
    rates=[]
    for p in map(Fraction,("0",".001",".01",".05",".1",".2","1")):
        fer=sum((r[1]+r[2])*(p/15)**w*(1-p)**(5-w) for w,r in enumerate(census))
        require(fer==sum(frozen.exact(p)[1:]),"FER mismatch")
        rates.append({"p":str(p),"fer_fraction":str(fer),"fer":float(fer)})
    return {"schema":"qada502.exact.v1","status":"PASS","patterns":PATTERNS,"record_bytes":5,
            "census_sha256":digest.hexdigest(),"weight_counts":census,"stabilizer_rank":8,
            "logical_dimension":4,"site_distance":3,"admitted_syndromes":76,"refused_syndromes":180,
            "negative_controls":len(negatives),"weight_two_controls":controls,"rates":rates,
            "historical_reference":"frozen QADA-500; donor source read, not executed"}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--native",type=Path,required=True)
    args=p.parse_args()
    print(json.dumps(audit(args.native),sort_keys=True,indent=2))
if __name__=="__main__":
    main()
