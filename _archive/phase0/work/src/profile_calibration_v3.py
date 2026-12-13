"""Profile search on calibration fold 0 only. Never read future/reference predictions."""
import hashlib
import json
import time
from pathlib import Path

import joblib
import numpy as np
import torch
import stage2p5 as p


def profile(ds, tau):
    cache = p.OUT / "confirm_mapping_v3/e870e6242b32cb2a2aed827afff6724a2ae98c19e7afee6e98e4939de4cfccad"
    folder = cache / ds / "boundary_normal" / str(tau) / "0/350"
    manifest = json.loads((folder / "manifest.json").read_text())
    cfg = manifest["config"]
    key = hashlib.sha256(Path(__file__).read_bytes() + (folder / "manifest.json").read_bytes()).hexdigest()
    dest = p.OUT / "calibration_profile_v3" / key / ds
    dest.mkdir(parents=True, exist_ok=True)
    output = dest / "timing_v3.json"
    if output.exists():
        return json.loads(output.read_text())
    prep = p.d.DatasetPreprocessor(p.d.Dataset(ds), random_state=345, cross_validation_folds=3,
                                   fold_idx=0, one_hot=True)
    train, test, labels, _ = prep.get_data()
    pre = joblib.load(folder / "generation_theta0/model.joblib")
    u = p.draw_direction("boundary_normal", train.to_numpy(float), pre, np.random.default_rng(0))
    x = train.to_numpy(float) + tau*u
    held = test.to_numpy(float) + tau*u
    y = np.asarray(labels)
    order = np.random.RandomState(cfg["validation_seed"]).permutation(len(x))
    cut = int(len(x)*cfg["internal_train_fraction"])
    tr, va = order[:cut], order[cut:]
    model = joblib.load(folder / "M/model.joblib")
    pool, seconds = [], []
    for i in range(64):
        path = dest / f"member_{i}_v3.joblib"
        if not path.exists():
            ix = np.random.default_rng([9561, i]).choice(tr, len(tr), replace=True)
            start = time.perf_counter()
            member = p.s.train("NN", x[ix], y[ix], x[va], y[va], 42, 0)
            record = member, time.perf_counter()-start
            p.d.atomic(path, lambda tmp: joblib.dump(record, tmp))
        member, duration = joblib.load(path)
        pool.append(member)
        seconds.append(duration)
    columns = list(train.columns)
    def search(point, predict):
        engine = p.d.GrowingSpheresExplainer(columns, [], columns, [], columns, predict, .5,
                                             max_iter=100, n_search_samples=100, p_norm=2, step=.1)
        return engine.generate(point)
    timings = []
    for idx in np.random.RandomState(345).choice(len(held), 2, replace=False):
        point = held[idx]
        target = 1-int(model.predict_crisp(point)[0])
        np.random.seed(7000+int(idx))
        start = time.perf_counter()
        base = search(point, model.predict_crisp)
        row = {"row":int(idx), "base_s":time.perf_counter()-start,
               "base_ok":bool(base is not None and np.isfinite(base).all())}
        for k, delta in ((32,.8),(64,.9)):
            allowed = np.array([p.s.beta_lower(v,k,.95)>=delta for v in range(k+1)])
            def accepts(points):
                pts = np.atleast_2d(points)
                votes = np.sum([m.predict_crisp(pts)==target for m in pool[:k]], axis=0)
                return ((model.predict_crisp(pts)==target)&allowed[votes]).astype(int)
            if row["base_ok"]:
                np.random.seed(8000+int(idx)+k)
                start = time.perf_counter()
                robust = base if accepts(base)[0] else search(base, accepts)
                row[f"search_{k}_s"] = time.perf_counter()-start
                row[f"success_{k}"] = bool(robust is not None and np.isfinite(robust).all())
        timings.append(row)
    result = dict(config=cfg, source_key=key, dataset=ds, model_seconds=seconds, queries=timings)
    p.d.save_json(output,result)
    print(output,flush=True)
    return result


if __name__ == "__main__":
    torch.set_num_threads(1)
    total = 0
    for ds, tau, count in (("wine_quality",.0335,90),("fico",.1344,75)):
        data = profile(ds,tau)
        queries = data["queries"]
        if not all(q["base_ok"] for q in queries):
            raise SystemExit("Incomplete robust timing after base failure; gate unresolved")
        search_s = np.mean([q["base_s"]+q["search_32_s"]+q["search_64_s"] for q in queries])
        total += count*(126*np.mean(data["model_seconds"])+30*search_s)
    print(f"Primary Phase A projection (6 workers): {total/21600:.2f} hours; gate 18 hours. "
          "Extrapolation excludes I/O, direction-model and oracle-subset overhead.")
