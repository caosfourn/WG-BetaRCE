"""Long-running Phase 0b worker; launch only via its background PowerShell wrapper."""
import argparse,csv,json,sys
from pathlib import Path
sys.path.insert(0,'work/src'); import stage2p5 as p
ROOT=p.d.ROOT; OUT=ROOT/'results/stage2p5'; PROPS=OUT/'phase0b_tau_proposals_v3.csv'
def main():
 ap=argparse.ArgumentParser(); ap.add_argument('--limit',type=int,default=1); a=ap.parse_args(); jobs=[]
 for q in csv.DictReader(PROPS.open()):
  for fold in range(3):
   for seed in (345,346): jobs.append((q,fold,seed))
 for q,fold,seed in jobs:
  ds=q['dataset']; tau=float(q['tau_proposed']); target=q['target_excess_pp']; folder=OUT/'phase0b_v3'/ds/q['direction']/f'target_{target}'/f'fold_{fold}'/f'seed_{seed}'
  done=folder/'complete_v3.json'
  if done.exists(): continue
  folder.mkdir(parents=True,exist_ok=True); cfg=p.settings(False); cfg.update(datasets=[ds],seeds=[seed],folds=[fold],reference_count=25,phase='0b_v3'); cfg['config_hash']=p.digest(json.dumps(cfg,sort_keys=True).encode())
  (folder/'manifest_v3.json').write_text(json.dumps({'config':cfg,'proposal':q},indent=2))
  w=p.World(cfg,ds,fold,seed,'F1',q['direction'],tau,folder); refs=w.reference_models()
  meta=dict(dataset=ds,direction=q['direction'],target_excess_pp=float(target),tau=tau,fold=fold,seed=seed,reference_count=len(refs),config_hash=cfg['config_hash'])
  done.write_text(json.dumps(meta,indent=2)); print(folder,flush=True); a.limit-=1
  if not a.limit: break
if __name__=='__main__': main()
