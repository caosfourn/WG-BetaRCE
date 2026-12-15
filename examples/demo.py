"""Analytic fixture, no dataset or training needed."""
import numpy as np
from wg_betarce import WGBetaRCE


class Threshold:
    def __init__(self, offset):
        self.offset = offset

    def predict(self, X):
        return (X[:, 0] >= self.offset).astype(int)


X = np.array([[-1.], [-.5], [.5], [1.]])
model = Threshold(0.)
wg = WGBetaRCE(model, sampler="wasstrans", kappa=16, delta=.9, alpha=.95, k=64, seed=345)
wg.prepare(X, model.predict(X), lambda rows, labels, seed: Threshold(rows.mean()), previous=X - .05)
result = wg.generate(np.array([-.3]))
print(result)
if result.status != "certified":
    raise RuntimeError(result.status)
