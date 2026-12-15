import unittest
import numpy as np
from scipy.stats import beta
from wg_betarce import WGBetaRCE, history_cost, shift, lower_bound


class Model:
    def __init__(self, threshold=0.):
        self.threshold = threshold

    def predict(self, x):
        return x[:, 0] >= self.threshold


class Tests(unittest.TestCase):
    X = np.array([[-1.], [1.]])
    y = np.array([0, 1])

    def make(self, d=.9, m=None, arm="wasstrans"):
        return WGBetaRCE(m or Model(), arm, 16, d, .95, 32, 345)

    def test_certifier(self):
        for s in [0, 10, 31, 32]:
            self.assertAlmostEqual(lower_bound(s, 32, .95), beta.ppf(.05, .5+s, 32.5-s))

    def test_shifts(self):
        for arm in ["wassfull", "wasstrans"]:
            dx = shift(self.X, arm, .3, np.random.default_rng(345)) - self.X
            self.assertAlmostEqual(np.mean(dx**2), .3)
            self.assertEqual(np.allclose(dx[0], dx[1]), arm == "wasstrans")
        self.assertAlmostEqual(history_cost(self.X, self.X + .2), .04)

    def test_reuse(self):
        wg = self.make()
        for obj in [wg.model, Model()]:
            with self.assertRaises(ValueError):
                wg.prepare(self.X, self.y, lambda *args: obj, epsilon_data=.01)

    def test_search(self):
        for arm in ["bootstrap", "wasstrans", "wassfull"]:
            wg = self.make(arm=arm).prepare(self.X, self.y, lambda *args: Model(.3), epsilon_data=.01)
            a = wg.generate(self.X[0])
            self.assertEqual(a.status, "certified")
            self.assertGreaterEqual(a.robust[0], .3)
            np.testing.assert_array_equal(a.robust, wg.generate(self.X[0]).robust)
            self.assertEqual(wg.generate(self.X[1]).target, 0)

    def test_failures(self):
        for d, m, expected in [(.99, Model(), "unattainable"), (.9, Model(100), "base_failed"),
                               (.9, Model(), "robust_failed")]:
            wg = self.make(d, m).prepare(self.X, self.y, lambda *args: Model(100), epsilon_data=0)
            self.assertEqual(wg.generate(self.X[0]).status, expected)
