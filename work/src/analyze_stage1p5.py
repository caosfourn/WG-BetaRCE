"""Read-only Stage 1 analysis and Stage 1.5 diagnostics."""

import json

from pathlib import Path

import numpy as np

import pandas as pd

import torch

from scipy.stats import norm

import stage1p5 as d



OUT=d.OUT

OLD=d.ROOT/'results/stage1'

OLD_HASH=pd.read_csv(OLD/'comparison.csv',nrows=1).config_hash.iloc[0]

KEY=['protocol','dataset','scenario','delta']



def write(frame,name):

 cfg=d.settings(False)

 frame=frame.assign(analysis_config_hash=cfg['config_hash'],vendor_commit=cfg['commit'])

 frame.to_csv(OUT/name,index=False)



def wilson(s,n):

 if not n:return np.nan,np.nan

 z=norm.ppf(.975);p=s/n;den=1+z*z/n

 mid=(p+z*z/(2*n))/den;half=z*np.sqrt(p*(1-p)/n+z*z/(4*n*n))/den

 return mid-half,mid+half



def interval(g,column):

 # Cluster on original row ID within dataset. All repeats across seeds/folds

 # travel together, preserving reuse of a person across experimental runs.

 clusters=[a[column].dropna().to_numpy() for _,a in g.groupby('row_id')]

 totals=np.array([a.sum() for a in clusters]);counts=np.array([len(a) for a in clusters])

 rng=np.random.default_rng(20261122)

 ids=rng.integers(len(clusters),size=(2000,len(clusters)))

 den=counts[ids].sum(axis=1)

 estimates=totals[ids].sum(axis=1)/np.where(den,den,np.nan)

 return np.nanquantile(estimates,[.025,.975])



