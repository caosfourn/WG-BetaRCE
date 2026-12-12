"""Stage 2 pilot. No robust optimization is performed."""
import argparse
import itertools
import json
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import samplers_stage2 as s
import stage1p5 as d
import numpy as np
import pandas as pd
import torch
import yaml
import joblib
from sklearn.model_selection import train_test_split
from scipy.spatial.distance import cdist

_deps = d.ROOT / "work/deps/stage2"
if _deps.exists():
    sys.path.insert(0, str(_deps))
for backend in ("TENSORFLOW","PYTORCH","JAX","CUPY"):
    os.environ[f"POT_BACKEND_DISABLE_{backend}"]="1"
import ot

OUT=d.ROOT/"results/stage2"


def settings(smoke=False):
    cfg=yaml.safe_load((d.ROOT/"work/configs/stage2.yaml").read_text())
    cfg["commit"]=d.settings(False)["commit"]
    cfg["sources"]={name:d.digest((Path(__file__).parent/name).read_bytes())
                    for name in ("stage2.py","samplers_stage2.py")}
    cfg["data"]={name:d.digest((d.ROOT/f"data/{name}.csv").read_bytes()) for name in cfg["datasets"]}
    cfg["pot_version"]=ot.__version__
    cfg["smoke"]=smoke
    if smoke:
        cfg.update(datasets=["diabetes"],families=["NN"],seeds=[345],folds=[0],
                   queries=2,k=4,reference_count=4,epsilon_multipliers=[1],ft_steps=[1,5])
    cfg["config_hash"]=d.digest(json.dumps(cfg,sort_keys=True).encode())
    return cfg


def cached(folder,name,producer):
    path=folder/name/"model.joblib"
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():
        return joblib.load(path)
    model=producer()
    model.checkpoint_id=str(path)
    d.atomic(path,lambda p:joblib.dump(model,p))
    return model


