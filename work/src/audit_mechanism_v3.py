"""Read-only Phase A inputs. Run one dataset/fold per invocation, then summarize."""
import csv
import gzip
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from phase_a_v3 import OUT, SETTINGS, folder, tasks, frozen

DEST = OUT / 'mechanism_v3'


def shard(ds, fold):
    import joblib
    import torch
    import stage2p5 as p
    torch.set_num_threads(1)
    prep = p.d.DatasetPreprocessor(p.d.Dataset(ds), random_state=345, cross_validation_folds=3,
                                   fold_idx=fold, one_hot=True)
    x = prep.get_data()[0].to_numpy(float)
    rows = []
    for job in tasks(range(352,362)):
        dataset,f,seed,d,t = job
        if (dataset,f)!=(ds,fold): continue
        loc = folder(job)
        data = json.loads((loc/'done.json').read_text())
        m = joblib.load(loc/'M/model.joblib').eval()
        code = int.from_bytes(hashlib.sha256(repr(job).encode()).digest()[:4],'little')
        rng = lambda role: np.random.default_rng([seed,f,code,role,0])
        if t:
            pre = joblib.load(loc/'generation/model.joblib') if d=='boundary_normal' else None
            u0 = p.draw_direction(d,x,pre,rng(1))
            u1 = p.draw_direction(d,x+t*u0,m,rng(3))
        else:
            u1 = np.zeros(x.shape[1])
        for k,delta in SETTINGS:
            pairs = [(pt,v) for pt,v in zip(data['search_points'],data['primary']['rows'])
                     if pt[str(k)] is not None]
            if not pairs: continue
            zz = torch.tensor([pt[str(k)] for pt,_ in pairs],dtype=torch.float32,requires_grad=True)
            assert isinstance(m.layers[-1],torch.nn.Sigmoid)
            logit=zz
            for layer in list(m.layers)[:-1]: logit=layer(logit)
            sign=torch.tensor([2*pt['target']-1 for pt,_ in pairs])
            signed=logit.flatten()*sign
            grad=torch.autograd.grad(signed.sum(),zz)[0].detach().numpy()
            for (pt,v),g,h in zip(pairs,grad,signed.detach().tolist()):
                assert pt['id']==v['id'] and h>=-1e-5
                norm=float(np.linalg.norm(g))
                normal=g/norm if norm else None
                margin=h/norm if norm else None
                s=float(data['tau1']*(u1@normal)) if norm else None
                rows.append(dict(dataset=ds,fold=f,seed=seed,direction=d,tau=t,k=k,id=pt['id'],
                                 margin=margin,normal=None if normal is None else normal.tolist(),s=s,
                                 target=pt['target'],votes=v[str(k)],invalid=1-v[str(k)]/25,
                                 coverage=int(v[str(k)]/25>=delta),held=data['primary']['width']))
    with gzip.open(DEST/f'{ds}_{fold}.json.gz','xt',encoding='utf8') as h: json.dump(rows,h)


def summarize():
    import pandas as pd
    from phase_a_stats_v3 import boot,holm
    frames=[]
    for ds in ('fico','wine_quality'):
        for f in range(3):
            with gzip.open(DEST/f'{ds}_{f}.json.gz','rt') as h: frames.extend(json.load(h))
    df=pd.DataFrame(frames)
    df['ratio_s']=df.s/df.margin
    df['geo_cov']=(df.s<df.margin).where(df.margin.notna()).astype(float)
    keys=['dataset','fold','seed','direction','tau','k']
    w=df.groupby(keys).agg(n=('votes','size'),cov=('coverage','mean'),geo=('geo_cov','mean'),
                            local=('invalid','mean'),held=('held','first')).reset_index()
    w['width_ratio']=w.local/w.held.replace(0,np.nan)
    c=w[w.direction=='control'][['dataset','fold','seed','k','cov','geo']]
    w=w.merge(c,on=['dataset','fold','seed','k'],suffixes=('','_zero'))
    for col in ['cov','geo']: w[col+'_drop']=w[col+'_zero']-w[col]
    w.to_csv(DEST/'world_width_geometry.csv',index=False)
    print(w.groupby(['dataset','direction','k'])[['cov_drop','geo_drop','local','held','width_ratio']].mean().round(3))
    bins=[-np.inf,0,.5,1,2,np.inf]
    df['bin']=pd.cut(df.ratio_s,bins,right=False)
    curve=df.groupby(['dataset','direction','k','bin'],observed=True).agg(n=('votes','size'),invalid=('invalid','mean'),coverage=('coverage','mean'))
    curve.to_csv(DEST/'invalid_curve.csv')
    print('CFEs',len(df),'undefined geometry/ratio',df.margin.isna().sum(),df.ratio_s.isna().sum())
    print(df[df.direction!='control'].groupby('bin',observed=True).invalid.agg(['size','mean']))
    records=[]
    for job in tasks(range(352,362)):
        ds,f,seed,d,t=job
        r=json.loads((folder(job)/'done.json').read_text())
        for k,_ in SETTINGS:
            records.append(dict(dataset=ds,fold=f,seed=seed,direction=d,tau=t,k=k,
                                raw=r['raw'],tau1=r['tau1'],**r['primary']['metrics'][str(k)]))
    z=pd.DataFrame(records)
    ctrl=z[z.direction=='control']
    print('control',ctrl.groupby(['dataset','k']).cov if False else ctrl.groupby(['dataset','k'])[['cov','rate']].mean())
    z=z[z.direction!='control'].merge(ctrl[['dataset','fold','seed','k','cov','rate']],on=['dataset','fold','seed','k'],suffixes=('','_zero'))
    ix=np.random.default_rng(20261205).integers(10,size=(50000,3,10))
    out=[]
    from phase_a_v3 import GRID
    for (ds,d,t,k),g in z.groupby(['dataset','direction','tau','k']):
        g=g.sort_values(['fold','seed'])
        lo,hi=min(GRID[ds][d]),max(GRID[ds][d])
        row=dict(dataset=ds,direction=d,tau=t,k=k,clip_lower_only=((g.tau1==lo)&(lo!=hi)).mean(),
                 clip_upper_only=((g.tau1==hi)&(lo!=hi)).mean(),both=float(lo==hi))
        for field,null in [('cov',.03),('rate',0)]:
            diff=(g[field+'_zero']-g[field]).to_numpy().reshape(3,10)
            est=np.nanmean(diff)
            draws=boot(diff,ix)
            row.update({field:est,field+'_n':int(np.isfinite(diff).sum()),field+'_p':
                        (1+np.sum(draws-est>=est-null))/(1+np.isfinite(draws).sum()) if np.nanstd(draws)>1e-12 else 1.})
            if field=='cov':
                row.update({f'fold_{i}':v for i,v in enumerate(np.nanmean(diff,axis=1))})
        out.append(row)
    table=pd.DataFrame(out)
    for field in ['cov','rate']:table[field+'_holm']=holm(table[field+'_p'])
    print(table.round(4).to_string(index=False))
    table.to_csv(DEST/'paired_checks.csv',index=False)


if __name__=='__main__':
    frozen()
    DEST.mkdir(exist_ok=True)
    if len(sys.argv)==3: shard(sys.argv[1],int(sys.argv[2]))
    else: summarize()
