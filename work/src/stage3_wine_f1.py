"""Extend independent evaluation draws on frozen Wine B1 CFEs. No new search."""
import argparse
import hashlib
import json
import shutil
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import pandas as pd
import yaml
from scipy.stats import wilcoxon
import phase_b_w1 as b

CONFIG=b.a.ROOT/'work/configs/stage3_wine_f1.yaml'
CFG=yaml.safe_load(CONFIG.read_text())
SRC=Path(__file__).parent
SPEC=dict(config=CFG,config_hash=b.a.digest(CONFIG),code={n:b.a.digest(SRC/n) for n in
          ('stage3_wine_f1.py','stage3_matched.py','stage3_metrics.py','phase_b_w1.py','stage2p5.py','samplers_stage2.py')})
KEY=hashlib.sha256(json.dumps(SPEC,sort_keys=True).encode()).hexdigest()
ROOT=b.a.ROOT/'results/stage3/wine_f1'/KEY


def jobs():
    return [j for j in b.jobs() if j[0]==CFG['dataset'] and j[1] in CFG['folds'] and j[2] in CFG['seeds']
            and CFG['directions'].get(j[3])==j[4]]


def output(j):
    return ROOT/str(j[1])/str(j[2])/j[3]


def verify(j):
    loc=b.directory(j)
    meta=json.loads((loc/'manifest.json').read_text())
    world=json.loads((loc/'done.json').read_text())
    assert meta['job']==world['job']==list(j) and world['guard']
    assert meta['runner']==b.a.digest(Path(b.__file__)) and meta['design']==b.DESIGN
    return dict(parent=b.a.digest(loc/'manifest.json'),world=b.a.digest(loc/'done.json'),
                commit=meta['config']['commit'],config=CFG,key=KEY)


def smoke_source(j):
    digest=b.a.digest(b.directory(j)/'manifest.json')
    return next((path for path in (b.a.ROOT/'results/stage3/smoke').glob('*/full.json')
                 if json.loads(path.read_text())['manifest']['parent']==digest),None)


def work(j,cache_only=False):
    import stage3_matched as matched
    p=matched.p
    p.torch.set_num_threads(1)
    meta=verify(j);out=output(j);out.mkdir(parents=True,exist_ok=True)
    stamp=out/'input.json'
    if stamp.exists() and json.loads(stamp.read_text())!=meta: raise ValueError('Inputs changed')
    b.a.save(stamp,meta)
    if (out/'done.json').exists(): return
    # Preserve validated random-direction outputs across the dtype repair.
    oldkey='f358a9b21f4433d48bfbb3886226ad4aefd375b2d23d94e7371cc846d8ad9245'
    old=ROOT.parent/oldkey/out.relative_to(ROOT)
    if j[3]=='random' and (old/'done.json').exists():
        assert json.loads((old/'input.json').read_text())==dict(meta,key=oldkey)
        assert json.loads((old/'done.json').read_text())==dict(job=list(j),config_hash=oldkey)
        for name in ('summary.csv','calibration.csv','queries.csv','manifest.json'):
            shutil.copyfile(old/name,out/name)
        b.a.save(out/'done.json',dict(job=j,config_hash=KEY,reused_from=oldkey))
        return
    source=smoke_source(j)
    if source is None:
        loc=b.directory(j);world=json.loads((loc/'done.json').read_text())
        ds,f,s,d,t=j
        train,_,y,_=p.d.DatasetPreprocessor(p.d.Dataset(ds),random_state=345,cross_validation_folds=3,fold_idx=f,one_hot=True).get_data()
        code=int.from_bytes(hashlib.sha256(repr(j).encode()).digest()[:4],'little')
        rng=lambda role,*parts:np.random.default_rng([s,f,code,role,*parts])
        generation=p.joblib.load(loc/'generation/model.joblib') if d=='boundary_normal' else None
        x=train.to_numpy(float);y=np.asarray(y)
        u=p.draw_direction(d,x,generation,rng(1))
        future=(x+t*u)+world['tau1']*np.asarray(world['future_direction'],dtype=u.dtype)
        tr,va=np.split(np.random.RandomState(42).permutation(len(x)),[int(.8*len(x))])
        train_hash=hashlib.sha256(future[tr].tobytes()).hexdigest()
        for i in range(CFG['evaluation_count']):
            seed=int(rng(8,i).integers(100,2**31))
            if i<CFG['cached_per_world']:
                model=p.joblib.load(loc/'ref'/str(i)/'model.joblib')
            else:
                if cache_only:
                    print('PASS: original 25 reference identities',j,flush=True)
                    return
                model=p.cached(out,f'eval/{i}',lambda:p.s.train('NN',future[tr],y[tr],future[va],y[va],seed,0))
            if model.identity[0]!=seed or model.identity[-1]!=train_hash:
                raise ValueError('Reference training data or seed mismatch')
        source=out/'evaluation.json'
        b.a.save(source,dict(manifest=dict(**meta,future_train_sha256=train_hash)))
    matched.run(j,source,out)
    b.a.save(out/'done.json',dict(job=j,config_hash=KEY))


