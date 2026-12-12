"""Stage 2.5 controlled-drift worlds.

T2 and reference models live only in World.reference_models(). Samplers receive
the restricted PublicWorld view, which contains M, T1 and epsilon_data only.
"""
import argparse
import hashlib
import inspect
import itertools
import json
import os
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import torch
import yaml
from scipy.spatial.distance import cdist
from sklearn.metrics import balanced_accuracy_score

import stage1p5 as d
import samplers_stage2 as s

sys.path.insert(0, str(d.ROOT / "work/deps/stage2"))
for backend in ("TENSORFLOW", "PYTORCH", "JAX", "CUPY"):
    os.environ[f"POT_BACKEND_DISABLE_{backend}"] = "1"
import ot

OUT = d.ROOT / "results/stage2p5"
PREREG = OUT / "PREREG.md"


def digest(value):
    return hashlib.sha256(value).hexdigest()


def settings(smoke=False):
    cfg = yaml.safe_load((d.ROOT / "work/configs/stage2p5.yaml").read_text())
    cfg["commit"] = d.settings(False)["commit"]
    cfg["prereg_sha256"] = digest(PREREG.read_bytes())
    cfg["sources"] = {name: digest((Path(__file__).parent / name).read_bytes())
                      for name in ("stage2p5.py", "samplers_stage2.py")}
    cfg["data"] = {name: digest((d.ROOT / f"data/{name}.csv").read_bytes())
                   for name in cfg["datasets"]}
    cfg["pot_version"] = ot.__version__
    cfg["smoke"] = smoke
    if smoke:
        cfg.update(datasets=["diabetes"], seeds=[345], folds=[0], directions=["random"],
                   reference_count=4, queries=2, kappas=[1], deltas=[.8],
                   translation_tau=[.10], tilt_beta=[.5], gaussian_epsilon=[.04],
                   label_flip_q=[.1])
    cfg["config_hash"] = digest(json.dumps(cfg, sort_keys=True).encode())
    return cfg


def rng_for(*parts):
    return np.random.default_rng(np.random.SeedSequence(parts))


def draw_direction(kind, x, model, rng):
    if kind == "random":
        direction = rng.normal(size=x.shape[1])
    elif kind == "pc1":
        _, _, vh = np.linalg.svd(x - x.mean(axis=0), full_matrices=False)
        direction = vh[0]
    elif kind == "boundary_normal":
        # Autodiff mean logit gradient near the M boundary. This is world-side only.
        p = model.predict_proba(x)
        near = x[np.argsort(abs(p - .5))[:max(1, min(100, len(x)))]]
        tx = torch.tensor(near, dtype=torch.float32, requires_grad=True)
        logit = torch.logit(model(tx).clamp(1e-6, 1-1e-6)).mean()
        logit.backward()
        direction = tx.grad.detach().numpy().mean(axis=0)
    else:
        raise ValueError(kind)
    return direction / np.linalg.norm(direction)


def apply_family(family, x, y, magnitude, direction, rng):
    """Apply F without exposing future data to any sampler."""
    n = len(x)
    if family == "F0":
        rows = rng.choice(n, n, replace=True)
        return x[rows].copy(), y[rows].copy(), {"oracle_w2_squared": None}
    if family == "F1":
        return x + magnitude * direction, y.copy(), {"oracle_w2_squared": magnitude ** 2}
    if family == "F2":
        weights = np.exp(np.clip(magnitude * (x @ direction), -30, 30))
        weights /= weights.sum()
        rows = rng.choice(n, n, replace=True, p=weights)
        return x[rows].copy(), y[rows].copy(), {"oracle_w2_squared": None}
    if family == "F3":
        shifted, labels = s.GaussianShift()(x, y, magnitude, rng)
        return shifted, labels, {"oracle_w2_squared": magnitude}
    if family == "F4":
        labels = y.copy()
        count = int(round(magnitude * n))
        rows = rng.choice(n, count, replace=False)
        labels[rows] = 1-labels[rows]
        return x.copy(), labels, {"oracle_w2_squared": None}
    raise ValueError(family)


def pot_w2_squared(a, b, cfg, stream):
    rng = np.random.default_rng(stream)
    ia = rng.choice(len(a), min(len(a), cfg["ot_cap"]), replace=False)
    ib = rng.choice(len(b), min(len(b), cfg["ot_cap"]), replace=False)
    return float(ot.emd2(np.full(len(ia), 1/len(ia)), np.full(len(ib), 1/len(ib)),
                         cdist(a[ia], b[ib], metric="sqeuclidean"))), len(ia), len(ib)


def cached(folder, name, producer):
    path = folder / name / "model.joblib"
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        return joblib.load(path)
    model = producer()
    model.checkpoint_id = str(path)
    d.atomic(path, lambda p: joblib.dump(model, p))
    return model


@dataclass
class PublicWorld:
    model: object
    t1_x: np.ndarray
    t1_y: np.ndarray
    validation_x: np.ndarray
    validation_y: np.ndarray
    epsilon_data: float
    heldout_x: np.ndarray