def setting(folder,protocol):

 dest=OUT/'diagnostics'/protocol/folder.name

 dest.mkdir(parents=True,exist_ok=True)

 if (dest/'complete.json').exists():return

 manifest=json.loads((folder/'manifest.json').read_text())

 cfg=manifest['config']; ds=manifest['dataset'];seed=manifest['seed'];fold=manifest['fold'];scenario=manifest['scenario']

 meta=dict(protocol=protocol,dataset=ds,seed=seed,fold=fold,scenario=scenario,commit=cfg['commit'],config_hash=cfg['config_hash'])

 prep=d.DatasetPreprocessor(d.Dataset(ds),random_state=345,cross_validation_folds=3,fold_idx=fold,one_hot=True)

 ledger=json.loads((folder/'pool.json').read_text())['models']

 roles=json.loads((folder/'draws.json').read_text())

 if protocol=='D':

  identities=[(m['seed'],m['layers'],m['width'],m['indices_hash']) for m in ledger]

  d.assert_roles(tuple(np.array(roles[r]) for r in ['original','cert','evaluation','check']),identities)

  rows=[m['bootstrap_indices'] for m in ledger]

  if scenario!='Bootstrap':assert all(a==rows[0] for a in rows)

  if scenario!='Seed':assert {m['seed'] for m in ledger}=={42}

  if scenario!='Architecture':assert {(m['layers'],m['width']) for m in ledger}=={(3,128)}

  else:assert len({(m['layers'],m['width']) for m in ledger})==100

 pool={}

 for i in set(roles['cert']+roles['evaluation']):

  info=ledger[i]

  model=d.MLPClassifier(prep.X_train.shape[1],info['layers'],'relu',info['width'],info['seed'],.4)

  model.load_state_dict(torch.load(folder/f'model_{i}.pt',weights_only=True));model.eval();pool[i]=model

 cert=roles['cert'];evaluation=roles['evaluation']

 def probs(points,ids):

  return np.stack([pool[i].predict_proba(points) for i in ids])

 def diversity(points):

  if not len(points):return dict(disagreement=np.nan,probability_std=np.nan,n_points=0)

  values=probs(np.asarray(points),cert);votes=(values>.5).sum(axis=0);k=len(cert)

  return dict(disagreement=float((2*votes*(k-votes)/(k*(k-1))).mean()),probability_std=float(values.std(axis=0).mean()),n_points=len(points))

 records=[];div=[];accepted_points={.8:[],.9:[]}

 with torch.inference_mode():

  div.append(dict(meta,delta='heldout',**diversity(prep.X_test.to_numpy())))

  for path in sorted((folder/'table').glob('query_*.csv')):

   rows=pd.read_csv(path,dtype={'method':str})

   base=rows[rows.method=='GS'].set_index('evaluation_id')

   for delta in (.8,.9):

    group=rows[rows.method==str(delta)]

    # A/B may contain several CFEs for one query. Preserve distinct points,

    # re-evaluate each on all 30 models, then average inside the query cluster.

    distinct=group[['cf','target','successes']].dropna(subset=['cf']).drop_duplicates('cf') if 'cf' in group else pd.DataFrame()

    values=[];cover=[];svalues=[];distances=[]

    for cf in distinct.itertuples():

     point=np.array(json.loads(cf.cf));p=probs(point,evaluation)[:,0]

     v=float(((p>.5)==cf.target).mean());values.append(v);cover.append(float(v>=delta));svalues.append(cf.successes)

     accepted_points[delta].append(point)

     records.append(dict(meta,row_id=int(group.row_id.iloc[0]),query=int(group['query'].iloc[0]),delta=delta,kind='candidate',v=v,coverage=float(v>=delta),s1=cf.successes,predicted=(cf.successes+.5)/33,s2=group.loc[group.cf==cf.cf,'s2'].iloc[0] if 's2' in group else np.nan,dist=float(group.loc[group.cf==cf.cf,'dist'].iloc[0])))

    # Operational A/B fallback follows each released generation attempt and

    # its assigned eval checkpoint. D/C reuse a single fixed point throughout.

    end=[]

    for row in group.itertuples():

     b=base.loc[row.evaluation_id]

     if b.status=='base_failed':continue

     end.append(float(row.er) if row.status=='success' else float(b.er))

    records.append(dict(meta,row_id=int(group.row_id.iloc[0]),query=int(group['query'].iloc[0]),delta=delta,kind='query',v=np.mean(values) if values else np.nan,coverage=np.mean(cover) if cover else np.nan,end_to_end=np.mean(end) if end else np.nan,no_recourse=float((base.status=='base_failed').all()),base_any_failure=float((base.status=='base_failed').any()),posthoc_failure=float(not len(values)) if len(end) else np.nan,posthoc_any_failure=float((group.status=='posthoc_failed').any()) if len(end) else np.nan))

  for delta,points in accepted_points.items():div.append(dict(meta,delta=delta,**diversity(points)))

 pd.DataFrame(records).to_csv(dest/'records.csv',index=False)

 pd.DataFrame(div).to_csv(dest/'diversity.csv',index=False)

 pd.DataFrame([dict(meta,member=i,unique_rows=len(set(m['bootstrap_indices'])),sample_rows=len(m['bootstrap_indices']),fraction=len(set(m['bootstrap_indices']))/len(m['bootstrap_indices'])) for i,m in enumerate(ledger)]).to_csv(dest/'training_rows.csv',index=False)

 d.save_json(dest/'complete.json',meta)



