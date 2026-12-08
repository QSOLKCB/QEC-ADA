import copy
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import qada505_verify as v

class ObserverTests(unittest.TestCase):
    def test_symbols(self):
        for s in range(4):
            self.assertEqual(v.observe(v.template(s))[:3],[0,s,0])
        for b in range(256):
            self.assertEqual(v.assemble([v.observe(v.template(s)) for s in v.symbols(b)]),b)
    def test_projection(self):
        self.assertEqual(v.COS,(1000,924,707,383,0,-383,-707,-924,-1000,-924,-707,-383,0,383,707,924))
        with self.assertRaises(ValueError): v.observe([0]*31)
        with self.assertRaises(ValueError): v.observe([True]*32)
    def test_faults(self):
        original=list(v.template(0))*4
        for name,code in (("ambiguous",1),("discordant",3),("parity",4),("dark",5),("residual",6),("weak",2)):
            _,_,f=v.transform(original,name,505)
            self.assertEqual(v.observe(f[:32])[0],code)
    def test_replay_and_forgery(self):
        r=v.report()
        self.assertEqual(r["cases"],586)
        self.assertEqual(r["filtered_false_accepts"],6)
        self.assertEqual(r["verified_false_accepts"],0)
        forged=copy.deepcopy(r)
        forged["rows"][0]["verified"]=1
        forged["sha256"]=v.transport.sha({k:x for k,x in forged.items() if k!="sha256"})
        with self.assertRaises(ValueError): v.verify(forged)
