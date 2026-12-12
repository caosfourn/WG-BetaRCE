"""Cache-only log-tau interpolation proposals for Phase 0b V3."""
import csv, math
from pathlib import Path
root=Path.cwd(); inp=root/'results/stage2p5/phase0_mapping_detail_v2_corrected.csv'; out=root/'results/stage2p5/phase0b_tau_proposals_v3.csv'
rows=list(csv.DictReader(inp.open(encoding='utf8'))); targets=(3.,6.,10.); result=[]
for ds in ('wine_quality','fico'):
 for dire in ('random','boundary_normal'):
  pts=sorted([(float(r['magnitude']),float(r['median_excess_hard_disagreement_pp'])) for r in rows if r['dataset']==ds and r['family']=='F1' and r['direction']==dire and r['median_excess_hard_disagreement_pp']!=''])
  for target in targets:
   crosses=[(a,b) for a,b in zip(pts,pts[1:]) if (a[1]-target)*(b[1]-target)<=0]
   if crosses: a,b=min(crosses,key=lambda z:abs((z[0][1]+z[1][1])/2-target)); mode='log-linear interpolation'
   else:
    a,b=pts[-2:]; mode='log-linear extrapolation above observed range' if target>max(y for _,y in pts) else 'log-linear extrapolation below observed range'
   slope=(b[1]-a[1])/(math.log(b[0])-math.log(a[0])); tau=math.exp(math.log(a[0])+(target-a[1])/slope)
   result.append({'dataset':ds,'direction':dire,'target_excess_pp':target,'tau_proposed':tau,'anchor_tau_low':a[0],'anchor_excess_low_pp':a[1],'anchor_tau_high':b[0],'anchor_excess_high_pp':b[1],'mode':mode,'uncertainty':'provisional: chained F0 floor; <=3 folds/anchor; monotonic log-linear response assumed'})
with out.open('w',newline='',encoding='utf8') as f:
 w=csv.DictWriter(f,fieldnames=result[0]); w.writeheader(); w.writerows(result)
print(out)
