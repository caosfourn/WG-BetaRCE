"""Cache-only corrected-frame analysis. Never trains: missing checkpoints raise."""
import argparse, json, sys
from pathlib import Path
import joblib, numpy as np, pandas as pd, torch
from sklearn.metrics import balanced_accuracy_score
sys.path.insert(0,"work/src")
import stage2p5 as p
import samplers_stage2 as s
import stage1p5 as d

OUT=p.OUT
DEFAULT_ROOTS=["c8f1382f21202181a0bbaf069323626179b7eafd08bb58badfa9b702185386b3",
               "dfdae31512c9ddbdef872e21d36b5d9bb7b173e9ac1407d332aa2def4d1dcaf1"]
FAM={"F0":0,"F1":1,"F2":2,"F3":3,"F4":4}; DIR={"none":0,"random":1,"pc1":2,"boundary_normal":3}

def rows(root):
    for complete in root.rglob("complete.json"):
        data=json.loads(complete.read_text())
        if data.get("references_trained"):
            yield complete.parent,data

def side_transform(x,y,family,magnitude,direction,rng):
    if family=="F0":
        ix=rng.choice(len(x),len(x),replace=True); return x[ix],y[ix]
    if family=="F1": return x+magnitude*direction,y.copy()
    if family=="F2":
        w=np.exp(np.clip(magnitude*(x@direction),-30,30)); w/=w.sum()
        ix=rng.choice(len(x),len(x),replace=True,p=w); return x[ix],y[ix]
    if family=="F3": return s.GaussianShift()(x,y,magnitude,rng)
    if family=="F4":
        y=y.copy(); ix=rng.choice(len(x),int(round(magnitude*len(x))),replace=False); y[ix]=1-y[ix]; return x.copy(),y
    raise ValueError(family)

def evaluate(folder, meta):
    manifest=json.loads((folder/"manifest.json").read_text()); cfg=manifest["config"]
    # Disable training conclusively. World only loads cache paths below.
    old_train,old_pot=s.train,p.pot_w2_squared
    s.train=lambda *a,**k: (_ for _ in ()).throw(RuntimeError("corrected analysis cannot train"))
    # World construction otherwise recomputes an unused POT diagnostic, which
    # can emit numItermax warnings on resampled empirical measures.
    p.pot_w2_squared=lambda *a,**k:(float("nan"),0,0)
    try: world=p.World(cfg,meta["dataset"],meta["fold"],meta["seed"],meta["family"],meta["direction"],meta["magnitude"],folder)
    finally:
        s.train,p.pot_w2_squared=old_train,old_pot
    refs=[]
    for i in range(25):
        path=folder/f"reference/{i}/model.joblib"
        if not path.exists(): raise RuntimeError(f"missing cached reference {path}")
        refs.append(joblib.load(path))
    family,direction=meta["family"],meta["direction"]
    prep=d.DatasetPreprocessor(d.Dataset(meta["dataset"]),random_state=345,cross_validation_folds=3,fold_idx=meta["fold"],one_hot=True)
    outer_train,_,_,_=prep.get_data(); t0=outer_train.to_numpy(float)
    streams=np.random.SeedSequence([meta["seed"],meta["fold"],FAM[family],DIR[direction]]).spawn(4)
    r0,r1=[np.random.default_rng(x) for x in streams[:2]]
    pre=None
    if family in ("F1","F2") and direction=="boundary_normal": pre=joblib.load(folder/"generation_theta0/model.joblib")
    u0=p.draw_direction(direction,t0,pre,r0) if pre is not None else (p.draw_direction(direction,t0,None,r0) if family in ("F1","F2") else None)
    # Use independent world-side streams, never sampler/reference streams.
    t1x,t1y=side_transform(world.xt,world.ytest,family,meta["magnitude"],u0,np.random.default_rng(np.random.SeedSequence([meta["seed"],meta["fold"],FAM[family],DIR[direction],2501])))
    u1=p.draw_direction(direction,world._t1_all,world.model,r1) if family in ("F1","F2") else None
    t2x,t2y=side_transform(t1x,t1y,family,meta["magnitude"],u1,np.random.default_rng(np.random.SeedSequence([meta["seed"],meta["fold"],FAM[family],DIR[direction],2502])))
    out=[]
    for frame,x,y in (("t1",t1x,t1y),("t2",t2x,t2y)):
        mp=world.model.predict_proba(x); rp=np.stack([m.predict_proba(x) for m in refs])
        base={k:v for k,v in meta.items() if k not in ("reference_count","config_hash","prereg_sha256")}
        out.append(dict(**base, frame=frame,
          corrected_balanced_accuracy=float(balanced_accuracy_score(y,mp>.5)),
          corrected_positive_fraction=float(np.mean(mp>.5)),
          corrected_guard_pass=bool(.05<=np.mean(mp>.5)<=.95 and balanced_accuracy_score(y,mp>.5)>.6),
          corrected_hard_disagreement=float(np.mean((rp>.5)!=(mp>.5))),
          corrected_probability_mae=float(np.mean(abs(rp-mp)),), reference_count=25,
          config_hash=meta["config_hash"], prereg_sha256=meta["prereg_sha256"]))
    return out

if __name__=="__main__":
 pz=argparse.ArgumentParser(); pz.add_argument("--limit",type=int,default=3); pz.add_argument("--config-hash",action="append",default=[]); a=pz.parse_args(); jobs=[]
 roots=a.config_hash or DEFAULT_ROOTS
 for root in [OUT/"phase0"/item for item in roots]:
  if root.exists(): jobs += list(rows(root))
 for folder,meta in jobs:
  target=folder/"frame_metrics_corrected.json"
  if not target.exists():
   target.write_text(json.dumps(evaluate(folder,meta),indent=2)); print(folder)
   a.limit-=1
   if not a.limit: break
