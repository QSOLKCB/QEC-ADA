import random
import struct
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import qada509_release as v

class PackedReleaseTests(unittest.TestCase):
    def test_word_oracle(self):
        rng=random.Random(509)
        pairs=[(0,0),(2**64-1,2**64-1)]+[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(128)]
        raw=b"".join(struct.pack("<QQ",a,b) for a,b in pairs)
        self.assertEqual(list(struct.iter_unpack("<QQ",v.word_reference(raw))),[v.word_pair(a,b) for a,b in pairs])
        self.assertEqual(v.word_reference(b""),b"")
    def test_timing_summary(self):
        rows=[]
        for mode,n in (("scalar",100),("packed",80)):
            for i in range(6):
                rows.append(dict(mode=mode,setup_ns=n,kernel_ns=n,write_ns=n,wall_ns=n,rss_kib=10))
        r=v.summarize(rows)
        self.assertAlmostEqual(r["kernel_ns_elapsed_reduction_percent"],20)
        self.assertAlmostEqual(r["kernel_ns_throughput_ratio"],1.25)
        self.assertEqual(r["scalar"]["kernel_ns"]["p95"],100)
    def test_timing_rehashed_summary(self):
        import copy
        sem={"sha256":"x","cases":[{"case":name,"records":10,"output_sha256":"y"}
             for name in ("syndrome-full","syndrome-large","word-large")]}
        def row(mode):
            return dict(mode=mode,setup_ns=10,kernel_ns=20,write_ns=5,wall_ns=40,rss_kib=100,output_sha256="y")
        trials=[{"pair":p,**row(m)} for p in range(2) for m in (v.MODES if p%2==0 else v.MODES[::-1])]
        perf={"schema":"qada509.performance.v1","semantic_sha256":"x","speed_gate":"NONE","ternary_claim":"NOT_EVALUATED","simd":"NOT_RUN","repeats":2,
              "cases":[{"case":r["case"],"records":10,"warmup":[row(m) for m in v.MODES],
                       "trials":copy.deepcopy(trials),"summary":v.summarize(trials)} for r in sem["cases"]]}
        v.validate_performance(perf,sem)
        perf["cases"][0]["summary"]["kernel_ns_throughput_ratio"]=99
        with self.assertRaises(ValueError):v.validate_performance(perf,sem)
    def test_tail_inventory(self):
        self.assertEqual(v.TAILS,(0,1,31,32,33,1023,1024,1025))
        self.assertEqual(v.MAX,2**21+17)
    def test_archive(self):
        self.assertEqual(v.audit.archive()["missing_counts"],12)
