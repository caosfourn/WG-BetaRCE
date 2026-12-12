"""Cache-only HELOC calibration review. Run 'margin' then 'tables'."""
import csv
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import phase_b_h0 as b

OUT = b.OUT.parent/'HELOC_B0_review'
OUT.mkdir(exist_ok=True)


def read(path):
    return json.loads(path.read_text())


def margins():
    import stage2p5 as p
    import torch
    torch.set_num_threads(1)
    out = []
    for j in b.jobs():
        loc = b.directory(j)
        world = read(loc/'done.json')
        if not world['guard'] or not j[-1]:
            continue
        m = p.joblib.load(loc/'M/model.joblib').eval()
        targets = {r['idx']:r['target'] for r in read(loc/'base.json')}
        records = [r for r in read(loc/'bootstrap_0_joint.json') if r['z'] and r['delta']<.95]
        x = torch.tensor([r['z'] for r in records],dtype=torch.float32,requires_grad=True)
        logits = x
        for layer in list(m.layers)[:-1]:
            logits = layer(logits)
        signed = logits.flatten()*torch.tensor([2*targets[r['idx']]-1 for r in records])
        grad = torch.autograd.grad(signed.sum(),x)[0].detach().numpy()
        for r,h,g in zip(records,signed.detach().numpy(),grad):
            norm = np.linalg.norm(g)
            margin = h/norm if norm else np.nan
            s = world['tau1']*np.dot(world['future_direction'],g)/norm if norm else np.nan
            out.append((*j[1:],r['idx'],r['k'],margin,s/margin if margin else np.nan,1-r['ref']/25))
    frame=pd.DataFrame(out,columns='fold seed direction tau idx k margin ratio invalid'.split())
    frame.to_csv(OUT/'margin.csv',index=False)
    frame['bin']=pd.cut(frame.ratio,[-np.inf,-2,-1,-.5,0,.25,.5,.75,1,1.25,1.5,2,3,np.inf])
    frame['world']=frame.groupby(['fold','seed','direction','tau']).ngroup()
    frame.groupby(['k','bin'],observed=False).agg(cfes=('idx','size'),worlds=('world','nunique'),
        invalid=('invalid','mean')).to_csv(OUT/'margin_curve.csv')


def tables():
    margins=pd.read_csv(OUT/'margin.csv').set_index(['fold','seed','direction','tau','idx','k']).margin.to_dict()
    out=[]
    for j in b.jobs():
        loc=b.directory(j)
        meta=read(loc/'manifest.json')
        assert meta['design']==b.DESIGN and meta['job']==list(j) and meta['runner']==b.a.digest(Path(b.__file__))
        world=read(loc/'done.json')
        assert world['guard']
        base=read(loc/'base.json')
        for arm,kp,diag in b.arms(j):
            key=f'{arm}_{kp}_'+('train' if diag else 'joint')
            rec=read(loc/(key+'.json'))
            epochs=read(loc/(key+'_epochs.json'))
            for k,delta in b.a.SETTINGS:
                settings=[(k,delta,arm,kp)]
                if arm=='bootstrap' and j[-1]:
                    settings += [(kk,.95,'inflate',kk) for kk in (64,100)]
                    settings += [(k,delta,'margin',c) for c in (.25,.5,1,2,4)]
                for kk,cut,label,level in settings:
                    rr=[r for r in rec if (r['k'],r['delta'])==(kk,cut)]
                    assert [r['idx'] for r in rr]==[r['idx'] for r in base]
                    cert=[]; end=[]; gaps=[]
                    for r,q in zip(rr,base):
                        if q['z'] is None: continue
                        ok=r['z'] is not None
                        if ok and label=='margin':
                            ok=margins[(*j[1:],r['idx'],k)]>=level*j[-1]
                        if ok: cert.append(r['ref']/25)
                        end.append((r['ref'] if ok else q['ref'])/25)
                        gaps.append((r['base_votes']/kk-q['ref']/25))
                    out.append(dict(fold=j[1],seed=j[2],direction=j[3],tau=j[4],arm=label,level=level,
                        diag=diag,delta=delta,nquery=len(base),nbase=len(end),ncert=len(cert),
                        cov=np.mean(np.array(cert)>=delta) if cert else np.nan,
                        rate=len(cert)/len(end),e2e=np.mean(end),localgap=abs(np.mean(gaps)),
                        epochs=np.mean(epochs[:kk]),held=rr[0]['held_width']))
    df=pd.DataFrame(out)
    ctrl=df[df.direction=='control'][['fold','seed','delta','cov','rate']].rename(columns={'cov':'cov0','rate':'rate0'})
    df=df.merge(ctrl,on=['fold','seed','delta'],validate='many_to_one')
    df['covdrop']=df.cov0-df['cov'];df['ratedrop']=df.rate0-df.rate
    df.to_csv(OUT/'worlds.csv',index=False)
    group=['arm','level','diag','delta','direction','tau','fold']
    df.groupby(group).agg(worlds=('seed','size'),defined_cov=('cov','count'),queries=('nquery','sum'),
        base=('nbase','sum'),cert=('ncert','sum'),cov=('cov','mean'),yield_rate=('rate','mean'),
        covdrop=('covdrop','mean'),yielddrop=('ratedrop','mean'),e2e=('e2e','mean')).to_csv(OUT/'by_fold_level.csv')
    ix=np.random.default_rng(20261205).integers(2,size=(50000,3,2))
    result=[]
    for key,g in df[(df.tau>0)&~df.diag].groupby(['arm','level','delta']):
        fields=['covdrop','ratedrop']
        block=g.groupby(['fold','seed','direction'])[fields].agg(lambda v:v.mean(skipna=False))
        block=block.groupby(['fold','seed'])[fields].agg(lambda v:v.mean(skipna=False))
        arr=block.to_numpy().reshape(3,2,2)
        upper=np.quantile(arr[np.arange(3)[None,:,None],ix].mean(axis=(1,2)),.9,axis=0)
        result.append((*key,*upper,bool(np.all(upper<=[.03,.05])),g.localgap.median(),g['cov'].isna().sum()))
    rules=pd.DataFrame(result,columns='arm level delta cov_upper yield_upper qualifies median_local_gap undefined_cov'.split())
    rules.to_csv(OUT/'rules.csv',index=False)
    print(rules[rules.arm.isin(['const','margin','inflate'])].groupby(['arm','delta']).qualifies.sum())
    primary=rules[rules.arm.isin(['trans','full'])]
    print(primary.loc[primary.groupby(['arm','delta']).median_local_gap.idxmin()].to_string(index=False))
    focus=df[(df.arm=='trans')&(df.level==256)&(df.delta==.9)&~df.diag]
    print(focus.groupby('direction')[['covdrop','ratedrop','e2e']].mean())
    print(focus.groupby(['direction','fold'])[['covdrop','ratedrop']].mean())
    val=df[(df.direction=='boundary_normal')&(df.tau==.1344)&(df.fold==0)&(df.seed==400)&(df.arm=='trans')]
    diff=val.pivot(index=['level','delta'],columns='diag',values=['epochs','cov','rate','held','localgap'])
    diff.xs(True,level=1,axis=1).subtract(diff.xs(False,level=1,axis=1)).to_csv(OUT/'validation_train_minus_joint.csv')


if __name__=='__main__':
    {'margin':margins,'tables':tables}[sys.argv[1]]()
