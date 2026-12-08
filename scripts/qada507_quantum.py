"""Bounded numerical recovery of native MAP and baseline, with explicit leakage erasure."""
import argparse
import itertools
import json
from pathlib import Path
import numpy as np
from scipy import sparse
from scipy.linalg import expm
import qada507_verify as v
import qada502_verify as qec

TOL=1e-10
def experiment(native,decoder,backend):
    cls,reps,_,base,span=v.model()
    v.require(qec.native_table(decoder)==base,"baseline drift")
    qt=None
    if backend=="qutip":
        import qutip as qt
    I=np.eye(2,dtype=complex);X=np.array([[0,1],[1,0]],complex);Z=np.diag([1,-1]).astype(complex)
    single={"I":I,"X":X,"Z":Z,"Y":1j*X@Z}
    words,_,_,lane_reps,_=qec.model()
    def tensor(ms):
        if qt:
            return qt.tensor([qt.Qobj(m).to("csr") for m in reversed(ms)]).data.as_scipy().tocsr()
        r=sparse.csr_matrix([[1]],dtype=complex)
        for m in reversed(ms):r=sparse.kron(r,sparse.csr_matrix(m),format="csr")
        return r
    def pauli(e):
        return tensor([np.kron(single[a],single[b]) for a,b in zip(words[e&1023],words[e>>10])])
    ident=np.eye(4,dtype=complex)
    def local(site,m):
        ms=[ident]*5;ms[site]=m
        return tensor(ms)
    g=[pauli(qec.encode(w)<<shift) for shift in (0,10) for w in qec.WORDS]
    seed=np.zeros(1024,complex);seed[0]=1
    for op in g:seed=(seed+op@seed)/2
    v.require(np.linalg.norm(seed)>TOL,"zero seed")
    seed/=np.linalg.norm(seed)
    xa,xb=pauli(31),pauli(31<<10)
    V=np.column_stack([seed,xb@seed,xa@seed,xa@xb@seed])
    eye=np.eye(4)
    v.require(np.max(np.abs(V.conj().T@V-eye))<TOL,"isometry")
    for op in g:v.require(np.max(np.abs(op@V-V))<TOL,"code space")
    maps={"scalar":base}
    for p in range(2):
        actual=v.native_policy(native,p)
        table={}
        for s,(c,e) in actual.items():
            expected=v.choose(v.static(p),s)
            v.require((c,e)==((-1,-1) if expected is None else (expected,reps[expected])),"native policy")
            if c>=0:
                v.require(cls(e)==c and c//16==s,"invalid correction")
                table[s]=e
        maps["joint_map_"+str(p)]=table
    adj={}
    for name,table in maps.items():
        blocks=[sparse.csr_matrix(pauli(table.get(s,lane_reps[s%16]+1024*lane_reps[s//16]))@V) for s in range(256)]
        W=sparse.hstack(blocks,format="csr")
        gram=W.conj().T@W-sparse.eye(1024,format="csr")
        v.require(max(abs(gram.data),default=0)<TOL,"syndrome basis")
        for i,op in enumerate(g):
            signs=np.repeat([(-1)**((s>>i)&1) for s in range(256)],4)
            diff=op@W-W@sparse.diags(signs,dtype=complex,format="csr")
            v.require(max(abs(diff.data),default=0)<TOL,"syndrome basis labeling")
        adj[name]=W.conj().T.tocsr()
    def recover(ops):
        ev=[op@V for op in ops]
        result={}
        for name,table in maps.items():
            tp=np.zeros((4,4),complex);f=accept=0.
            for state in ev:
                A=(adj[name]@state).reshape(256,4,4)
                tp+=np.einsum("sji,sjk->ik",A.conj(),A)
                for s in table:
                    mat=A[s];accept+=float(np.linalg.norm(mat)**2/4)
                    f+=float(abs(np.trace(mat))**2/16)
            error=float(np.max(np.abs(tp-eye)))
            v.require(error<TOL and -TOL<=f<=accept+TOL and accept<=1+TOL,"non-CPTP recovery")
            result[name]={"entanglement_fidelity":f,"erasure":1-accept,"trace_residual":error}
        return result
    rows=[]
    cx=np.roll(ident,1,axis=0);cz=np.diag([1,1j,-1,-1j])
    for site in range(5):
        for a,b in itertools.product(range(4),repeat=2):
            if a==b==0:continue
            rows.append({"kind":"cyclic","site":site,"label":[a,b],"policies":recover([local(site,np.linalg.matrix_power(cx,a)@np.linalg.matrix_power(cz,b))])})
        for theta in (.13,.37):
            rows.append({"kind":"coherent","site":site,"theta":theta,"policies":recover([local(site,expm(-1j*theta*(cx+cx.conj().T)/2))])})
    # Real bounded dimension-five local erasure channel (separate from Pauli noise).
    # K0 embeds the surviving 4-state vector; Kj map each level to |4>.
    leakage=[]
    for gamma in (.05,.2):
        K0=np.zeros((5,4),complex);K0[:4,:]=np.sqrt(1-gamma)*ident
        ks=[K0]
        for j in range(4):
            k=np.zeros((5,4),complex);k[4,j]=np.sqrt(gamma);ks.append(k)
        completeness=sum(k.conj().T@k for k in ks)
        v.require(np.max(np.abs(completeness-ident))<TOL,"leakage CPTP")
        for site in range(5):
            # Tensor axis order site4..site0. Move selected local axis first.
            state=np.moveaxis(V.reshape(4,4,4,4,4,4),4-site,0).reshape(4,-1)
            survived=(K0@state)[:4,:].reshape((4,4,4,4,4,4))
            decoded=np.moveaxis(survived,0,4-site).reshape(1024,4)
            leak=sum(float(np.linalg.norm(k@state)**2/4) for k in ks[1:])
            A=V.conj().T@decoded
            v.require(abs(leak-gamma)<TOL and np.max(np.abs(A-np.sqrt(1-gamma)*eye))<TOL,"leakage witness")
            for p in range(2):
                v.require(v.run(native,"query",p,0,1).stdout=="-1\n","leakage admitted")
            leakage.append({"site":site,"gamma":gamma,"erasure":leak,"entanglement_fidelity":float(abs(np.trace(A))**2/16)})
    v.require(all(abs(x["policies"]["scalar"]["entanglement_fidelity"]-1)<TOL for x in rows),"baseline quantum control")
    return {"schema":"qada507.quantum.v1","status":"PASS","backend":backend,"qutip":qt.__version__ if qt else None,
        "numpy":np.__version__,"channels":len(rows),"leakage_channels":len(leakage),
        "minimum_fidelity":{name:min(r["policies"][name]["entanglement_fidelity"] for r in rows) for name in maps},
        "rows":rows,"leakage":leakage,"physical_claim":False}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--native",type=Path,required=True)
    p.add_argument("--decoder",type=Path,required=True)
    p.add_argument("--backend",choices=("scipy","qutip"),default="scipy")
    a=p.parse_args()
    print(json.dumps(experiment(a.native,a.decoder,a.backend),sort_keys=True,indent=2,allow_nan=False))
if __name__=="__main__":main()
