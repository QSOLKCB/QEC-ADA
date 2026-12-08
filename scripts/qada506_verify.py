"""Exact finite observation fibres, conditional recovery and counterexamples."""
import argparse
from collections import Counter, defaultdict
from functools import lru_cache
import hashlib
import itertools
import json
from pathlib import Path
import subprocess
import qada500_audit
import qada502_verify as qec
import qada505_verify as acoustic
import qada504_verify as seal

MASKS=(0,15,85,170,240,255)
DOMAINS=("unrestricted","radius_one","radius_one_cosets","shifted_radius_one","refused_singleton")
STATUS=("empty","ambiguous_coset","incomplete_observation","baseline_refused","baseline_incompatible","conditionally_eligible")
PINS={
 "UFT-ID-3.0":{"commit":"b7f51590985e60920c8b09fc9238b8aec6cfa3bc","tree":"966bdf47596832f792e77d619b33222f4cf60c8d","files":{
    "LICENSE":"fbf3c76b9815faca9dd7a7846e6de532d3c2f155",
    "theory/DEFINITIONS.md":"e9a83d3a1c7f577ba2adebe8fc969a61daa97209",
    "theory/FINITE_RESULTS.md":"d688ed12b6b60714ae2a56d832b1a1edf392d551",
    "theory/OBSERVATION_CALCULUS.md":"8bf8fb39c3b7b6d08fdab24261efa455b2ee3b4a",
    "theory/RECOVERY_SPECIALIZATIONS.md":"debbfdb1f3af0868d33983dce5715b7990434e1a",
    "theory/INFORMATION_COMPARABILITY.md":"5f6d7b789dc99c5a325e04b268d43dbdec916b14",
    "theory/LEAN_OBSERVATION_FOUNDATION.md":"06a9b6ed8914c5fae797cf65b990426fd9697292"}},
 "HERESY-SOFA":{"commit":"13d0b4330e949d3c8841607d3f2eb250cf7f6dea","tree":"f215a3591b3875c34c9dfa0742612e1acd782a2f","files":{
    "LICENSE":"d0a1fa1482eea82e19510e7920cbe3a03e41f691",
    "challenges/FUNCTIONAL-GRAPH-001/README.md":"86ca8304f62775fb0206915821e824e668b37532"}}}

def require(ok,why):
    if not ok: raise ValueError(why)

@lru_cache(maxsize=1)
def universe():
    words,synd,span,reps,table=qec.model()
    # Independent quotient construction: use minimum actual stabilizer translate,
    # not the native logical parity signature.
    quotient=tuple(min(e^g for g in span) for e in range(1024))
    classes=defaultdict(set)
    for e,c in enumerate(quotient): classes[c].add(e)
    require(len(classes)==64 and all(len(x)==16 for x in classes.values()),"lane quotient")
    # Check the native class-coordinate formula is a bijection on these cosets.
    coords=defaultdict(set)
    for e,w in enumerate(words):
        coords[quotient[e]].add((synd[e],sum(c in "XY" for c in w)%2,sum(c in "YZ" for c in w)%2))
    require(all(len(x)==1 for x in coords.values()) and len({next(iter(x)) for x in coords.values()})==64,"class coordinate bijection")
    # Syndrome is linear in the binary packed representation: verify each lane
    # against the basis expansion, and hence both lanes in the direct product.
    for e in range(1024):
        s=0
        for bit in range(10):
            if e>>bit&1: s^=synd[1<<bit]
        require(s==synd[e],"nonlinear syndrome")
    masks=tuple(map(qec.support,words))
    groups=[defaultdict(list) for _ in DOMAINS]
    # All 1,048,576 states, actual quotient classes, full and restricted domains.
    eligible={(quotient[c&1023],quotient[c>>10]) for c in table.values()}
    for b in range(1024):
        for a in range(1024):
            e=a+1024*b
            s=synd[a]+16*synd[b]
            c=(quotient[a],quotient[b])
            groups[0][(s,c)].append(e)
            if (masks[a]|masks[b]).bit_count()<=1: groups[1][(s,c)].append(e)
            if c in eligible: groups[2][(s,c)].append(e)
            if (masks[a^31]|masks[b]).bit_count()<=1: groups[3][(s,c)].append(e)
            if e==1026: groups[4][(s,c)].append(e)
    require([sum(map(len,g.values())) for g in groups]==[1048576,76,19456,76,1],"domain size")
    require(len(groups[0])==4096 and len(groups[1])==len(groups[2])==len(groups[3])==76 and len(groups[4])==1,"quotient size")
    # Immutable compressed independent classes: count and least representative.
    compact=tuple(tuple((s,c,len(es),min(es)) for (s,c),es in sorted(g.items())) for g in groups)
    return compact,table,quotient,synd,span

