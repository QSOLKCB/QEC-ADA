"""Regression gates for static excavation and independent FER baseline."""
import hashlib
import importlib.util
import math
from fractions import Fraction
from pathlib import Path
import tempfile
import subprocess
import unittest

ROOT=Path(__file__).resolve().parents[1]
def load(name):
    spec=importlib.util.spec_from_file_location(name,ROOT/"scripts"/(name+".py"))
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod
fer=load("qada500_fer")
audit=load("qada500_audit")

class FerTests(unittest.TestCase):
    def test_census(self):
        rows=fer.census()
        self.assertEqual(rows,((1,0,0),(75,0,0),(0,1800,450),(300,23400,10050),(5175,178200,69750),(13905,533880,211590)))
        self.assertEqual(sum(map(sum,rows)),1048576)
        self.assertEqual(tuple(map(sum,zip(*rows))),(19456,737280,291840))
        for w,row in enumerate(rows):
            self.assertEqual(sum(row),math.comb(5,w)*15**w)
    def test_all_single_site_errors(self):
        states=fer.model()
        for i in range(5):
            lane=(0,1<<i,1<<(i+5),(1<<i)|(1<<(i+5)))
            for a in lane:
                for b in lane:
                    self.assertEqual(fer.classify(states[a],states[b]),0)
    def test_probability(self):
        self.assertEqual(fer.probability('1e-3'),Fraction(1,1000))
        self.assertEqual(fer.exact(Fraction(0)),(1,0,0))
        self.assertEqual(sum(fer.exact(Fraction(1,10))),1)
        self.assertEqual(sum(fer.exact(Fraction(1))[1:]),Fraction(745470,759375))
        for value in ("-1","1.01","NaN","1/0","0.0000000000001","1e999999999","1e-99"):
            with self.assertRaises((ValueError,ZeroDivisionError)):
                fer.probability(value)
    def test_monte_carlo_replay(self):
        p=Fraction(1,10)
        a=fer.report([p],1000,500)["rates"][0]
        b=fer.report([Fraction(0),p],1000,500)["rates"][1]
        self.assertEqual(a,b)
        self.assertEqual(sum(a["monte_carlo"]["counts"].values()),1000)
        self.assertEqual(fer.monte_carlo(Fraction(0),100,500)["counts"]["corrected"],100)
        with self.assertRaises(ValueError):
            fer.monte_carlo(p,0,500)

class AuditTests(unittest.TestCase):
    def test_catalogue_archive(self):
        self.assertEqual(len(audit.catalogue()),21)
        self.assertEqual(audit.archive()["counts_records"],1)
    def test_git_objects(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo=Path(tmp)
            def git(*args):
                return subprocess.check_output(["git","-C",tmp,*args]).decode().strip()
            git("init","-q")
            (repo/"LICENSE").write_text("fixture\n")
            git("add","LICENSE")
            git("-c","user.name=fixture","-c","user.email=fixture@example.invalid","commit","-qm","fixture")
            commit=git("rev-parse","HEAD")
            tree=git("rev-parse","HEAD^{tree}")
            sha=git("rev-parse","HEAD:LICENSE")
            row={"commit":commit,"tree":tree,"files":{"LICENSE":sha}}
            self.assertEqual(audit.verify_row(row,repo)["LICENSE"]["sha256"],hashlib.sha256(b"fixture\n").hexdigest())
            with self.assertRaises(ValueError):
                audit.verify_row({**row,"tree":"0"*40},repo)
            with self.assertRaises(ValueError):
                audit.verify_row({**row,"files":{"LICENSE":"0"*40}},repo)

if __name__=="__main__":
    unittest.main()
