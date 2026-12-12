"""Stage 3 instrumentation smoke: replay vendor GS, score only after search."""
import argparse
import hashlib
import json
import time
from pathlib import Path
import numpy as np
from scipy.stats import beta
from sklearn.neighbors import NearestNeighbors
import phase_b_w1 as b
from stage3_metrics import assert_model_roles,summarize


def run(mode):
    import stage2p5 as p
    p.torch.set_num_threads(1)
    config_path=b.a.ROOT/'work/configs/stage3_smoke.yaml'
    cfg=p.yaml.safe_load(config_path.read_text())
    ds,f,s,d,t=[cfg[key] for key in ('dataset','fold','seed','direction','tau')]
    job=(ds,f,s,d,t)
    loc=b.directory(job)
    get=lambda filename:json.loads((loc/filename).read_text())
    meta=get('manifest.json')
    assert meta['runner']==b.a.digest(Path(b.__file__)) and meta['design']==b.DESIGN
    cached_base=get('base.json')[:cfg['queries']]
    k,alpha,delta=cfg['k'],cfg['alpha'],cfg['delta']
    expected={r['idx']:r for r in get(cfg['arm']+'.json') if (r['k'],r['delta'])==(k,delta)}
    prep=p.d.DatasetPreprocessor(p.d.Dataset(ds),random_state=345,cross_validation_folds=3,fold_idx=f,one_hot=True)
    train,test,y,_=prep.get_data()
    x=train.to_numpy(float); y=np.asarray(y); cols=list(train.columns)
    code=int.from_bytes(hashlib.sha256(repr(job).encode()).digest()[:4],'little')
    rng=lambda role,*parts:np.random.default_rng([s,f,code,role,*parts])
    current_shift=t*p.draw_direction(d,x,None,rng(1))
    current=x+current_shift
    held=test.to_numpy(float)+current_shift
    world=get('done.json')
    future=current+world['tau1']*np.array(world['future_direction'])
    tr,va=np.split(np.random.RandomState(42).permutation(len(x)),[int(.8*len(x))])
    train_hash=hashlib.sha256(future[tr].tobytes()).hexdigest()
    out=b.a.ROOT/'results/stage3/smoke'
    out.mkdir(parents=True,exist_ok=True)
    config_hash=b.a.digest(config_path)
    manifest=dict(config=cfg,config_sha256=config_hash,commit=meta['config']['commit'],
                  code=b.a.digest(Path(__file__)),metrics=b.a.digest(Path(__file__).with_name('stage3_metrics.py')),
                  parent=b.a.digest(loc/'manifest.json'),future_train_sha256=train_hash)
    key=hashlib.sha256(json.dumps(manifest,sort_keys=True).encode()).hexdigest()
    out=out/key
    out.mkdir(exist_ok=True)
    b.a.save(out/'manifest.json',manifest)
    load=lambda role:p.joblib.load(loc/role/'model.joblib')
    m=load('M')
    cert=[load(f"{cfg['arm']}/{i}") for i in range(k)]
    nn=NearestNeighbors(n_neighbors=cfg['neighbors']).fit(current)
    selected=[]; times=[]; counts=[]
    lut=p.d.bounds(k,alpha)>=delta
    def search(point,predict):
        z=p.d.GrowingSpheresExplainer(cols,[],cols,[],cols,predict,.5,100,100,2,.1).generate(point)
        return None if z is None or not np.isfinite(z).all() else np.asarray(z).reshape(-1)
    for row in cached_base:
        idx=row['idx']; target=row['target']; q=held[idx]
        assert int(test.index[idx])==row['id']
        count={'base_original':0,'robust_original':0,'cert':0}
        def original(z):
            count['base_original']+=len(np.atleast_2d(z))
            return m.predict_crisp(z)
        def accept(z):
            n=len(np.atleast_2d(z))
            count['robust_original']+=n; count['cert']+=k*n
            votes=np.sum([model.predict_crisp(z)==target for model in cert],axis=0)
            return ((m.predict_crisp(z)==target)&lut[votes]).astype(int)
        np.random.seed(int(rng(6,idx).integers(2**31)))
        start=time.perf_counter()
        base=search(q,original)
        base_time=time.perf_counter()-start
        np.random.seed(int(rng(6+k,idx).integers(2**31)))
        start=time.perf_counter()
        z=None if base is None else (base if accept(base)[0] else search(base,accept))
        times.append([base_time,time.perf_counter()-start]); counts.append(count)
        for value,record in [(base,row),(z,expected[idx])]:
            assert (value is None)==(record['z'] is None)
            if value is not None:
                np.testing.assert_allclose(value,record['z'],rtol=0,atol=1e-10)
        selected.append((q,base,z))
    refs=[load(f'ref/{i}') for i in range(cfg['cached_eval'])]
    goal=cfg['full_eval'] if mode=='full' else len(refs)
    for i in range(goal):
        init=int(rng(cfg['role_streams']['eval'],i).integers(100,2**31))
        if i>=len(refs):
            def produce():
                begin=time.perf_counter()
                model=p.s.train('NN',future[tr],y[tr],future[va],y[va],init,0)
                model.build_seconds=time.perf_counter()-begin
                return model
            refs.append(p.cached(out,f'eval/{i}',produce))
        assert refs[i].identity[0]==init and refs[i].identity[-1]==train_hash
    assert_model_roles(dict(guide=[],cert=cert,eval=refs),cfg['role_streams'],min_eval=goal)
    b.a.disjoint([m,*cert,*refs])
    bases=[]; results=[]; details=[]; bins={}
    for i,(q,base,z) in enumerate(selected):
        row=cached_base[i]; target=row['target']; idx=row['idx']
        def score(point,old):
            if point is None: return None
            votes=[int(model.predict_crisp(point)[0]==target) for model in refs]
            assert sum(votes[:25])==old
            return sum(votes)
        base_hits=score(base,row['ref'])
        hits=score(z,expected[idx].get('ref'))
        cert_hits=None if z is None else int(sum(model.predict_crisp(z)[0]==target for model in cert))
        bases.append(dict(idx=idx,z=base,ref=base_hits))
        results.append(dict(idx=idx,k=k,delta=delta,z=z,ref=hits,votes=cert_hits))
        detail=dict(idx=idx,base_seconds=times[i][0],robust_seconds=times[i][1],**counts[i],
                    scoring_eval=goal*(int(base is not None)+int(z is not None)),scoring_cert=k*int(z is not None))
        if z is not None:
            assert cert_hits==expected[idx]['votes']
            diff=z-q
            lower=float(beta.ppf(1-alpha,cert_hits+.5,k-cert_hits+.5))
            bins.setdefault(cert_hits,[]).append(hits/goal)
            detail.update(proximity_l1=float(abs(diff).sum()),proximity_l2=float(np.linalg.norm(diff)),
                          sparsity_count=int(np.count_nonzero(diff)),plausibility=float(nn.kneighbors(z[None,:])[0].mean()),
                          lower=lower,validity=hits/goal)
        details.append(detail)
    metrics=summarize(bases,results,k,delta,goal,alpha)
    curve=[dict(votes=s,n=len(v),observed=np.mean(v),lower=beta.ppf(1-alpha,s+.5,k-s+.5)) for s,v in sorted(bins.items())]
    ece=sum(c['n']*abs(c['observed']-c['lower']) for c in curve)/metrics['cert'] if curve else None
    payload=dict(manifest=manifest,eval_budget=goal,metrics={k:float(v) if np.isfinite(v) else None for k,v in metrics.items()},
                 calibration=curve,ece=ece,queries=details,new_eval_build_seconds=sum(m.build_seconds for m in refs[25:]),
                 historical_construction_seconds=None)
    b.a.save(out/(mode+'.json'),payload)
    print(mode,goal,'evaluation models;',len(details),'replayed queries;',out)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=['preview','full'])
    run(parser.parse_args().mode)
