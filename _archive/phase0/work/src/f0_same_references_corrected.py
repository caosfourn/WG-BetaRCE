"""Training worker for initialization-only F0-same floors; no Phase A search."""
import argparse,json,sys
from pathlib import Path
import joblib,numpy as np
sys.path.insert(0,'work/src')
import stage2p5 as p
from correct_phase0_frames import side_transform,FAM,DIR
ROOT=p.d.ROOT; OUT=ROOT/'results/stage2p5'; EDC=OUT/'phase0/edc1ae9a1703ff665095ae85824ef99314d4acf0ba5b1ac7b3b5377c0696e860'; DF=OUT/'phase0/dfdae31512c9ddbdef872e21d36b5d9bb7b173e9ac1407d332aa2def4d1dcaf1'
def jobs(selected_only=False, prefix='f0_same_reference_corrected', marker='f0_same_floor_corrected.json'):
 pairs=[('wine_quality',DF),('fico',DF)] if selected_only else [('diabetes',EDC),('wine_quality',DF),('fico',DF)]
 for ds,root in pairs:
  for fold in range(3):
   hits=list((root/ds/f'fold_{fold}'/'seed_345'/'F0'/'none'/'magnitude_0').glob('complete.json'))
   if len(hits)!=1: raise RuntimeError(f'expected F0 cache for {ds} fold {fold}')
   folder=hits[0].parent
   if not (folder/marker).exists(): yield folder,json.loads(hits[0].read_text())
def main():
 ap=argparse.ArgumentParser(); ap.add_argument('--limit',type=int,default=1); ap.add_argument('--selected-only',action='store_true'); ap.add_argument('--prefix',default='f0_same_reference_corrected'); ap.add_argument('--marker',default='f0_same_floor_corrected.json'); a=ap.parse_args()
 for folder,m in list(jobs(a.selected_only,a.prefix,a.marker))[:a.limit]:
  if not (folder/'M/model.joblib').exists(): raise RuntimeError(f'missing cached M {folder}')
  cfg=json.loads((folder/'manifest.json').read_text())['config']; w=p.World(cfg,m['dataset'],m['fold'],m['seed'],'F0','none',m['magnitude'],folder)
  rng=np.random.default_rng(np.random.SeedSequence([345,m['fold'],9101]))
  refs=[]
  for i in range(25):
   refs.append(p.cached(folder,f'{a.prefix}/{i}',lambda i=i:p.s.train('NN',w.t1_x,w.t1_y,w.vx,w.vy,int(rng.integers(2**31-1)),0)))
  rx,ry=side_transform(w.xt,w.ytest,'F0',m['magnitude'],None,np.random.default_rng(np.random.SeedSequence([345,m['fold'],FAM['F0'],DIR['none'],2501])))
  mp=w.model.predict_proba(rx); rp=np.stack([z.predict_proba(rx) for z in refs])
  (folder/a.marker).write_text(json.dumps({'dataset':m['dataset'],'fold':m['fold'],'seed':345,'reference_count':25,'hard_disagreement':float(np.mean((rp>.5)!=(mp>.5))),'probability_mae':float(np.mean(abs(rp-mp)))},indent=2))
  print(folder,flush=True)
if __name__=='__main__': main()
