import unittest
import json
import numpy as np
import pandas as pd
import torch
from scipy.stats import beta
from stage1 import assert_roles, bounds, draws, base_package, GrowingSpheresExplainer
from stage1 import settings, Dataset, DatasetPreprocessor, OUT, MLPClassifier, CorrectedMLP

base_package.GrowingSpheresExplainer = GrowingSpheresExplainer
from src.explainers.posthoc.betarob import BetaRob

class ProtocolChecks(unittest.TestCase):
    def test_dropout_during_vendor_fit(self):
        rng = np.random.RandomState(345)
        x = rng.normal(size=(12,3))
        y = np.arange(len(x))%2
        for model_type in (MLPClassifier,CorrectedMLP):
            m = model_type(3,1,"relu",8,42,.4)
            dropout = next(layer for layer in m.layers if isinstance(layer,torch.nn.Dropout))
            observations = []
            dropout.register_forward_pre_hook(lambda layer,args:observations.append(
                (torch.is_grad_enabled(),layer.training)))
            m.fit(x,y,x,y,epochs=3,batch_size=len(x),verbose=False)
            self.assertEqual([mode for grad,mode in observations if grad],
                             [True,model_type is CorrectedMLP,model_type is CorrectedMLP])
            self.assertEqual([mode for grad,mode in observations if not grad],[False]*3)

    def test_certifier(self):
        for k in (1, 8, 32, 100):
            for confidence in (.9, .95):
                for s in (0, k//2, k-1, k):
                    self.assertAlmostEqual(bounds(k,confidence)[s],
                                           beta.ppf(1-confidence,.5+s,.5+k-s), places=14)
                    voters = [lambda x,v=v:np.array([v]) for v in [1]*s+[0]*(k-s)]
                    released = BetaRob(None,None,None,None,voters,{},.5,345)
                    released.target_class = 1
                    value = released._BetaRob__get_left_bound_beta(np.zeros(1),confidence)
                    self.assertEqual(value,bounds(k,confidence)[s])

    def test_overlap(self):
        m,c,e = map(set,draws("A",50,345,32,30))
        sizes = [len(m&c),len(m&e),len(c&e),len(m&c&e)]
        print("A checkpoint intersections M/cert, M/eval, cert/eval, all:",sizes)
        self.assertEqual(sizes,[1,1,30,1])

    def test_identity(self):
        groups = draws("C",100,345,32,30)
        ids = list(range(100))
        assert_roles(groups,ids)
        ids[groups[2][0]] = ids[groups[1][0]]
        with self.assertRaises(ValueError):
            assert_roles(groups,ids)
        with self.assertRaises(ValueError):
            assert_roles((groups[0], groups[0], groups[2]),list(range(100)))

    def test_released_search_replay(self):
        cfg = settings(False)
        folder = OUT/"A"/cfg["config_hash"]/"diabetes_345_0_Bootstrap"
        saved = folder/"table/query_0.csv"
        if not saved.exists():
            self.skipTest("First full-size bootstrap query has not run yet")
        torch.set_num_threads(1)
        roles = json.loads((folder/"draws.json").read_text())
        ds = Dataset("diabetes")
        prep = DatasetPreprocessor(ds,random_state=345,cross_validation_folds=3,fold_idx=0,one_hot=True)
        ledger = json.loads((folder/"pool.json").read_text())["models"]
        def load(i):
            info = ledger[i]
            m = MLPClassifier(prep.X_train.shape[1],info["layers"],"relu",info["width"],info["seed"],.4)
            m.load_state_dict(torch.load(folder/f"model_{i}.pt",weights_only=True))
            return m.eval()
        original = load(roles["original"][0])
        estimators = [load(i).predict_crisp for i in roles["cert"]]
        released = BetaRob(ds,prep,original.predict_crisp,original.predict_proba,estimators,
                           cfg["released"]["gs"],.5,345)
        released.prep()
        rows = pd.read_csv(saved,dtype={"method":str})
        rows = rows[rows.evaluation_id==roles["evaluation"][0]].set_index("method")
        base = np.array(json.loads(rows.loc["GS","cf"]))
        np.random.seed(345)
        np.random.choice(50,32,replace=False)
        with torch.inference_mode():
            for delta in cfg["table_deltas"]:
                value, _ = released.generate(base,int(rows.loc["GS","target"]),delta,.9)
                if rows.loc[str(delta),"status"]=="posthoc_failed":
                    self.assertIsNone(value)
                else:
                    np.testing.assert_array_equal(value,json.loads(rows.loc[str(delta),"cf"]))

if __name__=="__main__":
    unittest.main()