class World:
    """Private T2 is never placed in PublicWorld or passed to samplers."""
    def __init__(self, cfg, dataset, fold, seed, family, direction, magnitude, folder):
        self.cfg, self.folder = cfg, folder
        prep = d.DatasetPreprocessor(d.Dataset(dataset), random_state=345,
              cross_validation_folds=3, fold_idx=fold, one_hot=True)
        train, test, y, ytest = prep.get_data()
        if dataset == "fico":
            assert len(prep.dataset) == 2502
        self.columns = list(train.columns)
        t0, labels = train.to_numpy(float), np.asarray(y)
        # theta0 and theta1 use independent SeedSequence children.
        family_code = {"F0":0,"F1":1,"F2":2,"F3":3,"F4":4}[family]
        direction_code = {"none":0,"random":1,"pc1":2,"boundary_normal":3}[direction]
        streams = np.random.SeedSequence([seed, fold, family_code, direction_code]).spawn(4)
        r0, r1, rmodel, rref = [np.random.default_rng(q) for q in streams]
        # Boundary normal needs a pre-history, generation-only model for theta0.
        # It is never exposed through PublicWorld or a sampler.
        preliminary = None
        if family in ("F1", "F2") and direction == "boundary_normal":
            rows0=np.random.RandomState(cfg["validation_seed"]).permutation(len(t0))
            cut0=int(cfg["internal_train_fraction"]*len(rows0))
            preliminary=cached(folder,"generation_theta0",lambda:s.train("NN",t0[rows0[:cut0]],labels[rows0[:cut0]],
                t0[rows0[cut0:]],labels[rows0[cut0:]],42,0))
        u0 = draw_direction(direction, t0, preliminary, r0) if preliminary is not None else (
             draw_direction(direction, t0, None, r0) if family in ("F1", "F2") else None)
        t1_all, y1_all, oracle0 = apply_family(family, t0, labels, magnitude, u0, r0)
        if family == "F4":
            # Stress labels change only in T2. T1 therefore equals pre-history.
            t1_all, y1_all = t0.copy(), labels.copy()
        rows = np.random.RandomState(cfg["validation_seed"]).permutation(len(t1_all))
        cut = int(cfg["internal_train_fraction"] * len(rows))
        tr, va = rows[:cut], rows[cut:]
        self.model = cached(folder, "M", lambda: s.train("NN", t1_all[tr], y1_all[tr], t1_all[va], y1_all[va], 42, 0))
        u1 = draw_direction(direction, t1_all, self.model, r1) if family in ("F1", "F2") else None
        self._t2_x, self._t2_y, oracle1 = apply_family(family, t1_all, y1_all, magnitude, u1, r1)
        self._t1_all = t1_all
        self.t1_x, self.t1_y = t1_all[tr], y1_all[tr]
        self.vx, self.vy = t1_all[va], y1_all[va]
        self.xt, self.ytest = test.to_numpy(float), np.asarray(ytest)
        self.epsilon_data, na, nb = pot_w2_squared(t0, t1_all, cfg, int(r0.integers(2**31-1)))
        probability = self.model.predict_proba(self.xt)
        self.positive_fraction = float(np.mean(probability > .5))
        self.balanced_accuracy = float(balanced_accuracy_score(self.ytest, probability > .5))
        self.guard_pass = .05 <= self.positive_fraction <= .95 and self.balanced_accuracy > .6
        self.meta = dict(dataset=dataset, fold=fold, seed=seed, family=family, direction=direction,
                         magnitude=magnitude, epsilon_data=self.epsilon_data, ot_n0=na, ot_n1=nb,
                         oracle_t0_t1=oracle0["oracle_w2_squared"], oracle_t1_t2=oracle1["oracle_w2_squared"],
                         positive_fraction=self.positive_fraction, balanced_accuracy=self.balanced_accuracy,
                         guard_pass=self.guard_pass)
        self._reference_rng = rref

    def public(self):
        return PublicWorld(self.model, self.t1_x, self.t1_y, self.vx, self.vy, self.epsilon_data, self.xt)

    def reference_models(self):
        rows = np.random.RandomState(self.cfg["validation_seed"]).permutation(len(self._t2_x))
        cut = int(self.cfg["internal_train_fraction"] * len(rows))
        tr, va = rows[:cut], rows[cut:]
        output=[]
        for i in range(self.cfg["reference_count"]):
            init = int(self._reference_rng.integers(2**31-1))
            output.append(cached(self.folder, f"reference/{i}", lambda init=init:
                s.train("NN", self._t2_x[tr], self._t2_y[tr], self._t2_x[va], self._t2_y[va], init, 0)))
        return output


def magnitudes(cfg, family):
    if family == "F0": return [0.]
    if family == "F1": return cfg["translation_tau"]
    if family == "F2": return cfg["tilt_beta"]
    if family == "F3": return cfg["gaussian_epsilon"]
    return cfg["label_flip_q"]


