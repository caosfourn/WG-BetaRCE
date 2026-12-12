"""Cache-only corrected guard for worlds without reference models. Never trains."""
import argparse, json, sys
from pathlib import Path
import joblib, numpy as np
from sklearn.metrics import balanced_accuracy_score
sys.path.insert(0,"work/src")
import stage2p5 as p
from correct_phase0_frames import FAM, DIR, side_transform

DEFAULT_ROOTS=["c8f1382f21202181a0bbaf069323626179b7eafd08bb58badfa9b702185386b3",
               "dfdae31512c9ddbdef872e21d36b5d9bb7b173e9ac1407d332aa2def4d1dcaf1"]

def assess(folder, meta):
    manifest=json.loads((folder/"manifest.json").read_text()); cfg=manifest["config"]
    # Do not permit World construction to train or calculate unused POT transport.
    old_train,old_pot=p.s.train,p.pot_w2_squared
    p.s.train=lambda *a,**k: (_ for _ in ()).throw(RuntimeError("guard-only analysis cannot train"))
    p.pot_w2_squared=lambda *a,**k:(float("nan"),0,0)
    try: world=p.World(cfg,meta["dataset"],meta["fold"],meta["seed"],meta["family"],meta["direction"],meta["magnitude"],folder)
    finally: p.s.train,p.pot_w2_squared=old_train,old_pot
    family,direction=meta["family"],meta["direction"]
    streams=np.random.SeedSequence([meta["seed"],meta["fold"],FAM[family],DIR[direction]]).spawn(4)
    r0,r1=[np.random.default_rng(v) for v in streams[:2]]
    pre=None
    if family in ("F1","F2") and direction=="boundary_normal": pre=joblib.load(folder/"generation_theta0/model.joblib")
    # T0 only determines PC1/boundary directions; reconstruct it through the wrapper.
    prep=p.d.DatasetPreprocessor(p.d.Dataset(meta["dataset"]),random_state=345,cross_validation_folds=3,fold_idx=meta["fold"],one_hot=True)
    outer,_,_,_=prep.get_data(); t0=outer.to_numpy(float)
    u0=p.draw_direction(direction,t0,pre,r0) if pre is not None else (p.draw_direction(direction,t0,None,r0) if family in ("F1","F2") else None)
    t1x,t1y=side_transform(world.xt,world.ytest,family,meta["magnitude"],u0,np.random.default_rng(np.random.SeedSequence([meta["seed"],meta["fold"],FAM[family],DIR[direction],2501])))
    u1=p.draw_direction(direction,world._t1_all,world.model,r1) if family in ("F1","F2") else None
    t2x,t2y=side_transform(t1x,t1y,family,meta["magnitude"],u1,np.random.default_rng(np.random.SeedSequence([meta["seed"],meta["fold"],FAM[family],DIR[direction],2502])))
    rows=[]
    for frame,x,y in (("t1",t1x,t1y),("t2",t2x,t2y)):
        prob=world.model.predict_proba(x); ba=float(balanced_accuracy_score(y,prob>.5)); pos=float(np.mean(prob>.5))
        rows.append(dict(**meta,frame=frame,corrected_balanced_accuracy=ba,corrected_positive_fraction=pos,
          corrected_guard_pass=bool(.05<=pos<=.95 and ba>.6),analysis="guard_only_corrected"))
    return rows

if __name__=="__main__":
    ap=argparse.ArgumentParser(); ap.add_argument("--limit",type=int,default=1); ap.add_argument("--config-hash",action="append",default=[]); args=ap.parse_args()
    remaining=args.limit
    for root in [p.OUT/"phase0"/item for item in (args.config_hash or DEFAULT_ROOTS)]:
        if not root.exists(): continue
        for complete in root.rglob("complete.json"):
            folder=complete.parent; target=folder/"guard_metrics_corrected.json"
            if target.exists(): continue
            meta=json.loads(complete.read_text())
            if meta.get("references_trained"): continue
            target.write_text(json.dumps(assess(folder,meta),indent=2)); print(folder,flush=True)
            remaining-=1
            if not remaining: raise SystemExit(0)
