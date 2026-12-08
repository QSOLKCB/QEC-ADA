"""Independent exact four-dimensional operator reference and native audit."""
import argparse
import hashlib
import itertools
import json
from pathlib import Path
import random
import subprocess

MODELS = ("gf4.v1", "z4.v1", "pauli.v1")
# Polynomial long division, independent of the native bit-plane kernel.
def field_mul(a, b):
    n = 0
    for i in range(2):
        if b & (1 << i):
            n ^= a << i
    for i in (3, 2):
        if n & (1 << i):
            n ^= 7 << (i - 2)
    return n

def trace(a):
    return a ^ field_mul(a, a)

def op(index):
    return index // 16, index // 4 % 4, index % 4

def action(model, o, j):
    p, a, b = o
    if model == MODELS[0]:
        return (p + 2 * trace(field_mul(b, j))) % 4, a ^ j
    if model == MODELS[1]:
        return (p + b * j) % 4, (a + j) % 4
    if model == MODELS[2]:
        return (p + 2 * ((b & j).bit_count() % 2)) % 4, a ^ j
    raise ValueError("unknown model")

def signature(model, o):
    return tuple(action(model, o, j) for j in range(4))

def build_tables():
    tables = {}
    for m in MODELS:
        table = {signature(m, op(i)): op(i) for i in range(64)}
        if len(table) != 64:
            raise ValueError("operator alias")
        tables[m] = table
    return tables

def composed(m, left, right):
    result = []
    for j in range(4):
        p, k = action(m, right, j)
        q, target = action(m, left, k)
        result.append(((p + q) % 4, target))
    return tuple(result)

def word_result(a, b):
    return a ^ b, sum(field_mul((a >> (2*i)) & 3, (b >> (2*i)) & 3) << (2*i) for i in range(32))

def expected_rows():
    tables = build_tables()
    for i in range(4):
        yield ("trace", MODELS[0], i, trace(i))
        if i:
            yield ("inverse", MODELS[0], i, next(j for j in range(4) if field_mul(i,j)==1))
        if i % 2:
            yield ("inverse", MODELS[1], i, i)
        for j in range(4):
            yield ("pair", MODELS[0], i, j, i ^ j, field_mul(i,j))
            yield ("pair", MODELS[1], i, j, (i+j)%4, i*j%4)
            for k in range(32):
                a, b = i << (2*k), j << (2*k)
                yield ("lane", MODELS[0], k, i,j,a,b,i,*word_result(a,b))
    for i in range(64):
        yield ("map", MODELS[0], i, *tables[MODELS[2]][signature(MODELS[0],op(i))], *op(i))
        for j in range(4):
            for m in MODELS:
                yield ("act", m, i,j,*action(m,op(i),j))
        for j in range(64):
            for m in MODELS:
                yield ("compose",m,i,j,*tables[m][composed(m,op(i),op(j))])

def gaussian_overlap(left,right):
    # Trace(U†V) exactly as a Gaussian integer; coefficient is /4.
    z = 0j
    for (p,a),(q,b) in zip(left,right):
        if a == b:
            z += (1j)**((q-p)%4)
    return int(z.real),int(z.imag)

def overlaps():
    return {m:[[gaussian_overlap(signature(MODELS[0],op(i)),signature(m,op(j)))
                for j in range(16)] for i in range(16)] for m in MODELS}

def require(ok, message):
    if not ok:
        raise RuntimeError(message)

def laws():
    for a,b,c in itertools.product(range(4),repeat=3):
        require(field_mul(field_mul(a,b),c)==field_mul(a,field_mul(b,c)),"field associativity")
        require(field_mul(a,b^c)==field_mul(a,b)^field_mul(a,c),"field distributivity")
        require(((a+b)+c)%4==(a+(b+c))%4,"ring associativity")
        require((a*(b+c))%4==((a*b)+(a*c))%4,"ring distributivity")
    require(field_mul(2,2)==3 and (2*2)%4==0,"ring/field negative")
    table=overlaps()
    require(sum(x[0]**2+x[1]**2==16 for row in table[MODELS[2]] for x in row)==16,"packed bijection")
    require(sum(x[0]**2+x[1]**2==16 for row in table[MODELS[1]] for x in row)==4,"cyclic intersection")
    for m in MODELS:
        for i,j in itertools.product(range(16),repeat=2):
            ab=composed(m,op(i),op(j)); ba=composed(m,op(j),op(i))
            p,a,b=op(i); q,c,d=op(j)
            exponent=(2*trace(field_mul(b,c)^field_mul(d,a)) if m==MODELS[0]
                      else (b*c-d*a)%4 if m==MODELS[1]
                      else 2*((b&c).bit_count()+(d&a).bit_count())%4)
            require(all(k==l and (x-y)%4==exponent for (x,k),(y,l) in zip(ab,ba)),"commutator")
    return table

