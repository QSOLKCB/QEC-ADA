# SPDX-License-Identifier: MPL-2.0
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import qada204_router as q


class ZeroRouterTests(unittest.TestCase):
    def test_frozen_protocol(self):
        self.assertEqual(1024,q.protocol()["requests"])
        self.assertEqual(tuple(q.protocol()["policies"]),q.MODES)

    def test_direction_and_parentheses(self):
        a=q.algebra
        x=a.add(a.basis(0),a.basis(9))
        y=a.add(a.basis(2),a.basis(11,-1))
        z=a.basis(4)
        self.assertFalse(any(a.mul(x,y)))
        self.assertTrue(any(a.mul(y,x)))
        self.assertFalse(any(a.mul(a.mul(x,y),z)))
        self.assertTrue(any(a.mul(x,a.mul(y,z))))
        self.assertTrue(any(a.mul(a.basis(1),a.basis(2))))
        self.assertFalse(any(a.mul(x,a.add(a.basis(0),a.basis(9,-1)))))

    def test_adversarial_resource_predicates(self):
        elements=q.family()
        _,z,d=q.relations(elements)
        x=elements.index(q.algebra.add(q.algebra.basis(0),q.algebra.basis(9)))
        self.assertTrue(z[x][62])
        self.assertFalse(z[62][x])
        self.assertTrue(d[x][62])
        jobs=q.corpus()[0]
        self.assertEqual(jobs[0][3],jobs[1][3])
        self.assertNotEqual(jobs[0][3],jobs[2][3])
        for m in range(5):
            result,summary=q.schedule(jobs,0,m,z,d)
            self.assertTrue(result[0][1]<=result[1][0] or result[1][1]<=result[0][0])
            self.assertEqual((0,0,0),summary[-3:])
            self.assertLessEqual(summary[4],2)

    def test_corpus(self):
        rows=q.corpus()
        self.assertEqual(rows,q.corpus())
        self.assertEqual(128,len(rows))
        self.assertTrue(all(len(row)==576 for row in q.tape(rows)))

    def test_observation_controls(self):
        rows=q.observation_rows("quadratic",32)
        _,selected=q.echelon(rows)
        self.assertEqual(64,len(selected))
        inv=q.inverse([rows[i] for i in selected])
        state=[i%3 for i in range(64)]
        obs=q.apply(rows,state)
        self.assertEqual(state,q.reconstruct(inv,selected,rows,obs))
        j=next(i for i in range(len(rows)) if i not in selected)
        obs[j]=(obs[j]+1)%3
        self.assertIsNone(q.reconstruct(inv,selected,rows,obs))
        self.assertEqual(1,len(q.echelon(q.observation_rows("scalar",64))[0]))

    def test_invalid_before_launch(self):
        with patch.object(q.subprocess,"run") as run:
            with self.assertRaises(ValueError):
                q.native("unknown")
            with self.assertRaises(ValueError):
                q.native("observe",["0"*63+";"])
            run.assert_not_called()

    @unittest.skipUnless(q.BINARY.is_file(),"native zero-router not built")
    def test_native_graph(self):
        result,_,_=q.graph_experiment()
        self.assertEqual(64,len(result["elements"]))
        self.assertTrue(result["asymmetric_zero_edges"])

    @unittest.skipUnless(q.BINARY.is_file(),"native zero-router not built")
    def test_native_adversarial_and_invalid(self):
        _,z,d=q.relations(q.family())
        jobs=q.corpus()[0]
        for m,name in enumerate(q.MODES):
            r,s=q.schedule(jobs,0,m,z,d)
            self.assertEqual([q.render(x) for x in r]+[q.render(s)],
                             q.native(name,q.tape([jobs])))
        for mode,row in (("observe","3"+"0"*63),("first_free","9"*576),
                         ("shortest","0"*576)):
            with self.subTest(mode=mode),self.assertRaises(subprocess.CalledProcessError):
                q.native(mode,[row])

    def test_replay_refuses_modified_receipt(self):
        r={"result":"verified"}
        with tempfile.TemporaryDirectory() as tmp,patch.object(q,"receipt",return_value=(r,{})):
            p=Path(tmp)/"receipt"
            q.publish_many([(p,q.canonical(r))])
            self.assertEqual(r,q.verify(p))
            with self.assertRaises(FileExistsError):
                q.publish_many([(p,q.canonical(r))])
            p.write_bytes(q.canonical({"result":"changed"}))
            with self.assertRaisesRegex(ValueError,"semantic replay"):
                q.verify(p)


if __name__=="__main__":
    unittest.main()
