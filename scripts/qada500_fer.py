"""Independent, bounded packed [[5,1,3]]_4 FER reference; no donor imports."""
import argparse
import hashlib
import json
import math
import random
import re
from fractions import Fraction
from functools import lru_cache

WORDS = ('XZZXI', 'IXZZX', 'XIXZZ', 'ZXIXZ')
EXPECTED = ((1,0,0),(75,0,0),(0,1800,450),(300,23400,10050),
            (5175,178200,69750),(13905,533880,211590))
OUTCOMES = ('corrected','detected_uncorrectable','logical_failure')

def bits(word):
    return sum((c in 'XY') << i | (c in 'YZ') << (i+5) for i,c in enumerate(word))

def symplectic(a,b):
    return (((a & 31) & (b >> 5)).bit_count() + ((b & 31) & (a >> 5)).bit_count()) % 2

@lru_cache(maxsize=1)
def model():
    rows = tuple(map(bits, WORDS))
    span = {0}
    for row in rows:
        span |= {s ^ row for s in span}
    if len(span) != 16 or any(symplectic(a,b) for a in rows for b in rows):
        raise ValueError('invalid stabilizer')
    def syndrome(e):
        return sum(symplectic(e,r)<<i for i,r in enumerate(rows))
    table = {0:(0,0)}
    for i in range(5):
        for e in (1<<i,1<<(i+5),(1<<i)|(1<<(i+5))):
            s = syndrome(e)
            if s in table:
                raise ValueError('unexpected radius-one collision')
            table[s] = (e,1<<i)
    states = []
    for e in range(1024):
        c, site = table[syndrome(e)]
        states.append(((e | (e >> 5)) & 31,site,(e ^ c) in span))
    return tuple(states)

def classify(a,b):
    ma,ca,ok_a = a
    mb,cb,ok_b = b
    return 1 if (ca | cb).bit_count() > 1 else 0 if ok_a and ok_b else 2

@lru_cache(maxsize=1)
def census():
    states = model()
    rows = [[0]*3 for _ in range(6)]
    for a in states:
        for b in states:
            rows[(a[0] | b[0]).bit_count()][classify(a,b)] += 1
    result = tuple(map(tuple,rows))
    if result != EXPECTED or any(sum(row) != math.comb(5,w)*15**w for w,row in enumerate(result)):
        raise RuntimeError('historical census discrepancy')
    return result

def probability(text):
    if not re.fullmatch(r'(?:[0-9]{1,12}(?:\.[0-9]{1,12})?|\.[0-9]{1,12})(?:[eE][+-]?[0-9]{1,2})?|[0-9]{1,12}/[0-9]{1,13}', text):
        raise ValueError('expected a bounded decimal, scientific notation or fraction')
    p = Fraction(text)
    if not 0 <= p <= 1 or p.denominator > 10**12:
        raise ValueError('probability must be in [0,1], denominator <= 10^12')
    return p

def exact(p):
    return tuple(sum((row[i]*(p/15)**w*(1-p)**(5-w) for w,row in enumerate(census())),Fraction(0)) for i in range(3))

def monte_carlo(p,trials,seed):
    if type(trials) is not int or not 1 <= trials <= 1000000:
        raise ValueError('trials must be 1..1000000')
    rng = random.Random(seed)
    states = model()
    counts = [0]*3
    for _ in range(trials):
        a=b=0
        for i in range(5):
            if rng.randrange(p.denominator) < p.numerator:
                k = rng.randrange(1,16)
                a |= ((k&1)<<i) | (((k>>1)&1)<<(i+5))
                b |= (((k>>2)&1)<<i) | (((k>>3)&1)<<(i+5))
        counts[classify(states[a],states[b])] += 1
    failures=counts[1]+counts[2]
    f=failures/trials
    z=1.959963984540054
    d=1+z*z/trials
    center=(f+z*z/(2*trials))/d
    radius=z*math.sqrt(f*(1-f)/trials+z*z/(4*trials**2))/d
    return {'counts':dict(zip(OUTCOMES,counts)), 'fer':f, 'wilson95':[max(0,center-radius),min(1,center+radius)]}

def report(rates,trials,seed):
    result=[]
    for p in rates:
        values=exact(p)
        if sum(values)!=1:
            raise RuntimeError('channel normalization failure')
        fer=values[1]+values[2]
        row={'p':str(p),'exact':{k:str(v) for k,v in zip(OUTCOMES,values)},'fer_fraction':str(fer),'fer':float(fer)}
        if trials:
            # Bind RNG stream to the normalized probability, not order in the sweep.
            cell_seed=int.from_bytes(hashlib.sha256(f'{seed}:{p}'.encode()).digest(),'big')
            row['monte_carlo']=monte_carlo(p,trials,cell_seed)
        result.append(row)
    return {'schema':'qada500.packed-fer.v1','model':'iid per-ququart packed depolarizing; ideal syndrome, radius one','patterns':16**5,'weight_counts':[dict(zip(OUTCOMES,row)) for row in census()], 'trials_per_rate':trials,'seed':seed,'rates':result}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--p',nargs='+',default=['0','0.001','0.01','0.05','0.1','0.2','1'])
    parser.add_argument('--trials',type=int,default=0)
    parser.add_argument('--seed',type=int,default=500)
    args=parser.parse_args()
    try:
        if not 0<=args.trials<=1000000 or len(args.p)>100 or len(set(map(probability,args.p)))!=len(args.p):
            raise ValueError('invalid trials or probability sweep')
        print(json.dumps(report(list(map(probability,args.p)),args.trials,args.seed),sort_keys=True,indent=2,allow_nan=False))
    except (ValueError,ZeroDivisionError) as exc:
        parser.error(str(exc))

if __name__=='__main__':
    main()
