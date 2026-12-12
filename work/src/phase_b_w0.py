"""Wine B0 adapter copied from the frozen HELOC B0 runner. Dataset-specific changes:
use the approved middle current levels, preserve the original future clipping range,
use Wine config, checkpoint namespace, matched diagnostic and world counts."""
import argparse
import json
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import phase_a_v3 as a

OUT = a.OUT / 'phase_b_v3_1' / 'Wine_B0'
DESIGN = '0de4bde78dfa32d31f1d284bc9bbab0f2c2f8b9995d5c40e5c801a6d5961f525'
GRID = {'boundary_normal':[.0335], 'random':[.1669]}
KAPPAS = (1, 4, 16, 64)
MEDIAN_EPS = float(np.median([tau**2 for levels in GRID.values() for tau in levels]))


def jobs():
    return [j for j in a.tasks(range(400, 402)) if j[0] == 'wine_quality' and (not j[-1] or j[-1] in GRID[j[3]])]


def directory(job):
    return OUT.joinpath(*(str(v) for v in job[1:]))


def arms(job):
    _, fold, seed, direction, tau = job
    yield 'bootstrap', 0, False
    if tau:
        for arm in ('full', 'const', 'trans'):
            for kappa in (*KAPPAS, 256) if arm == 'trans' else KAPPAS:
                yield arm, kappa, False
                if (arm, fold, seed, direction, tau) == ('trans', 0, 400, 'boundary_normal', .0335):
                    yield arm, kappa, True


def perturb(x, arm, budget, rng):
    shape = x.shape[1:] if arm == 'trans' else x.shape
    noise = rng.normal(size=shape)
    energy = np.mean(np.sum(noise**2, axis=-1))
    return x + noise * np.sqrt(budget / energy)


