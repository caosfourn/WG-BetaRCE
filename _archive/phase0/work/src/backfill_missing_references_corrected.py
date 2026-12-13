"""Training worker, never invoked by analysis: backfills only corrected-pass missing references."""
import argparse, json, sys
from pathlib import Path
sys.path.insert(0,'work/src')
import stage2p5 as p
ROOT=p.d.ROOT; OUT=ROOT/'results/stage2p5'
EDC=OUT/'phase0/edc1ae9a1703ff665095ae85824ef99314d4acf0ba5b1ac7b3b5377c0696e860'; DF=OUT/'phase0/dfdae31512c9ddbdef872e21d36b5d9bb7b173e9ac1407d332aa2def4d1dcaf1'
def jobs(selected_only=False, marker='references_backfill_corrected.json'):
 for root in (EDC,DF):
  for cp in root.rglob('complete.json'):
   m=json.loads(cp.read_text())
   if root==EDC and (selected_only or m['dataset']!='diabetes'): continue
   if m.get('references_trained'): continue
   s=cp.with_name('guard_metrics_corrected.json')
   if not s.exists() or not any(x.get('frame')=='t1' and x.get('corrected_guard_pass') for x in json.loads(s.read_text())): continue
   if not (cp.parent/'M/model.joblib').exists(): raise RuntimeError(f'missing cached M: {cp.parent}')
   if not (cp.parent/marker).exists(): yield cp.parent,m
def main():
 ap=argparse.ArgumentParser(); ap.add_argument('--limit',type=int,default=1); ap.add_argument('--selected-only',action='store_true'); ap.add_argument('--marker',default='references_backfill_corrected.json'); a=ap.parse_args()
 for folder,m in list(jobs(a.selected_only,a.marker))[:a.limit]:
  cfg=json.loads((folder/'manifest.json').read_text())['config']
  w=p.World(cfg,m['dataset'],m['fold'],m['seed'],m['family'],m['direction'],m['magnitude'],folder)
  refs=w.reference_models() # cached paths resume safely; trains only missing reference/i checkpoints
  (folder/a.marker).write_text(json.dumps({'reference_count':len(refs),'source':'corrected_guard_pass_backfill'},indent=2))
  print(folder,flush=True)
if __name__=='__main__': main()
