import csv
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
rows=list(csv.DictReader((ROOT/'results/stage1/comparison.csv').open()))
lines=['# Stage 1 gap analysis','','Source: finalized Stage 1 comparison.csv. Differences are ours minus paper. Provisional limits are 0.03 ER and 15% other metrics. Adjusted decisions also require all three seed estimates. GS distance metrics pool scenarios.','','| Dataset | Scenario | Delta/method | Metric | Paper | A | B | C |','|---|---|---|---|---:|---:|---:|---:|']
for r in rows:
 if r['metric'] in ('er','dist'):lines.append('| '+' | '.join(r[k] for k in ['dataset','scenario','method','metric','paper','A_mean','B_mean','C_mean'])+' |')
lines+=['','## Family results','']
for ds in ('diabetes','fico'):
 for metric in ('er','l1','l2','plaus','dist'):
  group=[r for r in rows if r['dataset']==ds and r['metric']==metric]
  for p in 'ABC':
   failed=[r for r in group if r[p+'_pass_provisional']!='True']
   below=sum(float(r[p+'_diff'])<0 for r in failed);above=len(failed)-below
   adjusted=sum(r[p+'_pass']=='True' for r in group)
   lines.append(f'- {ds}, {metric}, {p}: {len(group)-len(failed)}/{len(group)} provisional passes; {adjusted}/{len(group)} adjusted passes. Failures are {below} below and {above} above the target.')
lines+=['','## Every cell and difference','','| Dataset | Scenario | Delta/method | Metric | Protocol | Difference | Provisional pass | Adjusted pass |','|---|---|---|---|---|---:|---|---|']
for r in rows:
 for p in 'ABC':lines.append('| '+' | '.join([r[k] for k in ['dataset','scenario','method','metric']]+[p,f'{float(r[p+"_diff"]):+.6f}',r[p+'_pass_provisional'],r[p+'_pass']])+' |')
(ROOT/'results/stage1p5/gap_analysis.md').write_text('\n'.join(lines),encoding='utf8')
