"""Cache-only Stage 3 comparison on the completed 100-retrain smoke world."""
import hashlib
import json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import beta
from sklearn.neighbors import NearestNeighbors
import stage2p5 as p
import phase_b_w1 as b
from stage3_metrics import assert_model_roles, summarize


def run(job=None,source=None,out=None):
    p.torch.set_num_threads(1)
    root=b.a.ROOT/'results/stage3'
    cfgpath=b.a.ROOT/'work/configs/stage3_smoke.yaml'
    cfg=p.yaml.safe_load(cfgpath.read_text())
    if job is None:
        job=tuple(cfg[key] for key in ('dataset','fold','seed','direction','tau'))
    loc=b.directory(job)
    if source is None:
        matches=[path for path in (root/'smoke').glob('*/full.json')
                 if json.loads(path.read_text())['manifest']['parent']==b.a.digest(loc/'manifest.json')]
        if len(matches)!=1: raise ValueError('Expected one matching completed smoke run')
        source=matches[0]
    manifest=json.loads(source.read_text())['manifest']
    ds,f,s,d,t=job
    train,test,_,_=p.d.DatasetPreprocessor(p.d.Dataset(ds),random_state=345,cross_validation_folds=3,fold_idx=f,one_hot=True).get_data()
    code=int.from_bytes(hashlib.sha256(repr(job).encode()).digest()[:4],'little')
    rng=lambda role:np.random.default_rng([s,f,code,role])
    generation=p.joblib.load(loc/'generation/model.joblib') if d=='boundary_normal' else None
    shift=t*p.draw_direction(d,train.to_numpy(float),generation,rng(1))
    held=test.to_numpy(float)+shift
    nn=NearestNeighbors(n_neighbors=cfg['neighbors']).fit(train.to_numpy(float)+shift)
    refs=[p.joblib.load((loc if i<25 else source.parent)/('ref' if i<25 else 'eval')/str(i)/'model.joblib') for i in range(100)]
    assert all(m.identity[-1]==manifest['future_train_sha256'] for m in refs)
    orig=p.joblib.load(loc/'M/model.joblib')
    base=json.loads((loc/'base.json').read_text())
    targets={r['idx']:r['target'] for r in base}
    def score(rows,models,field,check_prefix=False):
        good=[r for r in rows if r['z'] is not None]
        if not good:return
        points=np.asarray([r['z'] for r in good])
        votes=np.stack([m.predict_crisp(points) for m in models])==np.array([targets[r['idx']] for r in good])
        if check_prefix:np.testing.assert_array_equal(votes[:25].sum(axis=0),[r[field] for r in good])
        for row,n in zip(good,votes.sum(axis=0)):
            if field=='votes':assert row[field]==n
            row[field]=int(n)
    score(base,refs,'ref',True)
    metrics=[]; points=[]; curves=[]
    for arm,stream in [('bootstrap_0_joint',4),('full_1_joint',20),('trans_1_joint',22),('trans_16_joint',22)]:
        records=json.loads((loc/(arm+'.json')).read_text())
        indices=rng(5).permutation(100)[:64] if stream==4 else range(64)
        cert=[p.joblib.load(loc/('bootstrap' if stream==4 else arm)/str(i)/'model.joblib') for i in indices]
        assert_model_roles(dict(guide=[],cert=cert,eval=refs),dict(guide=23,cert=stream,eval=8))
        b.a.disjoint([orig,*cert,*refs])
        for k,delta in b.a.SETTINGS:
            rows=[r for r in records if (r['delta'],r['k'])==(delta,k)]
            score(rows,cert[:k],'votes');score(rows,refs,'ref',True)
            stats=summarize(base,rows,k,delta,100,cfg['alpha'])
            subset=[]
            for q,r in zip(base,rows):
                row=dict(arm=arm,k=k,delta=delta,idx=q['idx'],base_ok=q['z'] is not None,certified=r['z'] is not None,
                         base_seconds=q['seconds'],robust_seconds=r.get('seconds'),base_validity=q['ref']/100 if q['z'] is not None else None)
                if r['z'] is not None:
                    z=np.asarray(r['z']);diff=z-held[q['idx']]
                    row.update(l1=abs(diff).sum(),l2=np.linalg.norm(diff),sparsity=np.count_nonzero(diff),
                        plausibility=nn.kneighbors(z[None,:])[0].mean(),distance=r['distance'],votes=r['votes'],
                        lower=beta.ppf(.05,r['votes']+.5,k-r['votes']+.5),validity=r['ref']/100)
                    subset.append(row)
                points.append(row)
            by=pd.DataFrame(subset,columns=['votes','lower','validity','l1','l2','sparsity','plausibility'])
            ece=0. if subset else np.nan
            for votes,group in by.groupby('votes'):
                bound=group.lower.iloc[0]; observed=group.validity.mean()
                curves.append(dict(arm=arm,k=k,delta=delta,votes=votes,n=len(group),bound=bound,observed=observed))
                ece+=len(group)*abs(bound-observed)/len(by)
            metrics.append(dict(arm=arm,k=k,delta=delta,**stats,ece=ece,**by[['l1','l2','sparsity','plausibility']].mean().to_dict()))
    if out is None: out=root/'matched_wine_world'
    out.mkdir(exist_ok=True)
    for name,rows in [('summary',metrics),('queries',points),('calibration',curves)]:
        pd.DataFrame(rows).to_csv(out/(name+'.csv'),index=False)
    b.a.save(out/'manifest.json',dict(parent=manifest,smoke_sha256=b.a.digest(source),code=b.a.digest(Path(__file__)),
        settings=b.a.SETTINGS,eval_count=len(refs),worlds=1,queries=len(base),guide_count=0))
    print(pd.DataFrame(metrics)[['arm','delta','cert','coverage','er','distance']].to_string(index=False))


if __name__=='__main__':
    run()
