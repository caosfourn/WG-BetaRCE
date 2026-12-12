"""Protocol D. Derived from Stage 1 wrapper; changes marked D below. Run from any directory with the prepared betarce Python."""
import argparse
import hashlib
import itertools
import json
import os
import random
import subprocess
import sys
import time
import types
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VENDOR = ROOT / "vendor/betarce"
OUT = ROOT / "results/stage1p5"
os.chdir(ROOT)
sys.dont_write_bytecode = True
for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[key] = "1"
sys.path.insert(0, str(VENDOR))

import numpy as np
import pandas as pd
import torch
import yaml
from scipy.stats import beta
from sklearn.model_selection import train_test_split
from sklearn.neighbors import NearestNeighbors
from src.datasets import Dataset, DatasetPreprocessor
from src.classifiers.mlpclassifier import MLPClassifier

# Import only the GS branch. The eager package initializer loads unrelated
# CARLA/TF/CPLEX baselines. All executed search code comes from the vendor.
base_package = types.ModuleType("src.explainers.base")
base_package.__path__ = [str(VENDOR / "src/explainers/base")]
sys.modules[base_package.__name__] = base_package
from src.explainers.base.growingspheres import GrowingSpheresExplainer

class CorrectedMLP(MLPClassifier):
    """B/C training patch. Vendor fit calls forward directly, bypassing hooks."""
    def fit(self, *args, **kwargs):
        self._inside_fit = True
        try:
            return super().fit(*args, **kwargs)
        finally:
            self._inside_fit = False

    def forward(self, x):
        if getattr(self,"_inside_fit",False) and torch.is_grad_enabled() and not self.training:
            self.train()
        return super().forward(x)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def atomic(path, write):
    tmp = path.with_name(path.name + ".partial")
    write(tmp)
    os.replace(tmp, path)

def save_json(path, value):
    atomic(path, lambda p: p.write_text(json.dumps(value, indent=2), encoding="utf8"))

def bounds(k, confidence):
    successes = np.arange(k + 1)
    return beta.ppf(1 - confidence, successes + .5, k - successes + .5)

def draws(protocol, size, seed, k, count):
    if protocol == "D":
        order = np.random.RandomState(seed).permutation(size)
        # D reserves E2 after the original/C role draw, preserving C evaluation IDs.
        return order[:1], order[1:1+k], order[1+k:1+k+count]
    # Same unsorted pool seen by each released sampler; directory ordinal
    # is persisted explicitly to make the selection reproducible.
    return tuple(np.random.RandomState(seed).choice(size, n, replace=False)
                 for n in (1, k, count))

def assert_roles(groups, fingerprints):
    ids = np.concatenate(groups).tolist()
    if len(ids) != len(set(ids)) or len(ids) != len({fingerprints[i] for i in ids}):
        raise ValueError("Overlapping checkpoint IDs or training tuples")

def settings(smoke):
    read = lambda path: yaml.safe_load(path.read_text(encoding="utf8"))
    cfg = read(ROOT / "work/configs/stage1.yaml")
    if smoke:
        cfg.update(read(ROOT / "work/configs/smoke.yaml"))
    cfg["released"] = read(VENDOR / "configs/config_exp.yaml")
    cfg["commit"] = subprocess.check_output(["git","-C",str(VENDOR),"rev-parse","HEAD"], text=True).strip()
    cfg["wrapper_sha256"] = digest(Path(__file__).read_bytes())
    cfg["environment_sha256"] = digest((ROOT / "results/stage1/env.txt").read_bytes())
    cfg["data_sha256"] = {d:digest((ROOT / f"data/{d}.csv").read_bytes())
                          for d in set(cfg["datasets"] + cfg["plot_datasets"])}
    # D has five replicate seeds and no separate figure experiment.
    cfg.update(seeds=[345] if smoke else list(range(345,350)), plot_datasets=[], workers=6)
    if smoke:
        cfg.update(datasets=["diabetes","fico"], scenarios=["Architecture","Bootstrap","Seed"], evaluation_models=30)
    cfg["smoke"] = smoke
    cfg["config_hash"] = digest(json.dumps(cfg, sort_keys=True).encode())
    return cfg

