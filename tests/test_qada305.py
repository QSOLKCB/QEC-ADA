# SPDX-License-Identifier: MPL-2.0
from decimal import Decimal as D, localcontext
from fractions import Fraction as F
import json
import math
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import qada305_newton as lab


class NewtonTests(unittest.TestCase):
    def test_waveform_and_jacobian_independent_oracle(self):
        with localcontext(lab.CONTEXT):
            for f in (D(".4"),D("1.17"),D("2.4")):
                for d in (D(0),D(".13"),D(".32")):
                    for t,(v,jf,jd) in enumerate(lab.waveform(f,d,D(1))):
                        decay=math.exp(-t*float(d))
                        angle=t*float(f)
                        self.assertAlmostEqual(float(v),decay*math.cos(angle),places=12)
                        self.assertAlmostEqual(float(jf),-t*decay*math.sin(angle),places=11)
                        self.assertAlmostEqual(float(jd),-t*decay*math.cos(angle),places=11)
            y=lab.case_for("noisy",0)["samples"]
            f,d=D("1.17"),D(".13")
            _,_,_,g,h,_=lab.normal_equations(y,D(1),f,d)
            eps=D("1e-6")
            for grad,plus,minus in ((g,(f+eps,d),(f-eps,d)),
                                    (h,(f,d+eps),(f,d-eps))):
                numerical=(lab.reference_objective(y,D(1),*plus)
                           -lab.reference_objective(y,D(1),*minus))/(2*eps)
                self.assertLess(abs(numerical-2*grad/lab.N),D("1e-8"))

    def test_clean_recovery_and_monotone_trace(self):
        with localcontext(lab.CONTEXT):
            f,d=D("1.17"),D(".13")
            samples=[v for v,_,_ in lab.waveform(f,d,D(1))]
            solution=lab.solve(samples,D(1))
            result=solution["methods"]["gauss_newton"]
            self.assertEqual(result["status"],"CONVERGED")
            self.assertLess(abs(result["estimate"][0]-f),D("1e-6"))
            self.assertLess(abs(result["estimate"][1]-d),D("1e-6"))
            self.assertLess(result["objective"],solution["methods"]["grid"]["objective"])
            self.assertTrue(result["trace"])
            for step in result["trace"]:
                self.assertLess(step["after"],step["before"])
                self.assertLess(step["backtracks"],lab.MAX_BACKTRACK)
                self.assertEqual(lab.objective(samples,D(1),*step["to"]),step["after"])

    def test_singular_and_invalid_input(self):
        solution=lab.solve([D(0)]*lab.N,D(0))
        for result in solution["methods"].values():
            self.assertEqual(result["status"],"SINGULAR")
            self.assertEqual(result["authority"],"NONE")
        for bad in ([D(0)]*15,[D("NaN")]*16,[D("Infinity")]*16,[D(5)]*16,[0]*16):
            with self.assertRaises(ValueError):
                lab.solve(bad,D(1))
        with self.assertRaises(ValueError):
            lab.solve([D(0)]*16,D(2))

    def test_grid_minimum_and_candidate_band_independent(self):
        with localcontext(lab.CONTEXT):
            case=lab.case_for("noisy",2)
            y,amp=case["samples"],case["amplitude"]
            solution=lab.solve(y,amp)
            def oracle(f,d):
                return math.fsum((float(v)-float(amp)*math.exp(-t*float(d))
                                  *math.cos(t*float(f)))**2
                                 for t,v in enumerate(y))/16
            coarse=min((oracle(D(".4")+D(".4")*i,D(".08")*j),i,j)
                       for i in range(6) for j in range(5))
            self.assertEqual(solution["initial"],
                             (D(".4")+D(".4")*coarse[1],D(".08")*coarse[2]))
            lo,hi=solution["band"]
            candidates=[(lo+D(".05")*i,D(".02")*j)
                        for i in range(int((hi-lo)/D(".05"))+1) for j in range(17)]
            best=min(candidates,key=lambda pair:(oracle(*pair),*pair))
            self.assertEqual(solution["methods"]["grid"]["estimate"],[best[0],best[1]])
            self.assertEqual(solution["methods"]["grid"]["objective_evaluations"],len(candidates)+2)

    def test_bound_and_wrong_basin_controls(self):
        with localcontext(lab.CONTEXT):
            case=lab.case_for("clean",0)
            y=case["samples"]
            # Intentionally force a wrong band, independently of selector.
            truth=case["truth"][0]
            band=(D("2.2"),D("2.4")) if truth<D("1.3") else (D(".4"),D(".6"))
            solution={"band":band,"methods":{"gauss_newton":
                      lab.gauss_newton(y,D(1),band,(band[0],D(".16")))}}
            result=lab.assess(case,solution)["methods"]["gauss_newton"]
            self.assertTrue(result["truth_outside_band"])
            self.assertTrue(result["wrong_basin"])
            self.assertLessEqual(result["iterations"],lab.MAX_ITER)
            self.assertTrue(band[0]<=result["estimate"][0]<=band[1])
            self.assertTrue(lab.DMIN<=result["estimate"][1]<=lab.DMAX)

    def test_full_cohort_and_independent_summary(self):
        report,timing=lab.analyze()
        self.assertEqual(report["hypothesis_status"],"EXPERIMENTAL")
        self.assertEqual(len(report["rows"]),36)
        self.assertEqual(len({r["case"]["id"] for r in report["rows"]}),36)
        self.assertEqual(set(timing),{"selection","grid","gauss_newton"})
        for method in lab.METHODS:
            for lane,summary in report["summary"][method].items():
                rows=[r for r in report["rows"] if lane=="all" or r["case"]["lane"]==lane]
                predictions=[r["solution"]["methods"][method] for r in rows]
                identifiable=[p for row,p in zip(rows,predictions)
                              if row["case"]["truth"] is not None]
                self.assertEqual(summary["identifiable_cases"],len(identifiable))
                for field in ("frequency_error","damping_error"):
                    total=summary[field+"_sum"]
                    if not identifiable:
                        self.assertIsNone(total)
                    else:
                        self.assertIsInstance(total,str)
                        # Per-case values and totals are rounded separately.
                        expected=sum((D(p[field]) for p in identifiable),D(0))
                        self.assertLessEqual(abs(D(total)-expected),
                                             D("1e-12")*(len(identifiable)+1)/2)
                self.assertEqual(summary["cases"],len(rows))
                for key in ("objective_evaluations","production_objective_evaluations",
                            "reference_objective_evaluations"):
                    self.assertEqual(summary[key],sum(p[key] for p in predictions))
                self.assertEqual(summary["reference_objective_evaluations"],len(rows))
                for p in predictions:
                    self.assertEqual(p["objective_evaluations"],
                                     p["production_objective_evaluations"]+1)
                self.assertEqual(summary["abstained"],sum(p["abstained"] for p in predictions))
                self.assertEqual(summary["wrong_basin"],sum(p["wrong_basin"] is True for p in predictions))
                for status,count in summary["statuses"].items():
                    self.assertEqual(count,sum(p["status"]==status for p in predictions))
                for row,p in zip(rows,predictions):
                    self.assertEqual(p["authority"],"NONE")
                    if row["case"]["truth"] is None:
                        self.assertIsNone(p["frequency_error"])
                        self.assertIsNone(p["damping_error"])
                    if row["case"]["lane"]=="zero_amplitude":
                        self.assertEqual(p["status"],"SINGULAR")

    def test_receipt_replay_and_rehashed_tamper(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"receipt.json"
            digest=lab.create(path)
            raw=path.read_bytes()
            self.assertEqual(lab.verify(path),digest)
            with self.assertRaises(FileExistsError):
                lab.create(path)
            self.assertEqual(path.read_bytes(),raw)
            record=json.loads(raw)
            self.assertEqual(record["provenance"]["commit"],lab.git_id("HEAD"))
            for method in lab.METHODS:
                for lane in ("zero_amplitude","off_model"):
                    summary=record["result"]["summary"][method][lane]
                    self.assertEqual(summary["identifiable_cases"],0)
                    self.assertIsNone(summary["frequency_error_sum"])
                    self.assertIsNone(summary["damping_error_sum"])
            record["result"]["summary"]["grid"]["all"]["cases"]=0
            record["result_sha256"]=lab.sha(lab.canonical(record["result"]))
            path.write_bytes(lab.canonical(record))
            with self.assertRaisesRegex(ValueError,"semantic replay"):
                lab.verify(path)

    def test_direct_solver_bounds_and_context(self):
        samples=[D(0)]*16
        for band in ((D(".3"),D("1")), (D("2"),D("1")),
                     (D(".4"),D("2.5")), (D("NaN"),D("1")),
                     (D(".4"),), None, (0,D(1))):
            with self.subTest(band=band):
                for amp in (D(0),D(1)):
                    with self.assertRaises(ValueError):
                        lab.grid(samples,amp,band)
                    with self.assertRaises(ValueError):
                        lab.gauss_newton(samples,amp,band,(D(1),D(0)))
        band=(D(".8"),D("1.2"))
        for initial in ((D(".7"),D(0)),(D("1.3"),D(0)),(D(1),D("-.01")),
                        (D(1),D(".33")),(D(1),D("NaN")),(D(1),),None):
            with self.assertRaises(ValueError):
                lab.gauss_newton(samples,D(1),band,initial)
        expected=lab.grid(samples,D(1),band)
        with localcontext() as context:
            context.prec=6
            self.assertEqual(lab.grid(samples,D(1),band),expected)

    def test_objective_count_includes_independent_endpoint(self):
        samples=[D(0)]*16
        band=(D(".8"),D("1.2"))
        for method in ("grid","gauss_newton"):
            with (
                patch.object(lab,"objective",wraps=lab.objective) as production,
                patch.object(lab,"normal_equations",wraps=lab.normal_equations) as normal,
                patch.object(lab,"reference_objective",wraps=lab.reference_objective) as reference,
            ):
                result=(lab.grid(samples,D(1),band) if method=="grid" else
                        lab.gauss_newton(samples,D(1),band,(D(1),D(".16"))))
                self.assertEqual(result["production_objective_evaluations"],
                                 production.call_count+normal.call_count)
                self.assertEqual(result["reference_objective_evaluations"],reference.call_count)
                self.assertEqual(result["objective_evaluations"],
                                 production.call_count+normal.call_count+reference.call_count)

    def test_publication_refuses_writable_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory=Path(tmp)
            directory.chmod(0o770)
            try:
                with self.assertRaisesRegex(ValueError,"owner-controlled"):
                    lab.publish(directory/"receipt.json",b"intended",None)
                self.assertEqual(list(directory.iterdir()),[])
            finally:
                directory.chmod(0o700)

    def test_publication_uses_open_inode_not_replacement(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"receipt.json"
            real_link=os.link
            saved=[]
            def replace_then_link(src,dst,**kwargs):
                temporary=next(Path(tmp).glob(".qada301-*"))
                original=Path(tmp)/"original-inode"
                temporary.rename(original)
                temporary.write_bytes(b"replacement")
                saved.append(original)
                return real_link(src,dst,**kwargs)
            with (
                patch.object(lab,"require_snapshot"),
                patch.object(lab.os,"link",side_effect=replace_then_link),
            ):
                self.assertEqual(lab.publish(path,b"intended",None),lab.sha(b"intended"))
            self.assertEqual(path.read_bytes(),b"intended")
            self.assertEqual(path.stat().st_ino,saved[0].stat().st_ino)

    def test_publication_detects_renamed_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            original=Path(tmp)/"target"
            original.mkdir(mode=0o700)
            moved=Path(tmp)/"moved"
            real_link=os.link
            def rename_then_link(src,dst,**kwargs):
                original.rename(moved)
                original.mkdir(mode=0o700)
                return real_link(src,dst,**kwargs)
            with (
                patch.object(lab,"require_snapshot"),
                patch.object(lab.os,"link",side_effect=rename_then_link),
            ):
                with self.assertRaisesRegex(ValueError,"receipt published.*requested path"):
                    lab.publish(original/"receipt.json",b"intended",None)
            self.assertFalse((original/"receipt.json").exists())
            self.assertEqual((moved/"receipt.json").read_bytes(),b"intended")

    def test_analytic_bound_constants(self):
        # Exact rational checks of the domain-wide Taylor tail estimates,
        # including the pi constant used for independent angle reduction.
        for x,n,limit in ((F(12,5),72,F(4,10**77)),
                          (F(12,5),73,F(2,10**78)),
                          (F(8,25),36,F(5,10**60)),
                          (F(22,7),90,F(4,10**94))):
            self.assertLess(x**n/math.factorial(n),limit)

        def atan_bounds(q,n):
            partial=sum((F((-1)**k,(2*k+1)*q**(2*k+1))
                         for k in range(n)),F(0))
            next_term=F((-1)**n,(2*n+1)*q**(2*n+1))
            return min(partial,partial+next_term),max(partial,partial+next_term)

        lo5,hi5=atan_bounds(5,64)
        lo239,hi239=atan_bounds(239,24)
        lo,hi=16*lo5-4*hi239,16*hi5-4*lo239
        self.assertLess(max(abs(F(lab.PI)-lo),abs(F(lab.PI)-hi)),F(1,10**72))
        # Bound exp(x) above by a positive series plus a geometric tail.
        for x,limit in ((F(12,5),12),(F(22,7),24)):
            partial=sum((x**k/math.factorial(k) for k in range(32)),F(0))
            tail=(x**32/math.factorial(32))/(1-x/33)
            self.assertLess(partial+tail,limit)
        component=(2**15-1)*F(1,10**30)
        self.assertLess(15*component+F(1,10**36),F(lab.PRODUCTION_ERROR_BOUND))
        self.assertLess(11*component+F(1,10**33),F(lab.PRODUCTION_ERROR_BOUND))

    def test_publication_checks_inode_after_cleanup(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"receipt.json"
            real_unlink=os.unlink
            def replace_after_cleanup(name,*args,**kwargs):
                real_unlink(name,*args,**kwargs)
                path.rename(path.with_name("original"))
                path.write_bytes(b"replacement")
            with (
                patch.object(lab,"require_snapshot"),
                patch.object(lab.os,"unlink",side_effect=replace_after_cleanup),
            ):
                with self.assertRaisesRegex(ValueError,"receipt published.*requested path"):
                    lab.publish(path,b"intended",None)
            self.assertEqual(path.with_name("original").read_bytes(),b"intended")
            self.assertEqual(path.read_bytes(),b"replacement")


if __name__=="__main__":
    unittest.main()
