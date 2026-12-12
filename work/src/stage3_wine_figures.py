"""Cache-only reporting for the 60 matched Wine F1 worlds."""
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import stage3_wine_f1 as w


ARMS={'bootstrap_0_joint':'Bootstrap','full_1_joint':'WassFull κ=1',
      'trans_1_joint':'WassTrans κ=1','trans_16_joint':'WassTrans κ=16'}


def main():
    frames=[]
    costs=[]
    for job in w.jobs():
        loc=w.output(job)
        assert json.loads((loc/'done.json').read_text())['config_hash']==w.KEY
        q=pd.read_csv(loc/'queries.csv').assign(direction=job[3],fold=job[1],seed=job[2])
        assert len(q)==240 and q.certified.all()
        frames.append(q)
        for arm in ARMS:
            pool=w.b.directory(job)/('bootstrap' if arm=='bootstrap_0_joint' else arm)
            count=100 if arm=='bootstrap_0_joint' else 64
            # Adjacent checkpoint timestamps include serialization and scheduling.
            span=(pool/str(count-1)/'model.joblib').stat().st_mtime-(pool/'0/model.joblib').stat().st_mtime
            assert span>0
            costs.append(dict(fold=job[1],seed=job[2],direction=job[3],arm=arm,pool_size=count,
                              estimated_seconds_per_fit=span/(count-1)))
    data=pd.concat(frames,ignore_index=True)
    keys=['direction','arm','delta']
    curve=data.groupby(keys+['votes']).agg(cfes=('idx','size'),bound=('lower','mean'),
        observed=('validity','mean')).reset_index()
    curve['weighted_gap']=curve.cfes*(curve.observed-curve.bound).abs()
    groups=curve.groupby(keys)
    gap=(groups.weighted_gap.sum()/groups.cfes.sum()).rename('pooled_ece')
    summary=data.groupby(keys).agg(cfes=('idx','size'),mean_bound=('lower','mean'),
        mean_validity=('validity','mean'),base_search_s=('base_seconds','mean'),
        robust_search_s=('robust_seconds','mean')).join(gap).reset_index()
    construction=pd.DataFrame(costs)
    summary=summary.merge(construction.groupby(['direction','arm']).estimated_seconds_per_fit.mean(),
                          on=['direction','arm'],validate='many_to_one')
    out=w.ROOT/'report'
    out.mkdir(exist_ok=True)
    curve.to_csv(out/'calibration.csv',index=False)
    summary.to_csv(out/'runtime_calibration.csv',index=False)
    construction.to_csv(out/'construction_estimates.csv',index=False)
    worlds=pd.read_csv(w.ROOT/'worlds.csv')
    for mode in ['calibration','coverage_distance']:
        fig,axes=plt.subplots(2,2,figsize=(9,7),sharey=True,layout='constrained')
        for row,direction in enumerate(['boundary_normal','random']):
            for col,delta in enumerate([.8,.9]):
                ax=axes[row,col]
                for arm,label in ARMS.items():
                    if mode=='calibration':
                        g=curve[(curve.direction==direction)&(curve.delta==delta)&(curve.arm==arm)]
                        ax.plot(g.bound,g.observed,'o-',label=label,ms=4)
                    else:
                        g=worlds[(worlds.direction==direction)&(worlds.delta==delta)&(worlds.arm==arm)]
                        ax.plot(g.distance.mean(),g.coverage.mean(),'o',label=label,ms=8)
                if mode=='calibration': ax.plot([delta,1],[delta,1],':',color='grey')
                ax.set_title(f"{direction.replace('_',' ')} · δ={delta}")
                ax.grid(alpha=.2)
                ax.set_xlabel('Jeffreys lower bound' if mode=='calibration' else 'Mean L1 distance to base')
                if col==0: ax.set_ylabel('Observed validity' if mode=='calibration' else 'Coverage')
        axes[0,0].legend(fontsize=8)
        fig.savefig(out/(mode+'.png'),dpi=180)
        plt.close(fig)
    w.b.a.save(out/'manifest.json',dict(config=w.CFG,parent_key=w.KEY,code=w.b.a.digest(Path(__file__)),
        commit=w.verify(w.jobs()[0])['commit'],worlds=len(w.jobs()),rows=len(data)))
    print(summary[summary.delta==.9].round(4).to_string(index=False))


if __name__=='__main__':
    main()