def train_pool(folder, data, cfg, protocol, seed, scenario):
    x, xt, y, yt = data
    released = cfg["released"]
    hp = released["model_hyperparameters"]["neural_network"]
    fixed, base = hp["model_fixed_hyperparameters"], hp["model_base_hyperparameters"]
    size = cfg["pool_corrected"] if protocol == "D" else released["experiments_setup"]["n_pretrain"]
    rng = np.random.RandomState(seed)
    source = rng.permutation(len(x))
    validation = None
    if protocol != "A":
        source, validation = train_test_split(source, train_size=cfg["internal_train_fraction"],
                                              random_state=hp["model_fixed_seed"])
        assert not set(source).intersection(validation)
    model_seeds = np.full(size, hp["model_fixed_seed"])
    boot_seeds = model_seeds.copy()
    if scenario == "Seed":
        model_seeds = rng.choice(1000, size, replace=False)
    if scenario == "Bootstrap":
        boot_seeds = rng.choice(1000, size, replace=False)
    prev = source
    pool, ledger, fingerprints = [], [], []
    for i in range(size):
        depth, width = fixed["hidden_layers"], fixed["neurons_per_layer"]
        population = prev if protocol == "A" else source
        boot = int(boot_seeds[i])
        rows = np.random.RandomState(boot).choice(population, len(population), replace=True)
        # D varies only the named factor.
        if scenario != "Bootstrap":
            rows = source.copy()
        prev = rows
        idx_hash = digest(rows.astype("<i8").tobytes())
        while True:
            if scenario == "Architecture":
                grid = hp["model_hyperparameters_pool"]
                low = grid["neurons_per_layer"]["lower"] if protocol == "A" else cfg["paper_min_width"]
                depth = int(rng.randint(grid["hidden_layers"]["lower"], grid["hidden_layers"]["upper"]+1))
                width = int(rng.randint(low, grid["neurons_per_layer"]["upper"]+1))
            identity = (int(model_seeds[i]), depth, width, idx_hash)
            if protocol != "D" or identity not in fingerprints:
                break
            if scenario != "Architecture":
                raise ValueError("Duplicate training tuple outside architecture sampling")
        fingerprints.append(identity)
        classifier = MLPClassifier if protocol=="A" else CorrectedMLP
        model = classifier(x.shape[1], depth, fixed["activation"], width, identity[0], base["dropout"])
        path = folder / f"model_{i}.pt"
        if not path.exists():
            vx, vy = (xt, yt) if validation is None else (x[validation], y[validation])
            model.fit(x[rows], y[rows], vx, vy, epochs=base["epochs"], lr=base["lr"],
                      batch_size=base["batch_size"], verbose=False)
            atomic(path, lambda p: torch.save(model.state_dict(), p))
        else:
            model.load_state_dict(torch.load(path, weights_only=True))
        model.eval()
        pool.append(model)
        ledger.append(dict(id=i, seed=identity[0], layers=depth, width=width, bootstrap_seed=boot,
                           indices_hash=idx_hash, bootstrap_indices=rows.tolist()))
    save_json(folder/"pool.json", dict(models=ledger, validation=None if validation is None else validation.tolist(),
                                       permutation_seed=seed))
    return pool, fingerprints

