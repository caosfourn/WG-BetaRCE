"""Frozen Phase A. Only the main/extension commands construct evaluation data."""
import argparse
import hashlib
import itertools
import json
import os
import time
import traceback
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'results/stage2p5'
CACHE = OUT/'phase_a_v3'
DESIGN = '746b88814fdf086b50dead4d91b1c2070193f28e422a8605082486d8fce8afa1'
PREREG = '53ab45750b129dd6a47e0a4a5ebcf1964c0b11189035871feb5246a721595745'
GRID = {'wine_quality': {'boundary_normal':[.0226,.0335,.0502], 'random':[.109,.1669]},
        'fico': {'boundary_normal':[.1059,.1344,.1846], 'random':[.9863]}}
SETTINGS = [(32,.8),(64,.9)]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def frozen():
    if (digest(OUT/'phase_a_design_v3.md'),digest(OUT/'PREREG.md')) != (DESIGN,PREREG):
        raise RuntimeError('Frozen documents changed')


def tasks(seeds):
    for ds,grid in GRID.items():
        cells = [('control',0)] + [(d,t) for d,ts in grid.items() for t in ts]
        yield from ((ds,f,s,d,t) for f,s,(d,t) in itertools.product(range(3),seeds,cells))


def folder(job):
    ds,f,s,d,t=job
    return CACHE/ds/str(f)/str(s)/d/str(t)


def save(path,value):
    tmp=path.with_suffix('.partial')
    tmp.write_text(json.dumps(value,allow_nan=False),encoding='utf8')
    os.replace(tmp,path)


def shift(x,ids,t,u):
    return (x.copy() if t==0 else x+t*u), ids.copy()


def future(t,grid,z):
    raw=float(t*np.exp(z))
    return raw,float(np.clip(raw,min(grid),max(grid)))


def cohort(x,seed):
    rng=np.random.RandomState(seed)
    rng.choice(100,30,replace=False)
    return rng.choice(len(x),30,replace=False)


def guard(ba,pos):
    return bool(ba>.6 and .05<=pos<=.95)


def disjoint(models):
    for values in ([id(m) for m in models],[m.identity for m in models],[m.checkpoint_id for m in models]):
        if len(set(values))!=len(values):
            raise ValueError('Model role overlap')


def summarize(rows,k,delta):
    base=[r for r in rows if r['base'] is not None]
    cert=[r for r in base if r[str(k)] is not None]
    return dict(n=len(rows),base=len(base),cert=len(cert),
                rate=len(cert)/len(base) if base else None,
                cov=float(np.mean([r[str(k)]/25>=delta for r in cert])) if cert else None,
                v=float(np.mean([r[str(k)]/25 for r in cert])) if cert else None,
                e2e=float(np.mean([(r[str(k)] if r[str(k)] is not None else r['base'])/25 for r in base])) if base else None)


