import json
import unittest
import numpy as np
from scipy.stats import beta
import samplers_stage2 as s
import stage1p5 as d
import torch


class Properties(unittest.TestCase):
    def test_shifts(self):
        x=np.arange(60).reshape(20,3)/60
        y=np.arange(20)%2
        for epsilon in (0.,1e-6,.2,4.):
            a,labels=s.GaussianShift()(x,y,epsilon,np.random.default_rng(12))
            b,_=s.GaussianShift()(x,y,epsilon,np.random.default_rng(12))
            np.testing.assert_array_equal(a,b)
            np.testing.assert_array_equal(labels,y)
            self.assertAlmostEqual(np.mean(np.sum((a-x)**2,axis=1)),epsilon,places=8)
        children=np.random.SeedSequence(42).spawn(2)
        draws=[s.GaussianShift()(x,y,.2,np.random.default_rng(child))[0] for child in children]
        self.assertFalse(np.array_equal(*draws))
        np.testing.assert_array_equal(x,np.arange(60).reshape(20,3)/60)

    def test_certificates(self):
        real=np.log(1-.999)/np.log(.995)
        self.assertAlmostEqual(real,1378.0942927,places=6)
        self.assertEqual(s.wilks_n(.995,.999),1379)
        self.assertLess(1-.995**1378,.999)
        for k in (4,32,100):
            for votes in (0,k//2,k):
                self.assertAlmostEqual(s.beta_lower(votes,k),beta.ppf(.05,votes+.5,k-votes+.5),places=14)

    def test_D_adapter(self):
        torch.set_num_threads(1)
        root=d.OUT/"smoke/D"
        folders=list(root.glob("*/diabetes_345_0_*"))
        self.assertEqual(len(folders),3)
        for folder in folders:
            scenario=json.loads((folder/"manifest.json").read_text())["scenario"]
            adapter={"Seed":s.SeedSampler,"Architecture":s.ArchSampler,"Bootstrap":s.BootstrapSampler}[scenario](folder)
            roles=json.loads((folder/"draws.json").read_text())
            groups=[]
            for role,key in (("guide","check"),("cert","cert"),("eval","evaluation")):
                models=adapter.sample(len(roles[key]),np.random.default_rng(345),role)
                self.assertEqual([int(m.checkpoint_id.split("model_")[-1].split(".")[0]) for m in models],roles[key])
                groups.extend(models)
            self.assertEqual(len({m.identity for m in groups}),94)
            original=adapter.ledger[roles["original"][0]]
            original_identity=(original["seed"],original["layers"],original["width"],original["indices_hash"])
            self.assertNotIn(original_identity,{m.identity for m in groups})
            import pandas as pd
            data=pd.read_csv(folder/"table/query_0.csv",dtype={"method":str})
            evaluation=groups[-30:]
            with torch.inference_mode():
                for row in data[data.status=="success"].itertuples():
                    model=evaluation[roles["evaluation"].index(row.evaluation_id)]
                    actual=int(model.predict_crisp(np.array(json.loads(row.cf)))[0]==row.target)
                    self.assertEqual(actual,row.er)

    def test_lr_minimizer(self):
        rng=np.random.default_rng(7)
        x=rng.normal(size=(80,3));y=(x[:,0]>0).astype(float)
        model=s.LR(3,.1).fit(x,y)
        self.assertLess(model.residual,1e-7)
        shifted,_=s.GaussianShift()(x,y,.01,rng)
        new=s.LR(3,.1).fit(shifted,y)
        self.assertLess(new.residual,1e-7)
        before=model.theta.copy()
        eta=.01
        design=np.column_stack([shifted,np.ones(len(shifted))])
        expected=before-eta*(design.T@(model.predict_proba(shifted)-y)/len(y)+.1*before)
        tuned=s.fine_tune(model,shifted,y,1,eta,.1,42)
        np.testing.assert_allclose(tuned.theta,expected,rtol=0,atol=1e-15)
        np.testing.assert_array_equal(model.theta,before)

    def test_lr_solver_fallback(self):
        from unittest.mock import patch
        rng=np.random.default_rng(19)
        x=rng.normal(size=(60,4)); y=(x[:,0]+x[:,1]>0).astype(float)
        regular=s.LR(4,.02).fit(x,y)
        with patch.object(s,"minimize",side_effect=ValueError("nonfinite trust-region factor")):
            fallback=s.LR(4,.02).fit(x,y)
        self.assertTrue(fallback.solver_fallback)
        self.assertLess(fallback.residual,1e-7)
        np.testing.assert_allclose(fallback.theta,regular.theta,atol=1e-6)

    def test_sampler_role_streams(self):
        rng=np.random.default_rng(23)
        x=rng.normal(size=(40,2)); y=(x[:,0]>0).astype(float)
        original=s.LR(2,.1).fit(x,y)
        before=original.theta.copy()
        sampler=s.WassersteinFTSampler(original,x,y,.1,5,.01,.1)
        cert=sampler.sample(3,np.random.default_rng(11),'cert')
        evaluation=sampler.sample(3,np.random.default_rng(12),'eval')
        self.assertEqual(len({m.checkpoint_id for m in cert+evaluation}),6)
        self.assertEqual(len({m.identity for m in cert+evaluation}),6)
        self.assertEqual(len({id(m) for m in cert+evaluation}),6)
        np.testing.assert_array_equal(original.theta,before)
        with self.assertRaises(ValueError):
            sampler.sample(3,np.random.default_rng(11),'eval')
        replay=s.WassersteinFTSampler(original,x,y,.1,5,.01,.1)
        for a,b in zip(cert,replay.sample(3,np.random.default_rng(11),'cert')):
            np.testing.assert_array_equal(a.theta,b.theta)


if __name__=="__main__":
    unittest.main()