def summarize():
 import yaml
 cfg=d.settings(False)
 (OUT/'config.yaml').write_text(yaml.safe_dump(dict(cfg,protocol='D',roles={'original':1,'search':32,'fresh_check':32,'evaluation':30},bootstrap_replicates=2000,bootstrap_seed=20261122)),encoding='utf8')

 records=pd.concat([pd.read_csv(p) for p in (OUT/'diagnostics').glob('*/*/records.csv')],ignore_index=True)

 write(records,'per_query_and_cfe.csv')

 query=records[records.kind=='query'];cand=records[records.kind=='candidate']

 summary=[];calibration=[];fresh=[]

 for key,g in query.groupby(KEY):

  row=dict(zip(KEY,key));row.update(queries=len(g),unique_original_rows=g.row_id.nunique(),commit=g.commit.iloc[0],config_hash=g.config_hash.iloc[0])

  for metric in ['v','coverage','end_to_end','no_recourse','base_any_failure','posthoc_failure','posthoc_any_failure']:

   row[metric]=g[metric].mean();row[metric+'_n']=g[metric].count()

   if g[metric].count():row[metric+'_low'],row[metric+'_high']=interval(g,metric)

   row[metric+'_seed_sd']=g.groupby('seed')[metric].mean().std()

  accepted=cand[(cand.protocol==key[0])&(cand.dataset==key[1])&(cand.scenario==key[2])&(cand.delta==key[3])]
  for metric in ['v','coverage']:
   row[metric]=accepted[metric].mean();row[metric+'_n']=accepted[metric].count()
   if len(accepted):row[metric+'_low'],row[metric+'_high']=interval(accepted,metric)
   row[metric+'_seed_sd']=accepted.groupby('seed')[metric].mean().std()
  row['original_conditional_er']=row['v']
  if key[0] in 'ABC':
   old=pd.read_csv(OLD/key[0]/'summary.csv',dtype={'method':str})
   match=old[(old.dataset==key[1])&(old.scenario==key[2])&(old.method==str(key[3]))&(old.metric=='er')]
   row['original_conditional_er']=match['mean'].iloc[0]
  summary.append(row)

 for key,g in cand.groupby(KEY+['s1']):

  row=dict(zip(KEY+['s1'],key));n=len(g)*30;s=g.v.sum()*30

  row.update(cfes=len(g),eval_trials=n,observed=g.v.mean(),predicted=g.predicted.mean(),wilson_low=wilson(s,n)[0],wilson_high=wilson(s,n)[1])

  row['cluster_low'],row['cluster_high']=interval(g,'v');calibration.append(row)

 for key,g in cand[cand.protocol=='D'].groupby(KEY):

  row=dict(zip(KEY,key));s=g.s2.to_numpy(dtype=int)

  row.update(cfes=len(g),s2_32=float(np.mean(s==32)),e2_accept=float(np.mean(d.bounds(32,.95)[s]>=key[-1])),e1_predicted=g.predicted.mean(),e2_observed=g.s2.mean()/32,eval_observed=g.v.mean(),s2_distribution=json.dumps(g.s2.value_counts().sort_index().to_dict()))

  g=g.assign(e2_validity=g.s2/32,e2_acceptance=d.bounds(32,.95)[s]>=key[-1])

  for metric in ['v','e2_validity','e2_acceptance']:

   row[metric+'_low'],row[metric+'_high']=interval(g,metric)

   row[metric+'_seed_sd']=g.groupby('seed')[metric].mean().std()

  fresh.append(row)

 write(pd.DataFrame(summary),'metrics.csv');write(pd.DataFrame(calibration),'calibration.csv');write(pd.DataFrame(fresh),'fresh_ensemble.csv')

 div=pd.concat([pd.read_csv(p) for p in (OUT/'diagnostics').glob('*/*/diversity.csv')]);write(div,'diversity.csv')

 train=pd.concat([pd.read_csv(p) for p in (OUT/'diagnostics').glob('*/*/training_rows.csv')]);write(train,'training_rows.csv')

 trends=[]

 for key,g in train.groupby(['protocol','dataset','scenario','seed','fold']):

  trends.append(dict(zip(['protocol','dataset','scenario','seed','fold'],key),mean_fraction=g.fraction.mean(),min_fraction=g.fraction.min(),max_fraction=g.fraction.max(),slope=np.polyfit(g.member,g.fraction,1)[0]))

 write(pd.DataFrame(trends),'training_row_trends.csv')

 compare=cand.groupby(KEY).agg(distance_to_base=('dist','mean'),conditional_er=('v','mean'),cfes=('v','count')).reset_index();write(compare,'D_vs_C.csv')

 paired=cand[cand.protocol.isin(['C','D']) & cand.seed.isin([345,346,347])].groupby(KEY).agg(distance_to_base=('dist','mean'),conditional_er=('v','mean'),cfes=('v','count')).reset_index()

 write(paired,'D_vs_C_matched_seeds.csv')

 closeout(pd.DataFrame(summary),pd.DataFrame(fresh),div,train,compare)