def generate(pool, roles, prep, cfg, protocol, seed, deltas, folder, meta):
    orig, cert, evaluation = roles
    # D E2 is measured only after generation.
    check = np.random.RandomState(seed).permutation(len(pool))[63:95]
    model = pool[orig[0]]
    x, xt, _, _ = prep.get_data()
    nn = NearestNeighbors(n_neighbors=cfg["plausibility_neighbors"]).fit(x.to_numpy())
    gs = cfg["released"]["gs"]
    def search(start, predicate):
        cols = list(x.columns)
        engine = GrowingSpheresExplainer(cols, [], cols, [], cols, predicate, **gs)
        result = engine.generate(start)
        return None if not np.isfinite(result).all() else result
    # Replay released global resets at each post-hoc construction. Keep the
    # table stream independent of the separate figure sweep.
    np.random.seed(seed)
    # Hold query rows fixed across protocols despite the larger role pool in C.
    np.random.choice(cfg["released"]["experiments_setup"]["n_pretrain"], len(evaluation), replace=False)
    query_ids = np.random.choice(len(xt), cfg["queries"], replace=False)
    k = len(cert)
    confidence = (cfg["released"]["betarob"]["pool_hps"]["beta"][0]
                  if protocol == "A" else cfg["corrected_confidence"])
    lower = bounds(k, confidence)
    ci = beta.interval(cfg["figure_central_mass"], np.arange(k+1)+.5, k-np.arange(k+1)+.5)
    def votes(points):
        points = np.atleast_2d(points)
        # Upstream's certifier calls predict_crisp on each row. Preserve
        # scalar predictions around the decision boundary when batching.
        total = np.zeros(len(points), dtype=int)
        for i in cert:
            prob = pool[i].predict_proba(points)
            near = np.flatnonzero(abs(prob-.5) < 1e-4) if len(points)>1 else []
            for j in near:
                prob[j] = pool[i].predict_proba(points[j])[0]
            total += (prob > .5)
        return total if target else k-total
    for q, idx in enumerate(query_ids):
        path = folder / f"query_{q}.csv"
        rng_path = folder / f"rng_{q}.json"
        if path.exists() and rng_path.exists():
            state = json.loads(rng_path.read_text())
            np.random.set_state(("MT19937", np.array(state[0],dtype="uint32"), *state[1:]))
            continue
        query = xt.iloc[idx].to_numpy()
        target = 1-int(model.predict_crisp(query)[0])
        records = []
        cache = {}
        for j in range(1 if protocol=="D" else len(evaluation)):
            # Repeated deterministic RNG states occur after vendor resets.
            # Memoize exact search inputs and restore their final RNG state.
            state = np.random.get_state()
            key = (state[1].tobytes(), *state[2:])
            if key in cache:
                items, after = cache[key]
                np.random.set_state(after)
            else:
                base = search(query, model.predict_crisp)
                items = [("GS",base,None)]
                if protocol != "D" and base is not None:
                    np.random.seed(seed)
                    np.random.choice(len(pool), k, replace=False)
                for delta in deltas:
                    cf = None
                    if base is not None:
                        def accepted(points):
                            arr = np.atleast_2d(points)
                            valid = model.predict_crisp(arr) == target
                            if valid.any():
                                scores = lower[votes(arr[valid])]
                                valid[valid] = scores > delta if protocol=="A" else scores >= delta
                            return valid.astype(int)
                        cf = base if accepted(base)[0] else search(base, accepted)
                        if cf is not None and not accepted(cf)[0]:
                            cf = None
                    items.append((str(delta),cf,None if cf is None else int(votes(cf)[0])))
                cache[key] = (items,np.random.get_state())
            base = items[0][1]
            for method, cf, s in items:
                row = dict(meta, query=q, row_id=int(xt.index[idx]), method=method,
                           target=target, status="base_failed" if base is None else
                           ("posthoc_failed" if cf is None else "success"))
                if cf is not None:
                    row.update(l1=float(abs(cf-query).sum()), l2=float(np.linalg.norm(cf-query)),
                               plaus=float(nn.kneighbors(cf.reshape(1,-1))[0].mean()),
                               dist=None if method=="GS" else float(abs(cf-base).sum()),
                               cf=json.dumps(cf.tolist()), successes=s,
                               s2=sum(int(pool[i].predict_crisp(cf)[0]==target) for i in check),
                               ci_low=None if s is None else ci[0][s], ci_high=None if s is None else ci[1][s])
                for ei in (evaluation if protocol=="D" else evaluation[j:j+1]):
                    records.append(dict(row, evaluation_id=int(ei),
                                        er=None if cf is None else int(pool[ei].predict_crisp(cf)[0]==target)))
        state = np.random.get_state()
        atomic(path, lambda p: pd.DataFrame(records).to_csv(p,index=False))
        save_json(rng_path,[state[1].tolist(),*state[2:]])

