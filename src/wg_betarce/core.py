from dataclasses import dataclass
from threading import Lock

import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist
from scipy.stats import beta

from ._vendor.growingspheres import GrowingSpheresExplainer

_search_lock = Lock()


def _matrix(x):
    x = np.asarray(x, dtype=float)
    if x.ndim != 2 or min(x.shape) == 0 or not np.isfinite(x).all():
        raise ValueError("Expected a finite nonempty matrix")
    return x


def history_cost(previous, current, seed=345):
    """Empirical W2 squared on two uniform, equal-sized subsamples."""
    a, b = map(_matrix, (previous, current))
    n = min(2000, len(a), len(b))
    rng = np.random.default_rng(seed)
    a, b = (x[rng.choice(len(x), n, replace=False)] for x in (a, b))
    cost = cdist(a, b, "sqeuclidean")
    return float(cost[linear_sum_assignment(cost)].mean())


def shift(x, sampler, budget, rng):
    """Paired mean squared displacement = budget, an upper bound on W2 squared."""
    x = _matrix(x)
    if sampler not in ("wassfull", "wasstrans") or not np.isfinite(budget) or budget < 0:
        raise ValueError("Invalid shift")
    noise = rng.normal(size=x.shape if sampler == "wassfull" else (1, x.shape[1]))
    return x + noise * np.sqrt(budget / np.mean(np.sum(noise**2, axis=1)))


def lower_bound(s, k, alpha):
    if k < 1 or not 0 < alpha < 1 or np.any((np.asarray(s) < 0) | (np.asarray(s) > k)):
        raise ValueError("Invalid vote counts or confidence")
    return beta.ppf(1 - alpha, np.asarray(s) + 0.5, k - np.asarray(s) + 0.5)


def _labels(model, x):
    y = np.asarray(model.predict(x)).reshape(-1)
    if y.size != len(x) or not np.isin(y, [0, 1]).all():
        raise ValueError("predict(X) must return one binary label per row")
    return y.astype(int)


@dataclass(frozen=True)
class Result:
    status: str
    target: int
    base: np.ndarray | None = None
    robust: np.ndarray | None = None
    votes: int | None = None
    lower: float | None = None


class WGBetaRCE:
    def __init__(self, model, sampler, kappa, delta, alpha, k, seed):
        if sampler not in ("wasstrans", "wassfull", "bootstrap"):
            raise ValueError("Unknown sampler")
        if not np.isfinite(kappa) or kappa < 0 or not 0 < delta < 1 or not isinstance(k, int):
            raise ValueError("Invalid parameters")
        self.bounds = lower_bound(np.arange(k + 1), k, alpha)
        self.model, self.sampler, self.kappa = model, sampler, kappa
        self.k, self.delta, self.seed = k, delta, seed
        self.members = ()

    def prepare(self, X, y, factory, *, previous=None, epsilon_data=None):
        """factory(X, y, seed) must return an independently fitted classifier."""
        X, y = _matrix(X), np.asarray(y)
        if y.shape != (len(X),) or not np.isin(y, [0, 1]).all():
            raise ValueError("Expected binary y with shape (n,)")
        streams = np.random.SeedSequence(self.seed).spawn(self.k + 1)
        if self.sampler == "bootstrap":
            budget = 0.
        else:
            if (previous is None) == (epsilon_data is None):
                raise ValueError("Supply exactly one of previous and epsilon_data")
            if previous is not None:
                epsilon_data = history_cost(previous, X, streams[0])
            budget = self.kappa * float(epsilon_data)
        models = []
        for stream in streams[1:]:
            draw, init = stream.spawn(2)
            rng = np.random.default_rng(draw)
            if self.sampler == "bootstrap":
                idx = rng.integers(len(X), size=len(X))
                features, labels = X[idx], y[idx]
            else:
                features, labels = shift(X, self.sampler, budget, rng), y.copy()
            member = factory(features, labels, int(init.generate_state(1)[0]))
            if member is self.model or any(member is old for old in models):
                raise ValueError("Model reused across roles or ensemble members")
            models.append(member)
        self.members, self.budget, self.dimension = tuple(models), budget, X.shape[1]
        return self

    def generate(self, x, *, seed=None):
        if not self.members:
            raise RuntimeError("Call prepare first")
        x = np.asarray(x, dtype=float)
        if x.shape != (self.dimension,) or not np.isfinite(x).all():
            raise ValueError("Expected one finite feature vector")
        target = 1 - int(_labels(self.model, x[None])[0])
        cols = [str(i) for i in range(len(x))]

        def votes(z):
            return sum(_labels(m, z) == target for m in self.members)

        def accepted(z):
            return (_labels(self.model, z) == target) & (self.bounds[votes(z)] >= self.delta)

        def search(point, predicate):
            gs = GrowingSpheresExplainer(cols, [], cols, [], cols, predicate, .5, 100, 100, 2, .1)
            return gs.generate(point)

        # Upstream Growing Spheres consumes the global NumPy RNG.
        with _search_lock:
            state = np.random.get_state()
            try:
                np.random.seed(self.seed if seed is None else seed)
                base = search(x, lambda z: _labels(self.model, z))
                if not np.isfinite(base).all():
                    return Result("base_failed", target)
                if self.bounds[-1] < self.delta:
                    return Result("unattainable", target, base)
                z = base if accepted(base[None])[0] else search(base, accepted)
                if not np.isfinite(z).all():
                    return Result("robust_failed", target, base)
                s = int(votes(z[None])[0])
                if self.bounds[s] < self.delta or _labels(self.model, z[None])[0] != target:
                    raise RuntimeError("Inconsistent classifier predictions")
                return Result("certified", target, base, z, s, float(self.bounds[s]))
            finally:
                np.random.set_state(state)