def worker(job):
    import joblib
    import torch
    import stage2p5 as p
    from sklearn.metrics import balanced_accuracy_score
    ds,f,s,d,t=job
    loc=folder(job)
    loc.mkdir(parents=True,exist_ok=True)
    if (loc/'done.json').exists():
        return
    start=time.monotonic()
    try:
        torch.set_num_threads(1)
        cfg=p.settings(False)
        manifest=dict(job=job,design_sha256=DESIGN,prereg_sha256=PREREG,config=cfg,
                      runner=digest(Path(__file__)),analysis=digest(Path(__file__).with_name('phase_a_stats_v3.py')),
                      data_sha256=digest(ROOT/f'data/{ds}.csv'))
        mp=loc/'manifest.json'
        if mp.exists() and json.loads(mp.read_text())!=json.loads(json.dumps(manifest)):
            raise RuntimeError('Manifest mismatch')
        save(mp,manifest)
        prep=p.d.DatasetPreprocessor(p.d.Dataset(ds),random_state=345,cross_validation_folds=3,fold_idx=f,one_hot=True)
        train,test,y,yt=prep.get_data()
        x=train.to_numpy(float)
        y=np.asarray(y)
        perm=np.random.RandomState(42).permutation(len(x))
        tr,va=np.split(perm,[int(.8*len(x))])
        code=int.from_bytes(hashlib.sha256(repr(job).encode()).digest()[:4],'little')
        def rng(role,i=0):
            return np.random.default_rng([s,f,code,role,i])
        def model(name,data,ix,seed):
            return p.cached(loc,name,lambda:p.s.train('NN',data[ix],y[ix],data[va],y[va],seed,0))
        prelim=model('generation',x,tr,42) if d=='boundary_normal' else None
        u=p.draw_direction(d,x,prelim,rng(1)) if t else None
        x1,ids=shift(x,train.index.to_numpy(),t,u)
        held,hids=shift(test.to_numpy(float),test.index.to_numpy(),t,u)
        m=model('M',x1,tr,42)
        prob=m.predict_proba(held)
        ba=float(balanced_accuracy_score(yt,prob>.5))
        pos=float(np.mean(prob>.5))
        passed=guard(ba,pos)
        raw,t2=future(t,GRID[ds][d],rng(2).normal(0,.5)) if t else (0.,0.)
        u2=p.draw_direction(d,x1,m,rng(3)) if t else None
        indices=cohort(held,s)
        points=[]
        pool=[]
        if passed:
            pool=[model(f'pool/{i}',x1,rng(4,i).choice(tr,len(tr)),42) for i in range(100)]
            order=rng(5).permutation(100)
            cols=list(train.columns)
            def search(pt,pred):
                z=p.d.GrowingSpheresExplainer(cols,[],cols,[],cols,pred,.5,100,100,2,.1).generate(pt)
                return None if z is None or not np.isfinite(z).all() else np.asarray(z).reshape(-1)
            for idx in indices:
                pt=held[idx]
                target=int(prob[idx]<=.5)
                np.random.seed(int(rng(6,int(idx)).integers(2**31)))
                base=search(pt,m.predict_crisp)
                point={'id':int(hids[idx]),'target':target,'base':base}
                for k,delta in SETTINGS:
                    lut=p.d.bounds(k,.95)>=delta
                    def accept(z):
                        z=np.atleast_2d(z)
                        votes=np.sum([pool[i].predict_crisp(z)==target for i in order[:k]],axis=0)
                        return ((m.predict_crisp(z)==target)&lut[votes]).astype(int)
                    np.random.seed(int(rng(6+k,int(idx)).integers(2**31)))
                    point[str(k)]=None if base is None else (base if accept(base)[0] else search(base,accept))
                points.append(point)
        def score(mag,role):
            x2,_=shift(x1,ids,mag,u2)
            refs=[model(f'{role}/{i}',x2,tr,int(rng(8,i).integers(100,2**31))) for i in range(25)]
            disjoint([m,*pool,*refs])
            rp=np.stack([ref.predict_proba(held) for ref in refs])
            rows=[]
            for point in points:
                row=dict(id=point['id'],target=point['target'])
                for key in ('base','32','64'):
                    z=point[key]
                    row[key]=None if z is None else sum(int(ref.predict_crisp(z)[0]==point['target']) for ref in refs)
                rows.append(row)
            return dict(width=float(np.mean((rp>.5)!=(prob>.5))),mae=float(np.mean(abs(rp-prob))),
                        rows=rows,metrics={str(k):summarize(rows,k,delta) for k,delta in SETTINGS})
        result=dict(job=job,guard=passed,ba=ba,pos=pos,raw=raw,tau1=t2,primary=score(t2,'ref'),
                    cohort_ids=hids[indices].tolist(),epsilon_data=t*t,
                    draws=order.tolist() if passed else [],search_points=[
                        {k:(v.tolist() if isinstance(v,np.ndarray) else v) for k,v in pt.items()}
                        for pt in points])
        if s==352:
            result['oracle']=result['primary'] if t2==t else score(t,'oracle')
        result['elapsed']=time.monotonic()-start
        save(loc/'done.json',result)
        (loc/'world.log').open('a').write('completed\n')
    except Exception:
        with (loc/'world.log').open('a') as log:
            traceback.print_exc(file=log)
        raise


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=['main','extension','analysis','progress'])
    mode=parser.parse_args().mode
    frozen()
    seeds=range(352,362)
    if mode=='progress':
        extended=(CACHE/'extension.started').exists()
        for ds in GRID:
            expected=[folder(j)/'done.json' for j in tasks(range(352,367 if extended else 362)) if j[0]==ds]
            times=[json.loads(q.read_text())['elapsed'] for q in expected if q.exists()]
            eta=f'{(len(expected)-len(times))*np.mean(times)/6/60:.1f} min' if times else 'pending'
            print(f'{ds} {len(times)}/{len(expected)} ETA {eta}')
        return
    import phase_a_stats_v3 as stats
    if mode=='analysis':
        stats.report(range(352,367) if (CACHE/'extension.started').exists() else seeds)
        return
    if mode=='extension':
        if stats.report(seeds,quiet=True)!='INCONCLUSIVE':
            raise SystemExit('Extension requires first-look INCONCLUSIVE')
        (CACHE/'extension.started').touch()
        seeds=range(362,367)
    with ProcessPoolExecutor(max_workers=6) as executor:
        list(executor.map(worker,tasks(seeds)))


if __name__=='__main__':
    main()
