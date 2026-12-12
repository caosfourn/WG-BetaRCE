import unittest
import numpy as np
import stage2p5 as p
import samplers_stage2 as s


class Stage25Tests(unittest.TestCase):
    def test_translation_cost(self):
        cfg=p.settings(True)
        x=np.random.default_rng(1).normal(size=(80,3)); y=np.zeros(80)
        direction=np.array([1.,0,0]); shifted,_,_=p.apply_family("F1",x,y,.3,direction,np.random.default_rng(2))
        cost,_,_=p.pot_w2_squared(x,shifted,cfg,7)
        self.assertAlmostEqual(cost,.09,places=7)

    def test_gaussian_constraint_and_labels(self):
        x=np.random.default_rng(2).normal(size=(30,4)); y=np.arange(30)%2
        z,labels,_=p.apply_family("F3",x,y,.11,None,np.random.default_rng(3))
        self.assertAlmostEqual(np.mean(np.sum((z-x)**2,axis=1)),.11,places=8)
        np.testing.assert_array_equal(y,labels)

    def test_future_static_barrier(self):
        p.static_no_future_leakage()

    def test_independent_world_rngs(self):
        seeds=np.random.SeedSequence([345,0,1,2]).spawn(4)
        draws=[np.random.default_rng(q).integers(2**31-1) for q in seeds]
        self.assertEqual(len(set(draws)),4)

    def test_phase0_excludes_stress_worlds(self):
        self.assertTrue(p.phase0_jobs(p.settings(True)))
        self.assertTrue(all(job[3]!="F4" for job in p.phase0_jobs(p.settings(True))))


if __name__=="__main__": unittest.main()