def task(job):
    cfg,family,ds,seed,fold=job
    torch.set_num_threads(1)
    np.random.seed(seed)
    torch.manual_seed(seed)
    root=OUT/("smoke" if cfg["smoke"] else "pilot")/cfg["config_hash"]
    folder=root/f"{family}_{ds}_{seed}_{fold}"
    folder.mkdir(parents=True,exist_ok=True)
    if (folder/"complete.json").exists():
        return
    started=time.perf_counter()
    meta=dict(family=family,dataset=ds,seed=seed,fold=fold,
              config_hash=cfg["config_hash"],commit=cfg["commit"])
    d.save_json(folder/"manifest.json",dict(meta,config=cfg))
    prep=d.DatasetPreprocessor(d.Dataset(ds),random_state=345,cross_validation_folds=3,fold_idx=fold,one_hot=True)
    frame,test,y,_=prep.get_data()
    x=frame.to_numpy(dtype=float)
    xt=test.to_numpy(dtype=float)
    if ds=="fico":
        assert len(prep.dataset)==2502
    first,second=train_test_split(np.arange(len(x)),test_size=.5,random_state=seed)
    train_ids,val_ids=train_test_split(first,train_size=.8,random_state=42)
    rt,rv=train_test_split(np.arange(len(x)),train_size=.8,random_state=42)
    tx,ty=x[train_ids],y[train_ids]
    vx,vy=x[val_ids],y[val_ids]
    gamma=0. if family=="NN" else 1/len(tx)
    epsilon_rows=[]
    for draw in range(cfg["subsamples"]):
        rng=np.random.default_rng(np.random.SeedSequence([seed,fold,draw,401]))
        a=rng.choice(first,min(len(first),cfg["subsample_cap"]),replace=False)
        b=rng.choice(second,min(len(second),cfg["subsample_cap"]),replace=False)
        cost=ot.emd2(np.full(len(a),1/len(a)),np.full(len(b),1/len(b)),
                     cdist(x[a],x[b],metric="sqeuclidean"))
        epsilon_rows.append(dict(meta,subsample=draw,n1=len(a),n2=len(b),w2_squared=float(cost)))
    epsilon0=np.mean([r["w2_squared"] for r in epsilon_rows])
    eta=.001 if family=="NN" else 1/(.25*(np.linalg.norm(np.column_stack([tx,np.ones(len(tx))]),2)/np.sqrt(len(tx))
                                      +np.sqrt(max(cfg["epsilon_multipliers"])*epsilon0))**2+gamma)
    d.save_json(folder/"recipe.json",dict(gamma=gamma,eta=eta,D1=first.tolist(),D2=second.tolist(),
                training=train_ids.tolist(),validation=val_ids.tolist(),reference_training=rt.tolist(),
                reference_validation=rv.tolist(),epsilon0=epsilon0))
    pd.DataFrame(epsilon_rows).to_csv(folder/"epsilon.csv",index=False)
    original=cached(folder,"original",lambda:s.train(family,tx,ty,vx,vy,42,gamma))
    reference=[cached(folder,f"reference/{i}",lambda i=i:s.train(family,x[rt],y[rt],x[rv],y[rv],
               int(np.random.SeedSequence([seed,fold,700,i]).generate_state(1)[0]%(2**31-1)),gamma))
               for i in range(cfg["reference_count"])]
    # Same query cohort as D for these folds and replicate seeds.
    np.random.seed(seed)
    np.random.choice(50,30,replace=False)
    queries=np.random.choice(len(xt),30,replace=False)[:cfg["queries"]]
    points=[]
    targets=[]
    query_rows=[]
    cols=list(frame.columns)
    for q,idx in enumerate(queries):
        path=folder/f"query_{q}.json"
        if path.exists():
            item=json.loads(path.read_text())
        else:
            np.random.seed(int(np.random.SeedSequence([seed,fold,q,801]).generate_state(1)[0]))
            gs=d.GrowingSpheresExplainer(cols,[],cols,[],cols,original.predict_crisp,
                                         target_proba=.5,max_iter=100,n_search_samples=100,p_norm=2,step=.1)
            with torch.inference_mode():
                cf=gs.generate(xt[idx])
                target=1-int(original.predict_crisp(xt[idx])[0])
            item=dict(meta,query=q,row_id=int(test.index[idx]),target=target,
                      cf=cf.tolist() if np.isfinite(cf).all() else None)
            d.save_json(path,item)
        query_rows.append(item)
        if item["cf"] is not None:
            points.append(item["cf"])
            targets.append(item["target"])
    pd.DataFrame(query_rows).to_csv(folder/"queries.csv",index=False)
    z=np.array(points).reshape(-1,x.shape[1])
    targets=np.asarray(targets)
    row_ids=[r["row_id"] for r in query_rows if r["cf"] is not None]
    ensembles={}
    for scenario in ("Bootstrap","Seed","Arch"):
        if family=="LR" and scenario=="Arch":
            continue
        models=[]
        specs=set()
        for i in range(cfg["k"]):
            rng=np.random.default_rng(np.random.SeedSequence([seed,fold,901,i]))
            init=int(rng.integers(0,2**31-1)) if scenario=="Seed" else 42
            depth,width=3,128
            if scenario=="Arch":
                while (depth,width) in specs or (depth,width)==(3,128):
                    depth,width=int(rng.integers(3,6)),int(rng.integers(64,257))
                specs.add((depth,width))
            rows=rng.choice(len(tx),len(tx),replace=True) if scenario=="Bootstrap" else np.arange(len(tx))
            name=f"baseline_{scenario}/{i}"
            model=cached(folder,name,lambda rows=rows,init=init,depth=depth,width=width:
                         s.train(family,tx[rows],ty[rows],vx,vy,init,gamma,depth,width))
            models.append(model)
        ensembles[scenario]=models
    fidelity=[]
    theorem=[]
    epsilon_grid=[]
    for multiplier in cfg["epsilon_multipliers"]:
        epsilon=epsilon0*multiplier
        epsilon_grid.append(dict(meta,multiplier=multiplier,epsilon=epsilon,epsilon_per_dimension=epsilon/x.shape[1]))
        full_sampler=s.WassersteinFullRetrainSampler(family,tx,ty,vx,vy,epsilon,gamma)
        full=[]
        tuned={steps:[] for steps in cfg["ft_steps"]}
        for i in range(cfg["k"]):
            stream=int(np.random.SeedSequence([seed,fold,1001,i]).generate_state(1)[0])
            full_model=cached(folder,f"wass_full/eps_{multiplier}/{i}",
                        lambda:s.sample_one(full_sampler,stream))
            full.append(full_model)
            shifted,_=s.GaussianShift()(tx,ty,epsilon,np.random.default_rng(
                int(np.random.default_rng(stream).integers(0,2**31-1))))
            if family=="LR":
                delta=full_model.theta-original.theta
                design=np.column_stack([tx,np.ones(len(tx))])
                moved=np.column_stack([shifted,np.ones(len(tx))])
                g0=(original.predict_proba(tx)-ty)[:,None]*design
                g1=(original.predict_proba(shifted)-ty)[:,None]*moved
                ratio=np.linalg.norm(g1-g0,axis=1)/np.maximum(np.linalg.norm(shifted-tx,axis=1),1e-30)
                theorem.append(dict(meta,multiplier=multiplier,shift=i,epsilon=epsilon,
                    theta_distance=np.linalg.norm(delta),lx_pair_estimate=ratio.max(),gamma=gamma,
                    gradient_residual=full_model.residual))
            for steps in cfg["ft_steps"]:
                sampler=s.WassersteinFTSampler(original,tx,ty,epsilon,steps,eta,gamma)
                ft=cached(folder,f"wass_ft/eps_{multiplier}/s_{steps}/{i}",lambda:s.sample_one(sampler,stream))
                tuned[steps].append(ft)
                with torch.inference_mode():
                    for location,values in (("heldout",xt),("base_cfe",z)):
                        if not len(values):
                            continue
                        a,b=ft.predict_proba(values),full_model.predict_proba(values)
                        fidelity.append(dict(meta,multiplier=multiplier,steps=steps,shift=i,location=location,
                              agreement=np.mean((a>.5)==(b>.5)),probability_mae=np.mean(abs(a-b))))
        ensembles[f"WassFull_eps{multiplier}"]=full
        for steps,models in tuned.items():
            ensembles[f"WassFT_s{steps}_eps{multiplier}"]=models
    reference_ids={m.checkpoint_id for m in reference}
    assert not any(m.checkpoint_id in reference_ids for models in ensembles.values() for m in models)
    reference_tuples={m.identity for m in reference}
    assert len(reference_tuples)==len(reference)
    assert not any(m.identity in reference_tuples for models in ensembles.values() for m in models)
    d.save_json(folder/"identities.json",dict(original=original.identity,
        reference=[dict(id=m.checkpoint_id,identity=m.identity) for m in reference],
        ensembles={name:[dict(id=m.checkpoint_id,identity=m.identity) for m in models]
                   for name,models in ensembles.items()}))
    predictions=[]
    width=[]
    with torch.inference_mode():
        ref=np.mean([(m.predict_crisp(z)==targets) for m in reference],axis=0) if len(z) else []
        original_hard=original.predict_crisp(xt)
        for name,models in dict(ensembles,Reference=reference).items():
            probability=np.stack([m.predict_proba(xt) for m in models])
            hard=probability>.5
            k=len(models)
            votes=hard.sum(axis=0)
            width.append(dict(meta,sampler=name,k=k,disagreement=np.mean(2*votes*(k-votes)/(k*(k-1))),
                  probability_std=np.mean(probability.std(axis=0)),agreement_with_M=np.mean(hard==original_hard)))
            if len(z):
                validity=np.mean([m.predict_crisp(z)==targets for m in models],axis=0)
                predictions.extend(dict(meta,sampler=name,row_id=row_id,p_x=float(px),p_ref=float(pr))
                                   for row_id,px,pr in zip(row_ids,validity,ref))
    for name,rows in (("predictions",predictions),("width",width),("fidelity",fidelity),
                      ("theorem",theorem),("epsilon_grid",epsilon_grid)):
        pd.DataFrame(rows).to_csv(folder/f"{name}.csv",index=False)
    d.save_json(folder/"complete.json",dict(meta,elapsed_s=time.perf_counter()-started,
                accepted_queries=len(z),attempted_queries=len(queries)))
    print(folder.name,round(time.perf_counter()-started,1),"seconds",flush=True)


def jobs(cfg):
    return [(cfg,*values) for values in itertools.product(cfg["families"],cfg["datasets"],cfg["seeds"],cfg["folds"])]


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--smoke",action="store_true")
    args=parser.parse_args()
    cfg=settings(args.smoke)
    with ProcessPoolExecutor(max_workers=min(cfg["workers"],len(jobs(cfg)))) as executor:
        list(executor.map(task,jobs(cfg)))
