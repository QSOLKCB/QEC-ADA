"""Synthetic PCM observer: independent integer projections, sealed intake and full replay."""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import random
import struct
import subprocess
import wave

import qada500_audit
import qada502_verify as qec
import qada504_verify as transport

RATE=16000
PERIOD=16
N=32
# Independent generation of public quantized basis; no donor imports.
COS=tuple(round(1000*math.cos(2*math.pi*i/PERIOD)) for i in range(PERIOD))
REASONS=("accepted","ambiguous","weak_or_distorted","discordant","parity","dark","residual")
PINS={
 "QEC":{"commit":"178077246e615bbada8589d0637ac75157cdc2f0","tree":"b73f8995c08c6589a43fe5540e2dd7115f5c4472","files":{
    "LICENSE":"453a36ac037066d6506ae380d55d3e4a24674f1d",
    "docs/ACOUSTIC_RECEIVER.md":"27e5e41f216945de1110be887f33756b11af8913",
    "docs/ACOUSTIC_NOISE_AND_CANCELLATION.md":"b29d4586e3cf7ec9e5047ad22d44710bb19d3555",
    "src/qec/sonify/ququart_harmonics.py":"a6f97d6074e9f735ac6f73b0c321001b452a066c",
    "src/qec/experiments/acoustic/receiver.py":"e38a3cc69667ef9663d1ca348c57515fe410f049"}},
 "SONIFICATION":{"commit":"2ca65c6540d7051a77ed571b83f5a9df453094ec","tree":"96257d5a3beedfc34615226e6f2127d2fb77d2ac","files":{
    "LICENSE":"52d135112eeb402d23eeabbcd23513d389553ddd","docs/SPARK_002_SPEC.md":"b8649690aa6be2788640c3b1768807cc2be6e9bf"}},
 "SPECTRAL":{"commit":"9287041aebf93b7d33a5bea0a138c7f79024c596","tree":"b75768962d8e32b987bb2f99de8e5177fbb61fdb","files":{
    "LICENSE":"dd98972e9c44df350487fe63f6e9a97c93ef1ab1","QEC/APP/docs/SCIENTIFIC_BOUNDARIES.md":"ed1267af0296960cc500702933351bed05dd5567"}}
}
def require(ok,why):
    if not ok: raise ValueError(why)

def tone(symbol,h):
    return tuple(COS[(h*(n+4*symbol))%16] for n in range(N))

def template(symbol):
    require(type(symbol) is int and 0<=symbol<=3,"symbol")
    return tuple(map(sum,zip(*(tone(symbol,h) for h in range(1,5)))))

def validate_pcm(block):
    require(len(block)==N and all(type(x) is int and -32768<=x<=32767 for x in block),"PCM block")

def project(block):
    validate_pcm(block)
    return tuple(sum(x*COS[(h*n+phase)%16] for n,x in enumerate(block))
                 for h in range(1,5) for phase in (0,4))

REF=tuple(project(template(s)) for s in range(4))
def observe(block):
    v=project(block)
    def dist(s,h):
        return sum(abs(a-b) for a,b in zip(v[2*h-2:2*h],REF[s][2*h-2:2*h]))
    def row(code,c=-1,res=-1): return [code,c,res,*v]
    picks=[]
    for h in (1,3):
        ranked=sorted((dist(s,h),s) for s in range(4))
        if ranked[1][0]-ranked[0][0]<4000000: return row(1)
        if ranked[0][0]>2000000: return row(2)
        picks.append(ranked[0][1])
    c=picks[0]
    if c!=picks[1]: return row(3,c)
    if dist(c,2)>2000000: return row(4,c)
    if dist(c,4)>2000000: return row(5,c)
    energy=sum((a-b)**2 for a,b in zip(block,template(c)))
    return row(6 if energy>720000 else 0,c,energy)

def pcm_hash(samples):
    return hashlib.sha256(struct.pack("<"+"h"*len(samples),*samples)).hexdigest()

def symbols(byte):
    return tuple((byte>>(2*i))&3 for i in range(4))

def assemble(blocks):
    return sum(b[1]<<(2*i) for i,b in enumerate(blocks)) if all(b[0]==0 for b in blocks) else None

