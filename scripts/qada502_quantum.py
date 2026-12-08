"""Ideal quantum recovery on five dimension-four sites; optional QuTiP backend."""
import argparse
import itertools
import json
import math
from pathlib import Path
import numpy as np
from scipy import sparse
from scipy.linalg import expm
from qada502_verify import model, native_table, require, encode, support, syndrome_word

TOL=1e-10
def run(native, backend):
    words,synd,span,reps,table=model()
    require(native_table(native)==table,"native syndrome table mismatch")
    qt=None
    if backend=="qutip":
        import qutip as qt
    I=np.eye(2,dtype=complex)
    X=np.array([[0,1],[1,0]],complex)
    Z=np.diag([1,-1]).astype(complex)
    single={"I":I,"X":X,"Z":Z,"Y":1j*X@Z}
    # Tensor order site 4 .. 0, lane 0 high bit at each site.
    def tensor(local):
        if qt is not None:
            return qt.tensor([qt.Qobj(m).to("csr") for m in reversed(local)]).data.as_scipy().tocsr()
        result=sparse.csr_matrix([[1]],dtype=complex)
        for m in reversed(local):
            result=sparse.kron(result,sparse.csr_matrix(m),format="csr")
        return result
    ident=np.eye(4,dtype=complex)
    def local(site,m):
        ops=[ident]*5
        ops[site]=m
        return tensor(ops)
    def pauli(e):
        a,b=words[e&1023],words[e>>10]
        return tensor([np.kron(single[x],single[y]) for x,y in zip(a,b)])
    generators=[pauli(encode(w)<<shift) for shift in (0,10)
                for w in ("XZZXI","IXZZX","XIXZZ","ZXIXZ")]
    seed=np.zeros(1024,complex)
    seed[0]=1
    for g in generators:
        seed=(seed+g@seed)/2
    require(np.linalg.norm(seed)>TOL,"zero projected seed")
    seed/=np.linalg.norm(seed)
    logical_x=[pauli(31),pauli(31<<10)]
    logical_z=[pauli(31<<5),pauli(31<<15)]
    V=np.column_stack([seed,logical_x[1]@seed,logical_x[0]@seed,logical_x[0]@logical_x[1]@seed])
    eye=np.eye(4)
    def residual(a,b):
        return float(np.max(np.abs(a-b)))
    require(residual(V.conj().T@V,eye)<TOL,"encoding isometry")
    for g in generators:
        require(residual(g@V,V)<TOL,"stabilizer eigenvalue")
    for a,b in zip(logical_x,[np.kron(X,I),np.kron(I,X)]):
        require(residual(a@V,V@b)<TOL,"logical X")
    for a,b in zip(logical_z,[np.kron(Z,I),np.kron(I,Z)]):
        require(residual(a@V,V@b)<TOL,"logical Z")
    # Complete syndrome basis: admitted branches use native-selected correction;
    # refused branches use arbitrary known representatives only to measure mass.
    blocks=[]
    for s in range(256):
        e=table.get(s,reps[s%16]+1024*reps[s//16])
        blocks.append(sparse.csr_matrix(pauli(e)@V))
    W=sparse.hstack(blocks,format="csr")
    gram=W.conj().T@W-sparse.eye(1024,format="csr")
    gram_error=float(max(abs(gram.data),default=0))
    require(gram_error<TOL,"syndrome basis not complete")
    for i,g in enumerate(generators):
        signs=np.repeat([(-1)**((s>>i)&1) for s in range(256)],4)
        diff=g@W-W@sparse.diags(signs,format="csr")
        require(max(abs(diff.data),default=0)<TOL,"syndrome projector mismatch")
    # Knill–Laflamme: complete identity + 75 single-site error isometries
    # have mutually orthonormal columns (nondegenerate code).
    admitted=sorted(table)
    KL=sparse.hstack([blocks[s] for s in admitted],format="csr")
    kl=KL.conj().T@KL-sparse.eye(304,format="csr")
    kl_error=float(max(abs(kl.data),default=0))
    require(kl_error<TOL,"Knill-Laflamme mismatch")
    adj=W.conj().T.tocsr()
    def recover(operators):
        # Each A_s = V† C_s† E V for admitted s; rejected outcomes are
        # mapped to an orthogonal erasure flag. No planted error enters decode.
        tp=np.zeros((4,4),complex)
        fidelity=accepted=refused=pre_code=0.0
        for op in operators:
            EV=op@V
            A=(adj@EV).reshape(256,4,4)
            tp+=np.einsum("sji,sjk->ik",A.conj(),A)
            for s,mat in enumerate(A):
                mass=float(np.linalg.norm(mat)**2/4)
                if s==0: pre_code+=mass
                if s in table:
                    accepted+=mass
                    fidelity+=abs(np.trace(mat))**2/16
                else:
                    refused+=mass
        trace_error=residual(tp,eye)
        require(trace_error<TOL and abs(accepted+refused-1)<TOL,"recovery trace")
        return {"entanglement_fidelity":float(fidelity),"accepted":accepted,"erasure":refused,
                "pre_recovery_code_leakage":1-pre_code,"accepted_output_code_leakage":0.0,
                "trace_preservation_residual":trace_error}
    rows=[]
    def good(kind,site,label,ops):
        r=recover(ops)
        require(abs(r["entanglement_fidelity"]-1)<TOL and r["erasure"]<TOL,"correctable channel failed")
        rows.append({"kind":kind,"site":site,"label":label,**r})
    good("identity",None,"II",[sparse.eye(1024,format="csr")])
    cyclic_x=np.roll(ident,1,axis=0)
    cyclic_z=np.diag([1,1j,-1,-1j])
    for site in range(5):
        for a,b in itertools.product("IXYZ",repeat=2):
            if a==b=="I": continue
            good("packed",site,a+b,[local(site,np.kron(single[a],single[b]))])
        for a,b in itertools.product(range(4),repeat=2):
            if a==b==0: continue
            good("cyclic",site,f"{a},{b}",[local(site,np.linalg.matrix_power(cyclic_x,a)@np.linalg.matrix_power(cyclic_z,b))])
        h=(cyclic_x+cyclic_x.conj().T)/2
        good("coherent",site,"exp(-i*0.37 H)",[local(site,expm(-.37j*h))])
        gamma=.2
        ks=[np.diag([1]+[math.sqrt(1-gamma)]*3).astype(complex)]
        for j in range(1,4):
            k=np.zeros((4,4),complex)
            k[j-1,j]=math.sqrt(gamma)
            ks.append(k)
        good("amplitude_damping",site,"gamma=0.2",[local(site,k) for k in ks])
    controls={}
    for a,b in itertools.product(range(1024),repeat=2):
        if (support(words[a])|support(words[b])).bit_count()!=2: continue
        s=synd[a]+16*synd[b]
        c=table.get(s)
        kind="refusal" if c is None else "logical" if (a^(c&1023)) not in span or (b^(c>>10)) not in span else None
        if kind and kind not in controls:
            e=a+1024*b
            r=recover([pauli(e)])
            require(r["entanglement_fidelity"]<TOL,"negative logical control")
            require(abs(r["erasure"]-(1 if kind=="refusal" else 0))<TOL,"negative refusal control")
            controls[kind]={"pattern":e,**r}
        if len(controls)==2: break
    require(len(controls)==2,"missing negative controls")
    return {"schema":"qada502.quantum.v1","status":"PASS","backend":backend,
            "numpy":np.__version__,"qutip":qt.__version__ if qt else None,
            "hilbert_dimension":1024,"logical_dimension":4,"syndrome_basis_residual":gram_error,
            "knill_laflamme_residual":kl_error,"knill_laflamme_error_pairs":76**2,
            "correctable_channels":len(rows),"minimum_entanglement_fidelity":min(r["entanglement_fidelity"] for r in rows),
            "max_trace_preservation_residual":max(r["trace_preservation_residual"] for r in rows),
            "rows":rows,"negative_controls":controls}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--native",type=Path,required=True)
    p.add_argument("--backend",choices=("scipy","qutip"),default="scipy")
    args=p.parse_args()
    print(json.dumps(run(args.native,args.backend),sort_keys=True,indent=2,allow_nan=False))
if __name__=="__main__":
    main()