def task(job):
    cfg, protocol, dataset, seed, fold, scenario = job
    torch.set_num_threads(1)
    torch.manual_seed(seed)
    random.seed(seed)
    np.random.seed(seed)
    root = OUT / "smoke" if cfg["smoke"] else OUT
    folder = root / protocol / cfg["config_hash"] / f"{dataset}_{seed}_{fold}_{scenario}"
    folder.mkdir(parents=True, exist_ok=True)
    if (folder/"complete.json").exists():
        return str(folder)
    start = time.perf_counter()
    meta = dict(protocol=protocol, dataset=dataset, seed=seed, fold=fold, scenario=scenario,
                config_hash=cfg["config_hash"],commit=cfg["commit"],neighbors=cfg["plausibility_neighbors"])
    save_json(folder/"manifest.json", dict(meta, config=cfg))
    ds = Dataset(dataset)
    if dataset=="fico" and len(ds)!=2502:
        raise ValueError(f"HELOC row count {len(ds)}")
    prep = DatasetPreprocessor(ds, random_state=cfg["fold_seed"], cross_validation_folds=cfg["folds"],
                               fold_idx=fold, one_hot=True)
    x,xt,y,yt = prep.get_data()
    pool, fingerprints = train_pool(folder,(x.to_numpy(),xt.to_numpy(),y,yt),cfg,protocol,seed,scenario)
    train_seconds = time.perf_counter()-start
    k = cfg["released"]["betarob"]["pool_hps"]["k"][0]
    roles = draws(protocol,len(pool),seed,k,cfg["evaluation_models"])
    if protocol!="D":
        # Vendor samples os.listdir, whose enumeration order is OS dependent.
        filenames = [p for p in os.listdir(folder) if p.startswith("model_") and p.endswith(".pt")]
        ordinals = np.array([int(name[6:-3]) for name in filenames])
        roles = tuple(ordinals[group] for group in roles)
    if protocol=="D":
        check = np.random.RandomState(seed).permutation(len(pool))[63:95]
        assert_roles((*roles,check),fingerprints)
    save_json(folder/"draws.json",dict(original=roles[0].tolist(),cert=roles[1].tolist(),
                                      evaluation=roles[2].tolist(), check=check.tolist(), train_ids=x.index.tolist(),test_ids=xt.index.tolist()))
    with torch.inference_mode():
        for name, deltas in [("table",cfg["table_deltas"]),("figure",cfg["figure_deltas"])]:
            if name=="figure" and (protocol=="A" or dataset not in cfg["plot_datasets"]):
                continue
            if name=="table" and dataset not in cfg["datasets"]:
                continue
            dest = folder/name
            dest.mkdir(exist_ok=True)
            generate(pool,roles,prep,cfg,protocol,seed,deltas,dest,meta)
    elapsed = time.perf_counter()-start
    save_json(folder/"complete.json",dict(meta, elapsed_s=elapsed,train_s=train_seconds))
    print(f"{folder.name} {protocol}: {elapsed:.1f}s",flush=True)
    return str(folder)

def jobs(cfg):
    for proto in "D":
        datasets = list(cfg["datasets"])
        if proto!="A":
            datasets += [d for d in cfg["plot_datasets"] if d not in datasets]
        for ds, seed, fold, scenario in itertools.product(datasets,cfg["seeds"],cfg.get("fold_indices",range(cfg["folds"])),cfg["scenarios"]):
            yield cfg,proto,ds,seed,fold,scenario

if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--workers",type=int)
    args = parser.parse_args()
    cfg = settings(args.smoke)
    with ProcessPoolExecutor(max_workers=args.workers or cfg["workers"]) as executor:
        list(executor.map(task,jobs(cfg)))