def aggregate():
    frames=[]
    for j in jobs():
        path=output(j)
        assert json.loads((path/'done.json').read_text())['config_hash']==KEY
        frame=pd.read_csv(path/'summary.csv')
        assert len(frame)==8
        frames.append(frame.assign(fold=j[1],seed=j[2],direction=j[3]))
    all_rows=pd.concat(frames)
    all_rows.to_csv(ROOT/'worlds.csv',index=False)
    rows=[]
    for (direction,delta),part in all_rows.groupby(['direction','delta']):
        for metric in ['coverage','er','e2e','yield_rate','distance','l1','l2','sparsity','plausibility','ece']:
            pairs=part.pivot(index=['fold','seed'],columns='arm',values=metric).sort_index()
            control=pairs['bootstrap_0_joint']
            for arm in pairs:
                sample=pairs[arm];diff=(sample-control).dropna()
                # Preserve fold sizes while resampling paired seeds within each fold.
                rng=np.random.default_rng(CFG['analysis_seed'])
                reps=CFG['bootstrap_resamples']
                blocks=[vals.to_numpy() for _,vals in diff.groupby(level=0)]
                draws=(sum(rng.choice(vals,(reps,len(vals))).sum(axis=1) for vals in blocks)/len(diff)
                       if blocks else np.full(reps,np.nan))
                pvalue=(wilcoxon(diff).pvalue if np.any(diff!=0) else 1.) if len(diff) else np.nan
                rows.append(dict(direction=direction,delta=delta,metric=metric,arm=arm,worlds=sample.count(),
                    mean=sample.mean(),seed_mean_se=sample.groupby(level='seed').mean().sem(),paired_worlds=len(diff),
                    diff_vs_bootstrap=diff.mean(),lower95=np.quantile(draws,.025),upper95=np.quantile(draws,.975),
                    exploratory_wilcoxon_p=pvalue if arm!='bootstrap_0_joint' else np.nan))
    pd.DataFrame(rows).to_csv(ROOT/'paired_summary.csv',index=False)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=['run','check','progress'])
    mode=parser.parse_args().mode
    planned=jobs()
    assert len(set(planned))==len(planned)==60
    if mode=='progress':
        print(f"{sum((output(j)/'done.json').exists() for j in planned)}/60 worlds; aggregate={(ROOT/'paired_summary.csv').exists()}")
    else:
        ROOT.mkdir(exist_ok=True,parents=True)
        b.a.save(ROOT/'spec.json',SPEC)
        for j in planned: verify(j)
        if mode=='check':
            j=next(j for j in planned if smoke_source(j))
            work(j,cache_only=True)
            pd.testing.assert_frame_equal(pd.read_csv(output(j)/'summary.csv'),pd.read_csv(b.a.ROOT/'results/stage3/matched_wine_world/summary.csv'))
            print('PASS: 60 inputs and eight smoke-world summary rows.')
        else:
            with ProcessPoolExecutor(max_workers=CFG['workers']) as pool:
                list(pool.map(work,planned))
            aggregate()
