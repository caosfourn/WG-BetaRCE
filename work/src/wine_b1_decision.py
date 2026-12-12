"""First-look Wine primary test. Never emit interim results."""
import json
import numpy as np
import phase_b_w1 as b


def endpoint(job):
    path=b.directory(job)
    read=lambda name: json.loads((path/name).read_text())
    manifest=read('manifest.json')
    if manifest['decision_runner']!=b.a.digest(b.Path(__file__)) or manifest['b0_rules']!=b.RULES_HASH:
        raise ValueError('Decision or calibration provenance mismatch')
    if manifest['job']!=list(job) or manifest['design']!=b.DESIGN or manifest['runner']!=b.a.digest(b.Path(b.__file__)):
        raise ValueError('World provenance mismatch')
    world=read('done.json')
    if world['job']!=list(job):
        raise ValueError('World key mismatch')
    if not world['guard']:
        return {}
    base=read('base.json')
    arm='trans_16_joint' if job[-1] else 'bootstrap_0_joint'
    records=read(arm+'.json')
    result={}
    for k,d in b.a.SETTINGS:
        rows=[r for r in records if (r['k'],r['delta'])==(k,d)]
        if [r['idx'] for r in rows]!=[r['idx'] for r in base]:
            raise ValueError('Cohort mismatch')
        valid=[r['ref']/25 for r in rows if r['z'] is not None]
        n=sum(r['z'] is not None for r in base)
        result[d]=[np.mean(np.asarray(valid)>=d) if valid else np.nan,len(valid)/n if n else np.nan]
    return result


def report():
    jobs=b.jobs()
    if not all((b.directory(j)/'done.json').exists() for j in jobs):
        raise SystemExit('First look requires all 150 worlds.')
    data={j:endpoint(j) for j in jobs}
    ix=np.random.default_rng(20261205).integers(10,size=(50000,3,10))
    pvalues=[]
    for direction in ['boundary_normal','random']:
        for _,d in b.a.SETTINGS:
            drops=[]
            for f in range(3):
                for s in range(410,420):
                    key=('wine_quality',f,s)
                    control=data[key+('control',0)].get(d,[np.nan]*2)
                    shift=data[key+(direction,b.GRID[direction][0])].get(d,[np.nan]*2)
                    drops.append(np.subtract(control,shift))
            for field,margin,x in zip(['coverage','yield'],[.03,.05],np.asarray(drops).T):
                n=np.isfinite(x).sum()
                if n<15:
                    pvalues.append(1.)
                    print(direction,d,field,'unevaluable',n)
                    continue
                x=x.reshape(3,10)
                est=np.nanmean(x)
                values=x[np.arange(3)[None,:,None],ix]
                sums=np.nansum(values,axis=(1,2))
                counts=np.sum(np.isfinite(values),axis=(1,2))
                noise=sums[counts>0]/counts[counts>0]-est
                p=(1+np.count_nonzero(noise<=est-margin))/(1+len(noise))
                upper=est-np.quantile(noise,.025/4/2)
                pvalues.append(p)
                print(direction,d,field,'pairs',n,'drop',round(est,5),'upper',round(upper,5),'p',round(p,6))
    # Non-evaluable WassFull retains its multiplicity slot, with p=1.
    adjusted=min(1.,2*max(pvalues))
    print('Wine Holm-adjusted WassTrans p',adjusted,'scope alpha',.025/4)
    print('Tier 2 Wine' if adjusted<=.025/4 else 'Wine Tier 2 not established at first look')


if __name__=='__main__':
    report()
