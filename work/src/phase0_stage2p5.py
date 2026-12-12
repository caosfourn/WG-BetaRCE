"""Phase 0: controlled-drift magnitude mapping with no Growing Spheres."""
import argparse
import concurrent.futures
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch

import stage1p5 as d
import stage2p5 as p


def folder_for(root, job):
    dataset,fold,seed,family,direction,magnitude=job
    return root/dataset/f"fold_{fold}"/f"seed_{seed}"/family/direction/f"magnitude_{magnitude:g}"


def task(payload):
    cfg, root, job = payload
    cfg=dict(cfg, phase0_source_sha256=d.digest(Path(__file__).read_bytes()))
    torch.set_num_threads(1)
    folder=folder_for(Path(root),job)
    folder.mkdir(parents=True,exist_ok=True)
    complete=folder/"complete.json"
    if complete.exists():
        return json.loads(complete.read_text())
    print(f"phase0-start {job[0]} fold={job[1]} seed={job[2]} {job[3]}/{job[4]}/{job[5]:g}",flush=True)
    began=time.perf_counter()
    world=p.World(cfg,*job,folder)
    row=dict(world.meta,phase="0",config_hash=cfg["config_hash"],commit=cfg["commit"],
             prereg_sha256=cfg["prereg_sha256"],references_trained=False)
    if world.guard_pass:
        refs=world.reference_models()
        all_models=[world.model,*refs]
        assert len({id(m) for m in all_models})==len(all_models)
        assert len({m.checkpoint_id for m in all_models})==len(all_models)
        assert len({m.identity for m in all_models})==len(all_models)
        with torch.inference_mode():
            mprob=world.model.predict_proba(world.xt)
            rprob=np.stack([model.predict_proba(world.xt) for model in refs])
            rhard=rprob>.5
        row.update(references_trained=True,reference_count=len(refs),
                   reference_hard_disagreement=float(np.mean(rhard!=(mprob>.5))),
                   reference_probability_mae=float(np.mean(abs(rprob-mprob))))
        realised,n1,n2=p.pot_w2_squared(world._t1_all,world._t2_x,cfg,
            int(p.rng_for(job[1],job[2],711).integers(2**31-1)))
        row.update(realized_w2_t1_t2=realised,realized_ot_n1=n1,realized_ot_n2=n2)
    row["elapsed_s"]=time.perf_counter()-began
    manifest=dict(phase="0",config=cfg,job=dict(dataset=job[0],fold=job[1],seed=job[2],family=job[3],direction=job[4],magnitude=job[5]),
                  world=row)
    d.save_json(folder/"manifest.json",p.safe_json(manifest))
    d.save_json(complete,p.safe_json(row))
    print(f"phase0 {job[0]} fold={job[1]} seed={job[2]} {job[3]}/{job[4]}/{job[5]:g} {row['elapsed_s']:.2f}s",flush=True)
    return row


def select_mapping(frame):
    rows=[]
    eligible=frame[(frame.guard_pass)&(frame.references_trained)&frame.family.isin(["F1","F2","F3"])]
    # Fold r is evaluation only; mappings use worlds in the other two folds.
    for (dataset,family,direction), group in eligible.groupby(["dataset","family","direction"]):
        for eval_fold in (0,1,2):
            g=group[group.fold!=eval_fold].groupby("magnitude",as_index=False).agg(
                realized_disagreement=("reference_hard_disagreement","mean"),
                probability_mae=("reference_probability_mae","mean"),worlds=("seed","size"))
            if not len(g):
                continue
            g=g.sort_values("magnitude").reset_index(drop=True)
            low=int(np.argmin(abs(g.realized_disagreement-.01)))
            high=int(np.argmin(abs(g.realized_disagreement-.10)))
            retained=sorted(set((low,high)))
            for i,r in g.iterrows():
                rows.append(dict(dataset=dataset,family=family,direction=direction,evaluation_fold=eval_fold,
                    magnitude=r.magnitude,realized_disagreement=r.realized_disagreement,probability_mae=r.probability_mae,
                    calibration_worlds=r.worlds,retained=i in retained,selection_role=("low" if i==low else "high" if i==high else "not_retained")))
    return pd.DataFrame(rows)


def main():
    parser=argparse.ArgumentParser(); parser.add_argument("--workers",type=int,default=None); parser.add_argument("--smoke",action="store_true")
    args=parser.parse_args(); cfg=p.settings(args.smoke)
    root=p.OUT/("phase0_smoke" if args.smoke else "phase0")/cfg["config_hash"]; root.mkdir(parents=True,exist_ok=True)
    jobs=[("diabetes",0,345,"F1","random",.10)] if args.smoke else p.phase0_jobs(cfg)
    workers=args.workers or cfg["workers"]
    with concurrent.futures.ProcessPoolExecutor(max_workers=min(workers,len(jobs))) as executor:
        rows=list(executor.map(task,[(cfg,str(root),job) for job in jobs]))
    if args.smoke:
        print(json.dumps(dict(jobs=len(rows),smoke_elapsed_s=float(rows[0]["elapsed_s"])),indent=2))
        return
    worlds=pd.DataFrame(rows)
    worlds.to_csv(p.OUT/"phase0_worlds.csv",index=False)
    mapping=select_mapping(worlds)
    mapping.assign(config_hash=cfg["config_hash"],prereg_sha256=cfg["prereg_sha256"]).to_csv(p.OUT/"phase0_mapping.csv",index=False)
    guard=worlds.groupby("dataset",as_index=False).agg(worlds=("guard_pass","size"),guard_failures=("guard_pass",lambda x:int((~x).sum())),guard_pass_rate=("guard_pass","mean"))
    guard.assign(config_hash=cfg["config_hash"],prereg_sha256=cfg["prereg_sha256"]).to_csv(p.OUT/"phase0_guard_rates.csv",index=False)
    d.save_json(p.OUT/"phase0_manifest.json",p.safe_json(dict(phase="0",config=cfg,jobs=len(jobs),
        complete_worlds=len(worlds),mapping_rows=len(mapping))))
    print(json.dumps(dict(jobs=len(jobs),guard=guard.to_dict("records")),indent=2))


if __name__=="__main__": main()
