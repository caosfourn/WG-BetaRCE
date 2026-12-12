"""Resumable, cache-only V3 analysis.  Any attempted training raises immediately."""
import argparse,csv,json,math,sys
from collections import defaultdict
from pathlib import Path
import joblib,numpy as np
from scipy.stats import linregress
sys.path.insert(0,'work/src')
import stage2p5 as p
from correct_phase0_frames import side_transform,FAM,DIR

ROOT=p.d.ROOT; OUT=ROOT/'results/stage2p5'; DF=OUT/'phase0/dfdae31512c9ddbdef872e21d36b5d9bb7b173e9ac1407d332aa2def4d1dcaf1'; P0B=OUT/'phase0b_v3'
def dump(path,x): path.write_text(json.dumps(x,indent=2),encoding='utf8')
def load(path): return json.loads(path.read_text(encoding='utf8'))
def t1_metrics(folder,meta,cfg):
    """Load M/refs only and evaluate on regenerated T1-frame outer heldout rows."""
    if not (folder/'M/model.joblib').exists(): raise RuntimeError(f'missing M {folder}')
    old=p.s.train; p.s.train=lambda *a,**k: (_ for _ in ()).throw(RuntimeError('V3 analysis may not train'))
    oldpot=p.pot_w2_squared; p.pot_w2_squared=lambda *a,**k:(float('nan'),0,0)
    try: w=p.World(cfg,meta['dataset'],meta['fold'],meta['seed'],meta['family'],meta['direction'],float(meta['magnitude']),folder)
    finally: p.s.train=old; p.pot_w2_squared=oldpot
    refs=[]
    for i in range(25):
        q=folder/f'reference/{i}/model.joblib'
        if not q.exists(): raise RuntimeError(f'missing ref {q}')
        refs.append(joblib.load(q))
    prep=p.d.DatasetPreprocessor(p.d.Dataset(meta['dataset']),random_state=345,cross_validation_folds=3,fold_idx=meta['fold'],one_hot=True)
    train,_,_,_=prep.get_data(); t0=train.to_numpy(float)
    r0=np.random.default_rng(np.random.SeedSequence([meta['seed'],meta['fold'],FAM[meta['family']],DIR[meta['direction']]]).spawn(4)[0])
    # F3 has no direction; its Gaussian shift consumes only the independent
    # world-side shift stream.  F1 is the only family processed by Phase 0b,
    # while a backfilled F3 row reaches this path as well.
    pre=joblib.load(folder/'generation_theta0/model.joblib') if meta['direction']=='boundary_normal' else None
    u0=p.draw_direction(meta['direction'],t0,pre,r0) if meta['family'] in ('F1','F2') else None
    x,y=side_transform(w.xt,w.ytest,meta['family'],float(meta['magnitude']),u0,np.random.default_rng(np.random.SeedSequence([meta['seed'],meta['fold'],FAM[meta['family']],DIR[meta['direction']],2501])))
    mp=w.model.predict_proba(x); rp=np.stack([m.predict_proba(x) for m in refs])
    return {'dataset':meta['dataset'],'family':meta['family'],'direction':meta['direction'],'magnitude':float(meta['magnitude']),'fold':meta['fold'],'seed':meta['seed'],'n_reference_models':25,'hard_disagreement':float(np.mean((rp>.5)!=(mp>.5))),'probability_mae':float(np.mean(abs(rp-mp)))}
def jobs():
    for mark in DF.rglob('references_backfill_v3.json'):
        folder=mark.parent; target=folder/'analysis_backfill_v3.json'
        if not target.exists(): yield target,folder,load(folder/'complete.json'),load(folder/'manifest.json')['config']
    for complete in P0B.rglob('complete_v3.json'):
        folder=complete.parent; target=folder/'analysis_v3.json'
        if not target.exists():
            meta = load(complete)
            meta['family'] = 'F1'
            meta['magnitude'] = meta['tau']
            cfg = load(folder/'manifest_v3.json')['config']
            yield target, folder, meta, cfg
def median(v): return float(np.median(v)) if v else None
def rows_csv(path): return list(csv.DictReader(path.open(encoding='utf8')))
def writecsv(path,rows):
    fields=sorted({k for r in rows for k in r})
    with path.open('w',newline='',encoding='utf8') as f: w=csv.DictWriter(f,fields);w.writeheader();w.writerows(rows)
