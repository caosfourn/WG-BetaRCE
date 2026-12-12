"""Unified query-level metrics. Historical adapters explicitly supply their budgets."""
import numpy as np
from scipy.stats import beta


def assert_model_roles(roles, seed_streams, min_eval=100):
    names={'guide','cert','eval'}
    if set(roles)!=names or set(seed_streams)!=names or len(set(seed_streams.values()))!=3:
        raise ValueError('Require three distinct role streams')
    if len(roles['eval'])<min_eval or not roles['cert']:
        raise ValueError('Insufficient evaluation or certification budget')
    models=[m for group in roles.values() for m in group]
    for keys in ([id(m) for m in models],[m.checkpoint_id for m in models],[m.identity for m in models]):
        if None in keys or len(set(keys))!=len(keys):
            raise ValueError('Duplicate or missing model identity')


def summarize(base, rows, k, delta, n_eval, alpha):
    ids=[r['idx'] for r in base]
    if len(set(ids))!=len(ids) or ids!=[r['idx'] for r in rows]:
        raise ValueError('Query cohort mismatch')
    valid=[]; bounds=[]; distances=[]; end=[]
    quantiles=beta.ppf(1-alpha,np.arange(k+1)+.5,k-np.arange(k+1)+.5)
    for q,r in zip(base,rows):
        if r['k']!=k or r['delta']!=delta:
            raise ValueError('Inconsistent setting')
        if q['z'] is None:
            if r['z'] is not None:
                raise ValueError('Robust CFE without base')
            continue
        item=q if r['z'] is None else r
        if not 0<=item['ref']<=n_eval:
            raise ValueError('Invalid evaluation count')
        v=item['ref']/n_eval
        end.append(v)
        if r['z'] is not None:
            if not 0<=r['votes']<=k or quantiles[r['votes']]<delta:
                raise ValueError('Invalid certificate')
            valid.append(v)
            bounds.append(quantiles[r['votes']])
            distances.append(float(np.linalg.norm(np.subtract(r['z'],q['z']),ord=1)))
    avg=lambda x:float(np.mean(x)) if len(x) else np.nan
    return dict(queries=len(base),base=len(end),cert=len(valid),no_recourse=len(base)-len(end),
                posthoc_fail=len(end)-len(valid),yield_rate=len(valid)/len(end) if end else np.nan,
                er=avg(valid),coverage=avg(np.asarray(valid)>=delta),e2e=avg(end),
                distance=avg(distances),mean_lower_bound=avg(bounds))
