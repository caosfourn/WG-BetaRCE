"""Stage 3 milestone 1. Read-only regression against the frozen Wine B1 run."""
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import phase_b_w1 as b
import wine_b1_decision as legacy
from stage3_metrics import summarize


def main():
    b.a.frozen()
    out=b.a.ROOT/'results/stage3/wine_b1_regression'
    out.mkdir(parents=True,exist_ok=True)
    results=[]
    provenance=hashlib.sha256()
    for job in b.jobs():
        loc=b.directory(job)
        endpoints=legacy.endpoint(job)
        def load(name):
            data=(loc/name).read_bytes()
            provenance.update(hashlib.sha256(data).digest())
            return json.loads(data)
        meta=load('manifest.json')
        world=load('done.json')
        if not world['guard']:
            raise ValueError(f'Unexpected guard status in frozen regression fixture: {job}')
        base=load('base.json')
        arm='trans_16_joint' if job[-1] else 'bootstrap_0_joint'
        records=load(arm+'.json')
        for k,d in b.a.SETTINGS:
            rows=[r for r in records if (r['k'],r['delta'])==(k,d)]
            stats=summarize(base,rows,k,d,25,.95)
            np.testing.assert_allclose([stats['coverage'],stats['yield_rate']],endpoints[d],atol=1e-12,rtol=0)
            old=b.a.summarize([{'base':q['ref'],str(k):r.get('ref')} for q,r in zip(base,rows)],k,d)
            np.testing.assert_allclose([stats['er'],stats['e2e']],[old['v'],old['e2e']],atol=1e-12,rtol=0)
            np.testing.assert_allclose(stats['distance'],np.mean([r['distance'] for r in rows if r['z'] is not None]),atol=1e-12,rtol=0)
            results.append(dict(fold=job[1],seed=job[2],condition=job[3],tau=job[4],arm=arm,
                k=k,delta=d,alpha=.95,n_eval=25,vendor_commit=meta['config']['commit'],**stats))
    df=pd.DataFrame(results)
    df.to_csv(out/'world_metrics.csv',index=False)
    (out/'manifest.json').write_text(json.dumps(dict(input_sha256=provenance.hexdigest(),
        design=b.DESIGN,source_hashes={p.name:b.a.digest(p) for p in [Path(__file__),Path(__file__).with_name('stage3_metrics.py')]},
        vendor_commit=meta['config']['commit'],config=dict(alpha=.95,settings=b.a.SETTINGS,seeds=list(range(410,420)),
        folds=[0,1,2],historical_eval_budget=25),worlds=len(b.jobs()),comparisons=len(df)),indent=2))
    print(f'PASS: {len(b.jobs())} worlds, {len(df)} world/settings, five regression metrics.')


if __name__=='__main__':
    main()