def aggregate():
    floors={}
    for q in DF.rglob('f0_same_floor_v3.json'):
        x=load(q);floors[(x['dataset'],int(x['fold']))]=(x['hard_disagreement'],x['probability_mae'])
    chain={}
    for r in rows_csv(OUT/'phase0_f0_floor_full_corrected.csv'):
        chain[(r['dataset'],int(r['fold']))]=(float(r['f0_hard_disagreement']),float(r['f0_probability_mae']))
    records=[]
    for r in rows_csv(OUT/'phase0_worlds_full_corrected.csv'):
        if r['dataset'] not in ('wine_quality','fico') or r['references_trained']!='True': continue
        if r['family'] not in ('F1','F2','F3'): continue
        records.append(dict(dataset=r['dataset'],family=r['family'],direction=r['direction'],magnitude=float(r['magnitude']),fold=int(r['fold']),seed=int(r['seed']),hard_disagreement=float(r['reference_hard_disagreement_t1']),probability_mae=float(r['reference_probability_mae_t1']),source='phase0'))
    for q in list(DF.rglob('analysis_backfill_v3.json'))+list(P0B.rglob('analysis_v3.json')):
        x=load(q);x['source']='backfill_v3' if q.name.startswith('analysis_backfill') else 'phase0b_v3';records.append(x)
    groups=defaultdict(list)
    for r in records:
        fl=(chain if r['family']=='F2' else floors).get((r['dataset'],r['fold']))
        if fl is None: r['floor_available']=False;continue
        r['floor_available']=True;r['excess_hard_pp']=100*(r['hard_disagreement']-fl[0]);r['excess_probability_mae']=r['probability_mae']-fl[1]
        groups[(r['dataset'],r['family'],r['direction'],r['magnitude'])].append(r)
    out=[]
    for key,rs in sorted(groups.items()):
        ex=[r['excess_hard_pp'] for r in rs];pm=[r['excess_probability_mae'] for r in rs]; n=len(rs)
        out.append({'dataset':key[0],'family':key[1],'direction':key[2],'magnitude':key[3],'n_worlds':n,'n_reference_worlds':n,'median_excess_hard_pp':median(ex),'min_excess_hard_pp':min(ex),'max_excess_hard_pp':max(ex),'median_excess_probability_mae':median(pm),'min_excess_probability_mae':min(pm),'max_excess_probability_mae':max(pm),'provisional_n_lt_6':n<6})
    writecsv(OUT/'phase0_mapping_family_floor_v3.csv',out)
    slopes=[]
    for fam in ('F1','F2'):
      by=defaultdict(list)
      for r in records:
        if r['family']==fam and r.get('floor_available'): by[(r['dataset'],r['direction'])].append(r)
      for (ds,dire),rs in sorted(by.items()):
        x=np.array([math.log(r['magnitude']) if fam=='F1' else r['magnitude'] for r in rs]);y=np.array([r['excess_hard_pp'] for r in rs])
        fit=linregress(x,y) if len(rs)>=3 and np.ptp(x)>0 else None
        slopes.append({'dataset':ds,'family':fam,'direction':dire,'n_worlds':len(rs),'slope':None if fit is None else fit.slope,'pvalue':None if fit is None else fit.pvalue,'trend_distinguishable_from_zero':False if fit is None else bool(fit.pvalue<.05),'provisional_n_lt_6':len(rs)<6})
    writecsv(OUT/'phase0_dose_response_v3.csv',slopes)
    dump(OUT/'phase0_analysis_summary_v3.json',{'records':len(records),'family_floor_cells':len(floors),'mapping_cells':len(out),'dose_response_rows':len(slopes)})
    (OUT/'phase0_analysis_report_v3.md').write_text('# Phase 0 V3 family-floor analysis\n\nCache-only analysis: no model was trained. F1/F3 use F0-same floors; F2 uses chained F0 floors. Every cell with fewer than six worlds is marked provisional.\n\nSee `phase0_mapping_family_floor_v3.csv` and `phase0_dose_response_v3.csv`.\n',encoding='utf8')
    print(f'aggregated {len(records)} records')
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--limit',type=int,default=1);ap.add_argument('--aggregate',action='store_true');a=ap.parse_args()
 if a.aggregate: aggregate();return
 for target,folder,meta,cfg in list(jobs())[:a.limit]: dump(target,t1_metrics(folder,meta,cfg));print(folder,flush=True)
if __name__=='__main__':main()
