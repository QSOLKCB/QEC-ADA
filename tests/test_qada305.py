# SPDX-License-Identifier: MPL-2.0
from decimal import Decimal as D, localcontext
import json
import math
from pathlib import Path
import sys
import tempfile
import unittest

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
            self.assertEqual(solution["methods"]["grid"]["objective_evaluations"],len(candidates)+1)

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


if __name__=="__main__":
    unittest.main()
