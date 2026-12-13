"""Synthetic fixtures only; no evaluation data or training."""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import phase_a_v3 as a
import phase_a_stats_v3 as stats


class Fixtures(unittest.TestCase):
    def test_guard_failure(self):
        self.assertFalse(a.guard(.6,.5))
        self.assertFalse(a.guard(.7,.951))
        self.assertTrue(a.guard(.601,.05))

    def test_base_failure(self):
        x=a.summarize([{'base':None,'32':None}],32,.8)
        self.assertEqual((x['base'],x['cert'],x['rate'],x['cov']),(0,0,None,None))

    def test_robust_failure(self):
        x=a.summarize([{'base':18,'64':None}],64,.9)
        self.assertEqual((x['rate'],x['cov'],x['e2e']),(0,None,18/25))

    def test_degenerate_clip(self):
        self.assertEqual(a.future(.9,[.9],1)[1],.9)

    def test_cohort_in_t1(self):
        x=np.arange(120.).reshape(60,2)
        y,ids=a.shift(x,np.arange(60),.5,np.array([1.,0.]))
        ix=a.cohort(y,352)
        np.testing.assert_equal(y[ix],x[ids[ix]]+[.5,0])
        np.testing.assert_equal(ix,a.cohort(x,352))

    def test_role_leakage_and_disjointness(self):
        m=lambda i,c:SimpleNamespace(identity=i,checkpoint_id=c)
        a.disjoint([m(1,'a'),m(2,'b')])
        for bad in ([m(1,'a'),m(1,'b')],[m(1,'a'),m(2,'a')]):
            with self.assertRaises(ValueError): a.disjoint(bad)

    def test_pairing(self):
        out=stats.paired([[.6,np.nan],[.7,.9]],[[.5,.2],[np.nan,.5]])
        np.testing.assert_allclose(out,[[.1,np.nan],[np.nan,.4]])

    def test_holm(self):
        np.testing.assert_allclose(stats.holm([.04,.001,.02]),[.04,.003,.04])

    def test_control_identity(self):
        x=np.array([[1],[1],[4]])
        ids=np.array([501,14,22])
        t1,id1=a.shift(x,ids,0,None)
        t2,id2=a.shift(t1,id1,0,None)
        for y,i in ((t1,id1),(t2,id2)):
            np.testing.assert_equal(x,y)
            np.testing.assert_equal(ids,i)

    def test_frozen_plan(self):
        a.frozen()
        self.assertEqual(len(set(a.tasks(range(352,362)))),330)
        self.assertEqual(len(set(a.tasks(range(362,367)))),165)


if __name__=='__main__': unittest.main(verbosity=2)