def transform(original,kind,seed):
    noisy=list(original); reference=[0]*len(original)
    rng=random.Random(seed)
    if kind in ("bounded","cancelled","wrong_reference"):
        amp=30 if kind=="bounded" else 900
        reference=[rng.randrange(-amp,amp+1) for _ in original]
        noisy=[a+b for a,b in zip(original,reference)]
        if kind=="bounded": reference=[0]*len(original)
        if kind=="wrong_reference": reference=reference[1:]+reference[:1]
    elif kind=="ambiguous":
        noisy[:N]=[0]*N
    elif kind in ("discordant","parity","dark"):
        h={"discordant":3,"parity":2,"dark":4}[kind]
        # Replace one harmonic by a different state or invert the dark reference.
        s=next(s for s in range(4) if tuple(original[:N])==template(s))
        bad=tone((s+1)%4,h) if h!=4 else tuple(-x for x in tone(s,h))
        noisy[:N]=[a-b+c for a,b,c in zip(original[:N],tone(s,h),bad)]
    elif kind=="residual":
        noisy[:N]=[a+500*(-1)**n for n,a in enumerate(original[:N])]
    elif kind=="substitution":
        noisy[:N]=noisy[4:N]+noisy[:4]
    elif kind=="weak":
        noisy[:N]=[x//2 for x in noisy[:N]]
    elif kind!="clean": raise ValueError("unknown channel")
    require(all(-32768<=x<=32767 for x in noisy),"clipping not admitted")
    filtered=[a-b for a,b in zip(noisy,reference)]
    return noisy,reference,filtered

def campaign():
    for byte in range(256):
        yield byte,"clean",byte
        yield byte,"bounded",byte
    for byte in (0,1,42,85,170,255):
        for kind in ("cancelled","wrong_reference","ambiguous","discordant","parity","dark","residual","substitution","weak"):
            yield byte,kind,505+byte
    # Distinct evaluator provenance: imperfect measured syndromes remain measured.
    for p,true,mask,measured in transport.readout_cases():
        yield measured,"clean",100000+p+mask

def run_native(native,blocks):
    data=f"{RATE} {PERIOD} 4 {len(blocks)}\n"+"".join(" ".join(map(str,b))+"\n" for b in blocks)
    p=subprocess.run([str(Path(native).resolve())],input=data,text=True,capture_output=True,check=True,timeout=30)
    return [list(map(int,line.split())) for line in p.stdout.splitlines()]

def native_negatives(native):
    row=" ".join(["0"]*32)+"\n"
    cases=["8000 16 4 1\n"+row,"16000 8 4 1\n"+row,"16000 16 8 1\n"+row,
           "16000 16 3 1\n"+row,"16000 16 4 0\n","16000 16 4 4097\n",
           "16000 16 4 1\n"+row[:-3]+"\n","16000 16 4 1\n"+row+"extra\n",
           "16000 16 4 1\n32768 "+row.split(" ",1)[1],
           "16000 16 4 1\n-0 "+row.split(" ",1)[1]]
    for data in cases:
        r=subprocess.run([str(Path(native).resolve())],input=data,text=True,capture_output=True,timeout=10)
        require(r.returncode!=0 and not r.stdout,"invalid PCM admitted")
    return len(cases)

def report(native=None,decoder=None,donor_root=None,wav_dir=None):
    _,_,_,_,expected=qec.model()
    table=qec.native_table(decoder) if decoder else expected
    require(table==expected,"decoder table drift")
    rows=[]; all_blocks=[]; expected_rows=[]
    cases=list(campaign())
    for i,(byte,kind,seed) in enumerate(cases):
        original=[x for s in symbols(byte) for x in template(s)]
        noisy,reference,filtered=transform(original,kind,seed)
        # Raw receiver sees only each waveform and public calibration.
        observed=[observe(noisy[k:k+N]) for k in range(0,4*N,N)]
        decisions=[observe(filtered[k:k+N]) for k in range(0,4*N,N)]
        all_blocks.extend(noisy[k:k+N] for k in range(0,4*N,N))
        all_blocks.extend(filtered[k:k+N] for k in range(0,4*N,N))
        expected_rows.extend(observed+decisions)
        raw=assemble(observed); candidate=assemble(decisions)
        # Trusted-intake identity is external to receiver; synthetic veto only.
        intake={"schema":"qada505.intake.v1","id":i,"measured_syndrome":byte,
                "readout":"imperfect" if i>=len(cases)-20 and list(transport.readout_cases())[i-(len(cases)-20)][2] else "declared_ideal"}
        status="refused" if candidate is None else "verified" if candidate==byte else "intake_mismatch"
        if kind in ("clean","bounded","cancelled"):
            require(status=="verified","positive case failed")
        if kind in ("ambiguous","discordant","parity","dark","residual","weak"):
            require(status=="refused","negative harmonic case admitted")
        if kind=="substitution":
            require(candidate is not None and candidate!=byte and status=="intake_mismatch","coherent false accept lost")
        if kind=="wrong_reference":
            require(status!="verified","wrong reference admitted")
        entry={"intake":intake,"intake_sha256":transport.sha(intake),"channel":kind,"seed":seed,
               "pcm":{"original":original,"noisy":noisy,"reference":reference,"filtered":filtered},
               "pcm_sha256":{k:pcm_hash(x) for k,x in (("original",original),("noisy",noisy),("reference",reference),("filtered",filtered))},
               "raw_blocks":observed,"filtered_blocks":decisions,"raw_candidate":raw,"candidate":candidate,
               "verified":byte if status=="verified" else None,"status":status,
               "decoder_decision":table.get(candidate) if status=="verified" else None}
        rows.append(entry)
        if wav_dir is not None and i in (0,1,512,513,519):
            for name,data in entry["pcm"].items():
                path=wav_dir/f"{i:04d}-{kind}-{name}.wav"
                with wave.open(str(path),"wb") as w:
                    w.setparams((1,2,RATE,0,"NONE","not compressed"))
                    w.writeframes(struct.pack("<"+"h"*len(data),*data))
    if native:
        actual=[]
        for i in range(0,len(all_blocks),4096):
            actual.extend(run_native(native,all_blocks[i:i+4096]))
        require(actual==expected_rows,"native projection/decision mismatch")
    donors={name:qada500_audit.verify_row(pin,donor_root/name) for name,pin in PINS.items()} if donor_root else None
    result={"schema":"qada505.observer.v1","status":"PASS","sample_rate":RATE,"block_samples":N,"harmonics":[1,2,3,4],
            "native":"PASS" if native else "NOT_RUN","native_blocks":len(all_blocks) if native else 0,
            "native_negative_controls":native_negatives(native) if native else 0,
            "decoder_table":"PASS" if decoder else "NOT_RUN","cases":len(rows),
            "outcomes":dict(Counter(r["status"] for r in rows)),
            "raw_false_accepts":sum(r["raw_candidate"] is not None and r["raw_candidate"]!=r["intake"]["measured_syndrome"] for r in rows),
            "filtered_false_accepts":sum(r["candidate"] is not None and r["candidate"]!=r["intake"]["measured_syndrome"] for r in rows),
            "verified_false_accepts":sum(r["verified"] is not None and r["verified"]!=r["intake"]["measured_syndrome"] for r in rows),
            "donor_objects":donors,"donor_execution":"NOT_RUN","formal_proof":"NOT_RUN","physical_claim":False,"rows":rows}
    return {**result,"sha256":transport.sha(result)}

def verify(receipt,**kwargs):
    require(transport.canonical(receipt)==transport.canonical(report(**kwargs)),"complete replay mismatch")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--native",type=Path,required=True)
    p.add_argument("--decoder",type=Path,required=True)
    p.add_argument("--donor-root",type=Path)
    p.add_argument("--wav-dir",type=Path)
    p.add_argument("--verify",type=Path)
    a=p.parse_args()
    kw=dict(native=a.native,decoder=a.decoder,donor_root=a.donor_root)
    if a.verify:
        require(a.wav_dir is None and a.verify.stat().st_size<=32*1024*1024,"invalid replay request")
        def unique(pairs):
            result={}
            for k,v in pairs:
                require(k not in result,"duplicate key")
                result[k]=v
            return result
        verify(json.loads(a.verify.read_text(),object_pairs_hook=unique),**kw)
        print("PASS: complete PCM and observation replay")
    else:
        if a.wav_dir: a.wav_dir.mkdir(parents=True,exist_ok=True)
        print(json.dumps(report(**kw,wav_dir=a.wav_dir),sort_keys=True,indent=2,allow_nan=False))
if __name__=="__main__": main()