def inspect(domain,mask,value):
    require(type(domain) is int and 0<=domain<len(DOMAINS) and type(mask) is int and 0<=mask<=255
            and type(value) is int and 0<=value<=255 and value&~mask==0,"observation bounds")
    groups,table,quotient,_,_=universe()
    subset=[(s,c,n,e) for s,c,n,e in groups[domain] if s&mask==value]
    if not subset: return (0,0,-1,0)
    n=sum(x[2] for x in subset); k=len(subset); e=min(x[3] for x in subset)
    if k!=1: status=1
    elif mask!=255: status=2
    elif value not in table: status=3
    else:
        correction=table[value]
        status=5 if subset[0][1]==(quotient[correction&1023],quotient[correction>>10]) else 4
    return n,k,e,status

def intersect(domain,m1,v1,m2,v2):
    # Validate both observations before considering contradiction.
    inspect(domain,m1,v1); inspect(domain,m2,v2)
    if (v1^v2)&m1&m2: return (0,0,-1,0)
    return inspect(domain,m1|m2,v1|v2)

def run(native,*args,check=True):
    return subprocess.run([str(Path(native).resolve()),*map(str,args)],capture_output=True,text=True,timeout=30,check=check)

def census_rows():
    for d,m in itertools.product(range(len(DOMAINS)),MASKS):
        for v in range(256):
            if not v&~m: yield (d,m,v,*inspect(d,m,v))