def native_audit(path):
    path=str(Path(path).resolve())
    def run(*args):
        return subprocess.run([path,*map(str,args)],capture_output=True,text=True,timeout=30,check=False)
    r=run("dump")
    require(r.returncode==0,"native dump failed: "+r.stderr)
    expected="".join(" ".join(map(str,row))+"\n" for row in expected_rows())
    require(r.stdout==expected,"native differential mismatch")
    rng=random.Random(501)
    pairs=[(0,0),(2**64-1,2**64-1),(0x5555555555555555,0xAAAAAAAAAAAAAAAA)]
    pairs += [(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(128)]
    for a,b in pairs:
        r2=run("word",MODELS[0],a,b)
        require(r2.returncode==0 and tuple(map(int,r2.stdout.split()))==word_result(a,b),"packed word mismatch")
    negatives=[("inverse",MODELS[0],0),("inverse",MODELS[1],0),("inverse",MODELS[1],2),
               ("inverse",MODELS[0],4),("inverse",MODELS[0],"01"),
               ("word",MODELS[1],1,1),("word",MODELS[0],-1,1),
               ("word",MODELS[0],2**64,1),("compose",MODELS[0],0,0,0,MODELS[1],0,0,0),
               ("compose","unknown",0,0,0,"unknown",0,0,0)]
    for args in negatives:
        refused=run(*args)
        require(refused.returncode!=0 and not refused.stdout,"invalid request admitted")
    return {"status":"PASS","rows":len(expected.splitlines()),"dump_sha256":hashlib.sha256(r.stdout.encode()).hexdigest(),"word_pairs":len(pairs),"negative_controls":len(negatives)}

def qutip_audit(table):
    import numpy as np
    import qutip as qt
    I=qt.qeye(2)
    X=qt.sigmax()
    Z=qt.sigmaz()
    def packed(i):
        _,a,b=op(i)
        return qt.Qobj(qt.tensor(X**(a//2),X**(a%2)).full() @ qt.tensor(Z**(b//2),Z**(b%2)).full())
    cyclic_x=qt.Qobj(np.roll(np.eye(4),1,axis=0))
    cyclic_z=qt.Qobj(np.diag([1,1j,-1,-1j]))
    matrices={MODELS[2]:[packed(i) for i in range(16)],
              MODELS[1]:[cyclic_x**(i//4)*cyclic_z**(i%4) for i in range(16)]}
    field=[]
    # Independent trace pairing: Tr(1)=0, Tr(alpha)=Tr(alpha+1)=1.
    for a,b in itertools.product(range(4),repeat=2):
        x=qt.Qobj(np.eye(4)[:,[j^a for j in range(4)]])
        z=qt.Qobj(np.diag([(-1)**trace(field_mul(b,j)) for j in range(4)]))
        field.append(x*z)
    matrices[MODELS[0]]=field
    maximum=0.0
    for m,ops in matrices.items():
        for i,j in itertools.product(range(16),repeat=2):
            re,im=table[m][i][j]
            residual=abs((field[i].dag()*ops[j]).tr()-complex(re,im))
            maximum=max(maximum,residual)
            require(residual<1e-12,"QuTiP complex overlap mismatch")
        for i,u in enumerate(ops):
            dense=np.zeros((4,4),complex)
            for j,(p,k) in enumerate(signature(m,op(i))):
                dense[k,j]=1j**p
            require(np.max(np.abs(u.full()-dense))<1e-12,"QuTiP action mismatch")
    return {"status":"PASS","qutip":qt.__version__,"numpy":np.__version__,"complex_overlaps":768,"max_trace_residual":maximum}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--native",type=Path)
    p.add_argument("--qutip",action="store_true")
    args=p.parse_args()
    table=laws()
    result={"schema":"qada501.algebra.v1","reference":"PASS","triples":64,"commutator_pairs_per_model":256,
            "overlap_denominator":4,"complex_overlap_numerators":table,
            "native":native_audit(args.native) if args.native else {"status":"NOT_RUN"},
            "qutip":qutip_audit(table) if args.qutip else {"status":"NOT_RUN"},
            "spark_proof":"NOT_RUN"}
    print(json.dumps(result,sort_keys=True,indent=2,allow_nan=False))
if __name__=="__main__":
    main()
