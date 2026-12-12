"""Post-run descriptive contrast of two frozen WassTrans budgets on matched worlds."""
import numpy as np
import pandas as pd
import stage3_wine_f1 as w


def main():
    frames=[]
    for job in w.jobs():
        loc=w.output(job)
        summary=pd.read_csv(loc/'summary.csv')
        queries=pd.read_csv(loc/'queries.csv')
        assert len(summary)==8 and len(queries)==240
        for row in summary.itertuples():
            group=queries[(queries.arm==row.arm)&(queries.delta==row.delta)]
            assert group.idx.nunique()==30
            validity=group.validity.dropna()
            assert len(validity)==row.cert
            np.testing.assert_allclose([validity.mean(),(validity>=row.delta).mean(),group.distance.mean()],
                                       [row.er,row.coverage,row.distance],atol=1e-12,rtol=0)
        frames.append(summary.assign(fold=job[1],seed=job[2],direction=job[3]))
    worlds=pd.concat(frames,ignore_index=True)
    pd.testing.assert_frame_equal(worlds,pd.read_csv(w.ROOT/'worlds.csv'))
    records=[]
    for (direction,delta),group in worlds.groupby(['direction','delta']):
        metrics=['coverage','distance']
        paired=group.set_index(['arm','fold','seed'])[metrics]
        diff=(paired.loc['trans_16_joint']-paired.loc['trans_1_joint']).sort_index()
        assert len(diff)==30 and not diff.isna().any().any()
        values=diff.to_numpy().reshape(3,10,2)
        ix=np.random.default_rng(345).integers(10,size=(5000,3,10))
        draws=values[np.arange(3)[None,:,None],ix].mean(axis=(1,2))
        for i,metric in enumerate(metrics):
            lo,hi=np.quantile(draws[:,i],[.025,.975])
            records.append(dict(direction=direction,delta=delta,metric=metric,pairs=len(diff),
                paired_difference=diff[metric].mean(),lower95=lo,upper95=hi))
    pd.DataFrame(records).to_csv(w.ROOT/'trans16_minus_trans1.csv',index=False)
    print('Verified 60 worlds, 480 settings, 14400 query-setting records.')


if __name__=='__main__':
    main()