def world_jobs(cfg):
    jobs=[]
    for dataset, fold, seed, family in itertools.product(cfg["datasets"], cfg["folds"], cfg["seeds"], cfg["families"]):
        directions = cfg["directions"] if family in ("F1", "F2") else ["none"]
        for direction, magnitude in itertools.product(directions, magnitudes(cfg, family)):
            jobs.append((dataset, fold, seed, family, direction, magnitude))
    return jobs


def phase0_jobs(cfg):
    """F4 is stress-only and is never a calibration/mapping world."""
    return [job for job in world_jobs(cfg) if job[3] != "F4" and job[2] in cfg["mapping_seeds"]]


def safe_json(value):
    return json.loads(json.dumps(value, default=lambda v: v.tolist() if isinstance(v,np.ndarray) else v.item()))


def static_no_future_leakage():
    public = inspect.getsource(PublicWorld)
    samplers = inspect.getsource(s.WassersteinFullRetrainSampler)
    assert "t2" not in public.lower() and "reference" not in public.lower()
    assert "T2" not in samplers and "reference_models" not in samplers


def run_smoke(cfg):
    root = OUT / "smoke" / cfg["config_hash"]
    root.mkdir(parents=True, exist_ok=True)
    job = ("diabetes", 0, 345, "F1", "random", .10)
    folder = root / "_".join(map(str, job))
    folder.mkdir(parents=True, exist_ok=True)
    start=time.perf_counter()
    world = World(cfg, *job, folder)
    reference=world.reference_models()
    public=world.public()
    sampler=s.WassersteinFullRetrainSampler("NN", public.t1_x, public.t1_y,
                   public.validation_x, public.validation_y, public.epsilon_data, 0)
    ensemble=sampler.sample(4, rng_for(345,0,991), "cert")
    # Identity and checkpoint disjointness across all three roles.
    all_models=[world.model,*reference,*ensemble]
    assert len({id(m) for m in all_models}) == len(all_models)
    assert len({m.checkpoint_id for m in all_models}) == len(all_models)
    held=public.heldout_x
    mprob=world.model.predict_proba(held)
    disagreement=float(np.mean(np.mean([(m.predict_crisp(held)!=(mprob>.5)) for m in reference],axis=0)))
    model_elapsed=time.perf_counter()-start
    # Exercise unchanged vendor Growing Spheres and the beta decision path.
    # The full design multiplies this measured one-search cost by its fixed
    # query/method count for the gate projection.
    search_started=time.perf_counter()
    query_indices=np.random.RandomState(345).choice(len(held), cfg["queries"], replace=False)
    search_outcomes=[]
    for query_number, idx in enumerate(query_indices):
        np.random.seed(int(np.random.SeedSequence([345, 0, query_number, 801]).generate_state(1)[0]))
        query_start=held[idx]; target=1-int(world.model.predict_crisp(query_start)[0])
        engine=d.GrowingSpheresExplainer(world.columns, [], world.columns, [], world.columns,
               world.model.predict_crisp, target_proba=.5, max_iter=100, n_search_samples=100, p_norm=2, step=.1)
        base=engine.generate(query_start)
        base=None if not np.isfinite(base).all() else base
        robust=None
        if base is not None:
            def accepted(points):
                points=np.atleast_2d(points)
                original_valid=world.model.predict_crisp(points)==target
                votes=np.sum([model.predict_crisp(points)==target for model in ensemble],axis=0)
                valid=original_valid & (np.array([s.beta_lower(int(v),len(ensemble),.95) for v in votes]) >= .8)
                return valid.astype(int)
            robust=base if accepted(base)[0] else d.GrowingSpheresExplainer(world.columns, [], world.columns, [], world.columns,
                accepted, target_proba=.5, max_iter=100, n_search_samples=100, p_norm=2, step=.1).generate(base)
            if robust is not None and not np.isfinite(robust).all(): robust=None
        search_outcomes.append(dict(base_success=bool(base is not None), robust_success=bool(robust is not None)))
    search_elapsed=time.perf_counter()-search_started
    payload=dict(config=cfg,world=world.meta,elapsed_s=time.perf_counter()-start,
        smoke_model_elapsed_s=model_elapsed,
        smoke_search_elapsed_s=search_elapsed, smoke_search_outcomes=search_outcomes,
        smoke_width=dict(reference_hard_disagreement=disagreement))
    # Manifest values may include NumPy scalars from external libraries.
    payload=json.loads(json.dumps(payload, default=lambda v: v.tolist() if isinstance(v,np.ndarray) else v.item()))
    d.save_json(folder/"manifest.json",payload)
    return time.perf_counter()-start


if __name__ == "__main__":
    parser=argparse.ArgumentParser(); parser.add_argument("--smoke",action="store_true")
    args=parser.parse_args(); cfg=settings(args.smoke)
    static_no_future_leakage()
    if args.smoke:
        print(run_smoke(cfg))