def collision_count(sizes):
    return sum(n*(n-1)//2 for n in sizes)

def information_rows(rows):
    out=[]
    for d,m in itertools.product(range(len(DOMAINS)),MASKS):
        r=[x for x in rows if x[:2]==(d,m)]
        sizes=[x[3] for x in r if x[3]]
        n=sum(sizes)
        require(n>0,"empty domain")
        # Exact empirical distribution as integer masses. No float entropy
        # needed: entropy is the expression log2(n)-sum c*log2(c)/n.
        histogram=dict(sorted(Counter(sizes).items()))
        out.append({"domain":DOMAINS[d],"mask":m,"states":n,"image":len(sizes),
                    "collision_pairs":collision_count(sizes),"fibre_size_histogram":{str(k):v for k,v in histogram.items()},
                    "unique_state_fibres":sum(x[3]==1 for x in r),
                    "unique_coset_fibres":sum(x[4]==1 for x in r),
                    "eligible_fibres":sum(x[6]==5 for x in r),
                    "information_spec":{"source":DOMAINS[d],"functional":"Shannon entropy of observed uniform-state distribution",
                       "observation":f"binary-syndrome-mask-{m}","unit":"bit","normalization":"uniform over declared domain",
                       "conditioning":"none","scope":"finite packed-ququart labels"},
                    "entropy_expression":{"log2_total":n,"weighted_log2_terms":[[size,size*count] for size,count in histogram.items()],
                                          "denominator":n}})
    return out

def harmonic_witnesses(native=None):
    # State + nuisance phase shift: same actual waveform under different latent states.
    fibres=defaultdict(list)
    for state,shift in itertools.product(range(4),repeat=2):
        original=acoustic.template(state)
        moved=original[4*shift:]+original[:4*shift]
        decision=acoustic.observe(moved)
        require(decision[0]==0,"valid phase shift not admitted by raw receiver")
        fibres[tuple(moved)].append([state,shift])
    require(len(fibres)==4 and all(len(v)==4 for v in fibres.values()),"harmonic fibre")
    if native:
        blocks=list(fibres)
        require(acoustic.run_native(native,blocks)==[acoustic.observe(b) for b in blocks],"native harmonic fibre parity")
    rows=[]
    for waveform,pairs in sorted(fibres.items(),key=lambda x:acoustic.observe(x[0])[1]):
        candidate=acoustic.observe(waveform)[1]
        require({p[0] for p in pairs}==set(range(4)),"hidden state not ambiguous")
        rows.append({"candidate":candidate,"waveform_sha256":acoustic.pcm_hash(waveform),"latent_pairs":pairs,
                     "without_trusted_intake":"refuse_original_state_reconstruction",
                     "with_trusted_intake":[{"declared_state":s,"candidate_matches":s==candidate} for s in range(4)]})
    prior=acoustic.report()
    substitutions=[{"id":r["intake"]["id"],"original":r["intake"]["measured_syndrome"],"candidate":r["candidate"],
                    "status":r["status"],"waveform_sha256":r["pcm_sha256"]["filtered"]}
                   for r in prior["rows"] if r["channel"]=="substitution"]
    require(len(substitutions)==6 and all(r["status"]=="intake_mismatch" for r in substitutions),"predecessor veto")
    return {"fibres":rows,"latent_states":16,"collision_pairs":24,"predecessor_substitutions":substitutions}

def finite_witnesses():
    # Exact uniform-support entropy witnesses (no approximate log comparisons).
    def masses(p,m):
        out=Counter()
        for i,x in enumerate(p): out[m[i]]+=x
        return sorted(x for x in out.values() if x)
    before=(1,1,0,0); after=(1,0,1,0)
    a=(0,0,1,1); b=(0,1,0,1)
    require(masses(before,a)==[2] and masses(after,a)==[1,1],"coarse plus")
    require(masses(before,b)==[1,1] and masses(after,b)==[2],"coarse minus")
    # Enumerate all 4^4 maps, every support subset and deterministic image:
    # uniform support counts provide exact Hartley entropy comparisons.
    cases=0
    for f in itertools.product(range(4),repeat=4):
        for mask in range(1,16):
            support=[i for i in range(4) if mask>>i&1]
            require(len({f[i] for i in support})<=len(support),"Hartley data processing")
            cases+=1
    # Every nonempty admissible subset; nearest Hamming selector (fixed least tie).
    # Score is not a hard constraint. Verify admissibility/idempotence and rank.
    recovery=[]
    for mask in range(1,16):
        allowed=[x for x in range(4) if mask>>x&1]
        choose=lambda x:min(allowed,key=lambda y:((x^y).bit_count(),y))
        for x in range(4):
            y=choose(x)
            require(y in allowed and choose(y)==y and (x in allowed)==(x==y),"selector invariant")
            rho=int(x not in allowed)
            require(x==y or int(y not in allowed)<rho,"rank descent")
            recovery.append([mask,x,y,rho,int(y not in allowed)])
    return {"shannon_signs":[{"map":"stochastic mixing","before_bits":0,"after_bits":1,"delta":1},
                              {"map":"permutation","before_bits":1,"after_bits":1,"delta":0},
                              {"map":"deterministic merge","before_bits":1,"after_bits":0,"delta":-1}],
            "same_fine_permutation":{"before":before,"after":after,"mass_denominator":2,
              "partition_a":a,"partition_b":b,"delta_a_bits":1,"delta_b_bits":-1,"fine_delta_bits":0},
            "hartley_support_checks":cases,"selector_checks":recovery,
            "admissibility_not_information_decrease":{"allowed":[0,3],"proposal":1,"recovery":0,
              "functional":[2,0,1,3],"delta":2},
            "proposal_recovery_split":{"functional_values":[3,0,2],"proposal":-3,"recovery":2,"total":-1}}

def report(native=None,decoder=None,harmonic=None,donor_root=None):
    groups,table,_,_,span=universe()
    if decoder: require(qec.native_table(decoder)==table,"baseline table drift")
    rows=list(census_rows())
    expected="".join(" ".join(map(str,r))+"\n" for r in rows)
    # Kernel cardinality and quotient: rank 8, dimension 12, stabilizer rank 8.
    require(inspect(0,255,0)[:2]==(4096,16),"full syndrome kernel")
    require(len(span)**2==256,"stabilizer size")
    require(all(inspect(0,255,s)[:2]==(4096,16) for s in range(256)),"affine fibre size")
    require(sum(r[-1]==5 for r in rows if r[0]==0)==0,"unrestricted unsafe eligibility")
    require(sum(r[-1]==5 for r in rows if r[0]==1)==76,"radius one eligibility")
    require(sum(r[-1]==5 for r in rows if r[0]==2)==76,"coset eligibility")
    require(sum(r[-1]==4 for r in rows if r[0]==3)==76,"incompatible baseline witness")
    require(sum(r[-1]==3 for r in rows if r[0]==4)==1,"refused baseline witness")
    require(not any(r[-1]==5 for r in rows if r[0]>=3),"negative domain promoted")
    intersections=[]
    for d in range(len(DOMAINS)):
        for m1,v1,m2,v2 in [(15,0,240,0),(15,1,15,2),(85,0,170,0),(255,0,255,1),
                              (15,1,240,16),(0,0,255,0)]:
            result=intersect(d,m1,v1,m2,v2)
            if native:
                require(run(native,"intersect",d,m1,v1,m2,v2).stdout==" ".join(map(str,result))+"\n","native intersection")
            intersections.append([d,m1,v1,m2,v2,*result])
    negatives=0
    if native:
        require(run(native,"audit").stdout==expected,"native fibre transcript mismatch")
        for args in [("query",5,255,0),("query",0,256,0),("query",0,0,1),("query",0,255,-1),
                     ("query",0,255,"00"),("intersect",0,0,1,255,0),("query",0,255),("unknown",)]:
            r=run(native,*args,check=False)
            require(r.returncode!=0 and not r.stdout,"invalid observation admitted")
            negatives+=1
    donors={n:qada500_audit.verify_row(p,donor_root/n) for n,p in PINS.items()} if donor_root else None
    result={"schema":"qada506.information.v1","status":"PASS","patterns":1048576,"syndrome_rank":8,
            "linear_kernel_dimension":12,"linear_kernel_size":4096,"stabilizer_size":256,"logical_classes_per_syndrome":16,
            "native":"PASS" if native else "NOT_RUN","native_rows":len(rows) if native else 0,
            "native_negative_controls":negatives,"decoder_table":"PASS" if decoder else "NOT_RUN",
            "harmonic_native":"PASS" if harmonic else "NOT_RUN","fibre_rows":rows,
            "fibre_sha256":hashlib.sha256(expected.encode()).hexdigest(),"information":information_rows(rows),
            "intersection_rows":intersections,"harmonic":harmonic_witnesses(harmonic),
            "finite_witnesses":finite_witnesses(),"donor_objects":donors,"donor_execution":"NOT_RUN",
            "formal_proof":"NOT_RUN","correction_authority":"NONE; conditional diagnostic only","physical_claim":False}
    return {**result,"sha256":seal.sha(result)}

def verify(receipt,**kw):
    require(seal.canonical(receipt)==seal.canonical(report(**kw)),"complete information replay mismatch")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--native",type=Path,required=True)
    p.add_argument("--decoder",type=Path,required=True)
    p.add_argument("--harmonic",type=Path,required=True)
    p.add_argument("--donor-root",type=Path)
    p.add_argument("--verify",type=Path)
    a=p.parse_args()
    kw=dict(native=a.native,decoder=a.decoder,harmonic=a.harmonic,donor_root=a.donor_root)
    if a.verify:
        require(a.verify.stat().st_size<=8*1024*1024,"receipt bound")
        def unique(pairs):
            r={}
            for k,v in pairs:
                require(k not in r,"duplicate receipt key")
                r[k]=v
            return r
        verify(json.loads(a.verify.read_text(),object_pairs_hook=unique),**kw)
        print("PASS: complete information replay")
    else:
        print(json.dumps(report(**kw),sort_keys=True,indent=2,allow_nan=False))
if __name__=="__main__": main()