def worker(job):
    import torch
    import stage2p5 as p
    from sklearn.metrics import balanced_accuracy_score

    torch.set_num_threads(1)
    ds, fold, seed, direction, tau = job
    loc = directory(job)
    loc.mkdir(parents=True, exist_ok=True)
    cfg = p.settings(False)
    config_path = a.ROOT/'work/configs/phase_b_w0.yaml'
    bcfg = p.yaml.safe_load(config_path.read_text())
    if bcfg['directions'] != GRID or bcfg['certification'] != [list(x) for x in a.SETTINGS]:
        raise ValueError('B0 configuration disagrees with frozen world/search grid')
    manifest = dict(job=list(job), config=cfg, design=DESIGN,
                    b0_config=bcfg,b0_config_sha256=a.digest(config_path),
                    amendment=a.digest(a.OUT/'PREREG_A3.md'), runner=a.digest(Path(__file__)),
                    parent_runner=a.digest(Path(a.__file__)), median_epsilon=MEDIAN_EPS,
                    samplers=list(arms(job)), settings=a.SETTINGS)
    manifest = json.loads(json.dumps(manifest))
    mp = loc/'manifest.json'
    if mp.exists() and json.loads(mp.read_text()) != manifest:
        raise ValueError(f'Cache provenance mismatch: {loc}')
    a.save(mp, manifest)
    if (loc/'done.json').exists():
        return
    prep = p.d.DatasetPreprocessor(p.d.Dataset(ds), random_state=345,
             cross_validation_folds=3, fold_idx=fold, one_hot=True)
    train, test, y, yt = prep.get_data()
    x, held, y = train.to_numpy(float), test.to_numpy(float), np.asarray(y)
    tr, va = np.split(np.random.RandomState(42).permutation(len(x)), [int(.8*len(x))])
    code = int.from_bytes(a.hashlib.sha256(repr(job).encode()).digest()[:4], 'little')
    def rng(role, *parts):
        return np.random.default_rng([seed, fold, code, role, *parts])
    def fit(name, data, ix, init, validation=None):
        valid = data if validation is None else validation
        def produce():
            from unittest.mock import patch
            cls = p.d.CorrectedMLP
            original = cls.eval
            def count_epoch(model):
                if getattr(model, '_inside_fit', False):
                    model.validation_epochs = getattr(model, 'validation_epochs', 0) + 1
                return original(model)
            with patch.object(cls, 'eval', count_epoch):
                return p.s.train('NN', data[ix], y[ix], valid[va], y[va], init, 0)
        return p.cached(loc, name, produce)
    pre = fit('generation', x, tr, 42) if direction == 'boundary_normal' else None
    u = p.draw_direction(direction, x, pre, rng(1)) if tau else np.zeros(x.shape[1])
    current, held = x + tau*u, held + tau*u
    m = fit('M', current, tr, 42)
    pred = m.predict_crisp(held).reshape(-1)
    ba, pos = float(balanced_accuracy_score(yt, pred)), float(pred.mean())
    world = dict(job=job, ba=ba, pos=pos, guard=a.guard(ba, pos), epsilon=tau*tau)
    if not world['guard']:
        a.save(loc/'done.json', world)
        return
    normal = p.draw_direction(direction, current, m, rng(3)) if tau else u
    raw, future = a.future(tau, a.GRID[ds][direction], rng(2).normal(0,.5)) if tau else (0.,0.)
    x2 = current + future*normal
    refs = [fit(f'ref/{i}', x2, tr, int(rng(8,i).integers(100,2**31))) for i in range(25)]
    world.update(raw_tau1=raw, tau1=future, future_direction=normal.tolist(),
                 ref_held_width=float(np.mean([r.predict_crisp(held).reshape(-1)!=pred for r in refs])))
    cols = list(train.columns)
    def search(x0, predicate):
        z = p.d.GrowingSpheresExplainer(cols,[],cols,[],cols,predicate,.5,100,100,2,.1).generate(x0)
        return None if z is None or not np.isfinite(z).all() else np.asarray(z).reshape(-1)
    def votes(models, z, target):
        return np.sum([r.predict_crisp(z).reshape(-1)==target for r in models], axis=0)
    basepath = loc/'base.json'
    if not basepath.exists():
        rows = []
        for idx in a.cohort(held,seed):
            target = 1-int(pred[idx])
            np.random.seed(int(rng(6,int(idx)).integers(2**31)))
            start = time.perf_counter()
            z = search(held[idx],m.predict_crisp)
            elapsed = time.perf_counter()-start
            rows.append(dict(idx=int(idx), id=int(test.index[idx]), target=target,
                        z=None if z is None else z.tolist(), seconds=elapsed,
                        ref=None if z is None else int(votes(refs,z,target)[0])))
        a.save(basepath, rows)
    rows = json.loads(basepath.read_text())
    for arm,kappa,train_only in arms(job):
        key = f'{arm}_{kappa}_' + ('train' if train_only else 'joint')
        dest = loc/(key+'.json')
        if dest.exists():
            continue
        if arm == 'bootstrap':
            pool = [fit(f'bootstrap/{i}',current,rng(4,i).choice(tr,len(tr)),42) for i in range(100)]
            pool = [pool[i] for i in rng(5).permutation(100)]
        else:
            role = {'full':20,'const':21,'trans':22}[arm]
            budget = kappa*(MEDIAN_EPS if arm=='const' else tau*tau)
            pool = []
            for i in range(64):
                shifted = perturb(current,arm,budget,rng(role,kappa,i,0))
                init = int(rng(role,kappa,i,1).integers(100,2**31))
                pool.append(fit(f'{key}/{i}',shifted,tr,init,current if train_only else None))
        a.disjoint([m,*pool,*refs])
        a.save(loc/(key+'_epochs.json'),[model.validation_epochs for model in pool])
        records = []
        settings = list(a.SETTINGS)
        if arm=='bootstrap' and tau:
            settings += [(64,.95),(100,.95)]
        for k,delta in settings:
            members = pool[:k]
            lut = p.d.bounds(k,.95)>=delta
            held_width = float(np.mean([r.predict_crisp(held).reshape(-1)!=pred for r in members]))
            for row in rows:
                rec = dict(idx=row['idx'], k=k, delta=delta, held_width=held_width, z=None)
                if row['z'] is not None:
                    base = np.array(row['z'])
                    target = row['target']
                    def accept(z):
                        return ((m.predict_crisp(z).reshape(-1)==target) & lut[votes(members,z,target)]).astype(int)
                    np.random.seed(int(rng(6+k,row['idx']).integers(2**31)))
                    start = time.perf_counter()
                    z = base if accept(base)[0] else search(base,accept)
                    rec.update(seconds=time.perf_counter()-start,base_votes=int(votes(members,base,target)[0]))
                    if z is not None:
                        if not accept(z)[0]:
                            raise ValueError('GS returned a point outside acceptance predicate')
                        rec.update(z=z.tolist(),distance=float(abs(z-base).sum()),
                                   votes=int(votes(members,z,target)[0]),ref=int(votes(refs,z,target)[0]))
                records.append(rec)
        a.save(dest,records)
        print(f'{job} {key} complete',flush=True)
    a.save(loc/'done.json',world)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=['check','run','progress'])
    mode = parser.parse_args().mode
    a.frozen()
    if a.digest(a.OUT/'phase_b_A3_draft_v3_1.md') != DESIGN:
        raise ValueError('Approved design changed')
    planned = jobs()
    assert len(planned)==len(set(planned))==18
    assert sum(diag for j in planned for _,_,diag in arms(j))==5
    for arm in ('full','trans'):
        x = np.zeros((32,5))
        z = perturb(x,arm,.03,np.random.default_rng(5))
        np.testing.assert_allclose(np.mean((z*z).sum(axis=1)),.03)
        if arm=='trans':
            assert np.all(z==z[0])
    if mode=='check':
        print('PASS: frozen design, 18 unique Wine B0 worlds, five matched diagnostics, shift budgets')
    elif mode=='progress':
        print(f"Wine B0: {sum((directory(j)/'done.json').exists() for j in planned)}/18")
    else:
        with ProcessPoolExecutor(max_workers=6) as executor:
            list(executor.map(worker,planned))


if __name__=='__main__':
    main()