def closeout(metrics,fresh,div,train,compare):

 lines=['## Stage 1.5', '', 'Stage 1 numerical reproduction was not achieved under A/B/C. Qualitative reproduction was achieved for most pairwise orders (68–72 of 78).', 'The numerical gap remains unidentified. Resolved historical YAMLs, kdd/01_12 Feather bundles, checkpoint pools and draw ordering are missing. The original experimental artifacts are needed to establish how these protocols relate to the published runs.', '', 'Protocol D is the main harness for Stage 3 onward. C remains the reference with disjoint evaluation roles and a shared fixed bootstrap in Seed and Architecture.', '', 'D uses five seeds (345–349), three folds, three scenarios and two datasets. M/E1/evaluation retain C partition positions, with E2 occupying positions 63–94. All 95 roles have distinct checkpoint IDs and identifying tuples. Seeds 345–347 use the same query cohorts as C. Seeds 348–349 use the same selection procedure.', '', 'The smoke test used both datasets and all scenarios, one fold and two queries. Wall times were 50.4–79.1 seconds per setting. Multiplying the slowest full setting by 15 and by 90/6 gave a conservative 4.95-hour projection. The full run passed the 12-hour gate.', '', '### Fresh ensemble and evaluation', '', '| Dataset | Scenario | Delta | CFEs | E1 posterior mean | E2 validity | Eval validity | E2 unanimous | E2 accepts |', '|---|---|---:|---:|---:|---:|---:|---:|---:|']

 for r in fresh.itertuples():

  lines.append(f'| {r.dataset} | {r.scenario} | {r.delta} | {r.cfes} | {r.e1_predicted:.4f} | {r.e2_observed:.4f} | {r.eval_observed:.4f} | {r.s2_32:.4f} | {r.e2_accept:.4f} |')

 lines+=['','### Conditional and end-to-end outcomes','','| Dataset | Scenario | Delta | Conditional ER | End-to-end ER | Coverage | No recourse |','|---|---|---:|---:|---:|---:|---:|']

 for r in metrics[metrics.protocol=='D'].itertuples():

  lines.append(f'| {r.dataset} | {r.scenario} | {r.delta} | {r.v:.4f} | {r.end_to_end:.4f} | {r.coverage:.4f} | {r.no_recourse:.4f} |')

 lines+=['','### Protocol comparison','','Values below aggregate each protocol over its available seeds. The matched three-seed comparison is supplied separately in D_vs_C_matched_seeds.csv.','','| Protocol | Dataset | Scenario | Delta | Conditional ER | Distance to base |','|---|---|---|---:|---:|---:|']
 for r in compare.itertuples():
  lines.append(f'| {r.protocol} | {r.dataset} | {r.scenario} | {r.delta} | {r.conditional_er:.4f} | {r.distance_to_base:.4f} |')
 lines+=['','### Diversity diagnostics','','| Protocol | Scenario | Location | Pairwise disagreement | Mean probability SD |','|---|---|---|---:|---:|']

 for key,g in div.groupby(['protocol','scenario','delta']):

  lines.append('| '+' | '.join(map(str,key))+f' | {g.disagreement.mean():.4f} | {g.probability_std.mean():.4f} |')

 boot=train[(train.protocol=='D')&(train.scenario=='Bootstrap')]
 slopes=boot.groupby(['dataset','seed','fold']).apply(lambda g:np.polyfit(g.member,g.fraction,1)[0])
 lines.append(f'D Bootstrap unique-row fraction mean {boot.fraction.mean():.4f}, range {boot.fraction.min():.4f}–{boot.fraction.max():.4f}. Member-order slope mean {slopes.mean():.6f}, range {slopes.min():.6f}–{slopes.max():.6f} per member.')
 a=train[train.protocol=='A']; early=a[a.member==0].unique_rows.mean();late=a[a.member==49].unique_rows.mean()

 lines+=['',f'A mean unique training rows decline from {early:.1f} at member 0 to {late:.1f} at member 49.']

 for (scenario,location),g in div[div.protocol.isin(['A','B','C']) & div.delta.astype(str).isin(['0.9','heldout'])].groupby(['scenario','delta']):

  means=g.groupby('protocol').disagreement.mean()

  supports=means['A']>max(means['B'],means['C'])

  lines.append(f'{scenario}, {location}: A disagreement {means["A"]:.4f}, B {means["B"]:.4f}, C {means["C"]:.4f}. '+('The A > B/C ordering is supported.' if supports else 'The data do not support A > B/C here.')+' The protocol contrasts change multiple training factors and cannot isolate causation.')

 lines+=['','### Definitions and limitations', '', 'At delta 0.9, B/C/D require all 32 E1 votes to agree. Their E1 hard-label disagreement at accepted points is therefore zero by construction. A admits one dissenting vote. Accepted-point hard disagreement alone cannot establish the cumulative-bootstrap mechanism. Held-out disagreement and probability standard deviations are also reported.','','Per-CFE validity uses all 30 evaluation models. Coverage is the fraction with validity at least delta. For A/B, distinct accepted points are re-evaluated on the stored evaluation pool and retained once per distinct point within their query. Candidate means weight these distinct points equally; bootstrap clusters retain every point belonging to the same original query. The operational end-to-end measure retains each released query/evaluation attempt and uses its base point on post-hoc failure. Query failure tables report both any and all failures because A/B can return different points for the same query. A/B have no single fixed deployed CFE, so their query means describe their mixture of generated points.', '', 'Cluster bootstrap uses 2,000 draws with seed 20261122, sampling original dataset row IDs. All appearances of a row across folds and seeds stay together. Across-seed SD is also reported. Model-pool dependence across different queries is not covered by this bootstrap. Wilson intervals on pooled evaluation votes are descriptive binomial intervals; cluster intervals accompany them and account for repeated queries.', '', 'First-versus-later passing candidate analysis is unavailable. The unchanged GS entry point returns the nearest passing point in its successful shell and does not expose the complete candidate trace. E2 never influences selection. E2 is disjoint and freshly sampled at pool construction, but each candidate uses the same E2 within a setting.', '', 'D Bootstrap row fractions, member-order slopes, all metric denominators and query-level records are supplied in the CSVs. D uses five seeds while A/B/C diagnostics use their three existing seeds. Comparisons of means may reflect that difference. Stage 1.5 uses the existing environment and vendor commit; Stage 1 caches are read-only inputs.', '', '### Rerun', '', 'Activate betarce, then run `make stage1p5`. On Windows use `& "C:/Users/admin/miniconda3/envs/betarce/python.exe" work/src/run_stage1p5.py` after adding its environment and Library/bin to PATH. Model and query manifests resume by configuration digest. Email drafts are in drafts/email_betarce_authors.md and drafts/email_zhao_authors.md.']

 report=d.ROOT/'REPORT.md';text=report.read_text(encoding='utf8').split('\n## Stage 1.5')[0]

 report.write_text(text+'\n\n'+'\n'.join(lines)+'\n',encoding='utf8')

 (OUT/'findings.md').write_text('\n'.join(lines),encoding='utf8')



if __name__=='__main__':

 torch.set_num_threads(1)

 for protocol in 'ABC':

  for folder in sorted((OLD/protocol/OLD_HASH).iterdir()):

   if folder.is_dir() and folder.name.startswith(('diabetes_','fico_')):setting(folder,protocol)

 cfg=d.settings(False)

 for folder in sorted((OUT/'D'/cfg['config_hash']).iterdir()):

  if folder.is_dir():setting(folder,'D')

 summarize()

