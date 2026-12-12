"""Two-look inference on completed world JSONs only."""
import json
import warnings
import numpy as np
from scipy.stats import norm
from phase_a_v3 import CACHE, GRID, SETTINGS, tasks, folder

ALPHA=.025
N=50000


def holm(p):
    order=np.argsort(p,kind='stable')
    out=np.empty(len(p))
    out[order]=np.minimum(1,np.maximum.accumulate(np.asarray(p)[order]*(len(p)-np.arange(len(p)))))
    return out


def paired(control,shift):
    return np.asarray(control,float)-np.asarray(shift,float)


def mean(a):
    with warnings.catch_warnings():
        warnings.simplefilter('ignore',RuntimeWarning)
        return np.nanmean(a,axis=-1)


def boot(a,ix):
    return mean(a[np.arange(3)[None,:,None],ix].reshape(len(ix),-1))


def metrics(rows,k,field):
    return np.array([r['metrics'][str(k)][field] for r in rows],float)


def report(seeds,quiet=False):
    seeds=list(seeds)
    data={}
    for job in tasks(seeds):
        q=folder(job)/'done.json'
        if not q.is_file():
            raise SystemExit('Incomplete look; analysis requires every planned world')
        from phase_a_v3 import DESIGN, PREREG, digest
        from pathlib import Path
        meta=json.loads((q.parent/'manifest.json').read_text())
        if (tuple(meta['job'])!=job or meta['design_sha256']!=DESIGN or meta['prereg_sha256']!=PREREG
                or meta['analysis']!=digest(Path(__file__))):
            raise SystemExit('World provenance mismatch')
        data[job]=json.loads(q.read_text())
        if tuple(data[job]['job'])!=job: raise SystemExit('World key mismatch')
    ix=np.random.default_rng(20261205).integers(len(seeds),size=(N,3,len(seeds)))
    cells=[]
    labels=[]
    for ds,grid in GRID.items():
        for direction,taus in grid.items():
            for tau in taus:
                blocks=[(ds,f,s) for f in range(3) for s in seeds]
                worlds=[data[b+(direction,tau)] for b in blocks]
                controls=[data[b+('control',0)] for b in blocks]
                for k,delta in SETTINGS:
                    ref=[r['primary'] for r in controls]
                    shifted=[r['primary'] for r in worlds]
                    def values(rows,field):
                        return metrics(rows,k,field).reshape(3,-1)
                    cov=values(shifted,'cov')
                    v=values(shifted,'v')
                    c0=values(ref,'cov')
                    def upper(arr):
                        draws=boot(arr,ix)
                        return np.nanquantile(draws,.95) if np.isfinite(draws).any() else np.nan
                    uc,uv=upper(cov),upper(v)
                    absolute=True if uc<.95 or uv<delta else (False if np.isfinite([uc,uv]).all() else None)
                    common=dict(dataset=ds,direction=direction,tau=tau,delta=delta,
                                ctrl_cov=float(mean(c0.ravel())),ctrl_V=float(mean(values(ref,'v').ravel())),
                                cov=float(mean(cov.ravel())),V=float(mean(v.ravel())),upper95_cov=uc,
                                upper95_V=uv,absolute=absolute,expected=len(worlds),
                                both_guard=sum(c['guard'] and w['guard'] for c,w in zip(controls,worlds)))
                    for field,margin in [('cov',.03),('rate',0.)]:
                        a,b=values(ref,field),values(shifted,field)
                        diff=paired(a,b)
                        good=np.isfinite(diff)
                        sample=diff[good]
                        n=len(sample)
                        est=float(np.mean(sample)) if n else np.nan
                        draws=boot(diff,ix)
                        noise=np.sort((draws-est)[np.isfinite(draws)])
                        valid=n>=15 and len(noise)>0 and np.ptp(noise)>1e-12
                        def pval(h):
                            return (1+len(noise)-np.searchsorted(noise,est-h))/(1+len(noise))
                        sd=np.std(sample,ddof=1) if n>1 else np.nan
                        cells.append(dict(**common,field=field,n=n,estimate=est,
                            sd0=np.std(a[good],ddof=1) if n>1 else np.nan,
                            sd1=np.std(b[good],ddof=1) if n>1 else np.nan,
                            sd_drop=sd,mde=margin+(norm.isf(ALPHA/18)+norm.ppf(.8))*sd/np.sqrt(n) if n else np.nan,
                            p=float(pval(margin)) if valid else 1.,valid=valid,noise=noise,
                            valid_draws=len(noise),upper=est-np.quantile(noise,ALPHA/18) if valid else np.nan,
                            sensitivity=[float(np.mean(np.nan_to_num(a,nan=lo)-np.nan_to_num(b,nan=1-lo))) for lo in (0,1)]))
                    for block,w,c,drop in zip(blocks,worlds,controls,paired(c0,cov).ravel()):
                        labels.append(dict(**common,fold=block[1],seed=block[2],drop=drop,
                            excess_pp=100*(w['primary']['width']-c['primary']['width']),
                            width=w['primary']['width'],control_width=c['primary']['width'],
                            control_id=list(block)+['control',0],
                            raw=w['raw'],tau1=w['tau1']))
    for field in ('cov','rate'):
        family=[r for r in cells if r['field']==field]
        ps=[r['p'] for r in family]
        for i,(r,adj) in enumerate(zip(family,holm(ps))):
            r['holm_p']=adj
            r['pass']=bool(adj<=ALPHA and r['valid'])
            noise=r.pop('noise')
            r['lower']=np.nan
            if r['valid']:
                lo,hi=-2.,2.
                for _ in range(45):
                    h=(lo+hi)/2
                    cp=ps.copy()
                    cp[i]=(1+len(noise)-np.searchsorted(noise,r['estimate']-h))/(1+len(noise))
                    if holm(cp)[i]<=ALPHA: lo=h
                    else: hi=h
                r['lower']=lo
    primary=[r for r in cells if r['field']=='cov']
    passes=all(any(r['pass'] for r in primary if r['dataset']==ds) for ds in GRID)
    futile=any(all(r['valid'] and r['upper']<=.03 and r['mde']<.10 for r in primary if r['dataset']==ds) for ds in GRID)
    verdict='G1_PRIME_PASS' if passes else 'PIVOT-NEG' if futile else 'INCONCLUSIVE'
    if quiet: return verdict
    print('G1_PRIME',verdict)
    def emit(x):
        print(json.dumps(x,default=float,ensure_ascii=False))
    for r in cells:
        emit({k:v for k,v in r.items() if k!='mde'} | {'interpretation':
             ('degradation relative to control + absolute undercoverage' if r['absolute'] else 'degradation relative to control')
             if r['pass'] and r['field']=='cov' else 'see absolute and family-specific flags'})
    if passes and all(r['direction']=='boundary_normal' for r in primary if r['pass']):
        print('worst-case-direction vulnerability')
    for ds,grid in GRID.items():
        for d,ts in grid.items():
            for t in ts:
                rows=[r for r in labels if (r['dataset'],r['direction'],r['tau'],r['delta'])==(ds,d,t,.8)]
                lower=np.array([r['tau1']==min(ts) for r in rows])
                upper=np.array([r['tau1']==max(ts) for r in rows])
                emit(dict(dataset=ds,direction=d,tau=t,n=len(rows),lower_only=np.mean(lower&~upper),
                          upper_only=np.mean(upper&~lower),both=np.mean(lower&upper),any_clip=np.mean(lower|upper)))
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(4,2,figsize=(11,14),squeeze=False)
    for axis,(ds,d,kdelta) in zip(axes.flat,((ds,d,de) for ds in GRID for d in GRID[ds] for _,de in SETTINGS)):
        for t in GRID[ds][d]:
            rs=[r for r in labels if (r['dataset'],r['direction'],r['delta'],r['tau'])==(ds,d,kdelta,t)]
            axis.scatter([r['excess_pp'] for r in rs],[100*r['drop'] for r in rs],label=str(t),s=10)
        axis.axhline(3,color='grey'); axis.axvline(0,color='grey')
        axis.set(title=f'{ds} {d} delta={kdelta}',xlabel='Excess disagreement (pp)',ylabel='Coverage drop (pp)')
        axis.legend()
    fig.tight_layout()
    stem=CACHE/f'look_{len(seeds)}'
    fig.savefig(stem.with_suffix('.png')); plt.close(fig)
    stem.with_suffix('.jsonl').write_text('\n'.join(json.dumps(r,default=float) for r in labels))
    print('WORLD_LABELS_AND_PLOT',stem,'missing pairs',sum(not np.isfinite(r['drop']) for r in labels))
    # Oracle subset is descriptive (three blocks per level).
    for r in primary:
        ds,d,t,de=(r[a] for a in ('dataset','direction','tau','delta'))
        k=32 if de==.8 else 64
        o=[data[(ds,f,352,d,t)]['oracle'] for f in range(3)]
        c=[data[(ds,f,352,'control',0)]['oracle'] for f in range(3)]
        oc,ov=metrics(o,k,'cov'),metrics(o,k,'v')
        emit(dict(oracle=[ds,d,t,de],paired_drop=mean(paired(metrics(c,k,'cov'),oc)),cov=mean(oc),V=mean(ov),
                  absolute='undefined: one seed/fold',G1='descriptive'))
    print('MDE absolute mean drop, 80% power, paired observed SD, null margin 0.03')
    for r in primary: print(r['dataset'],r['direction'],r['tau'],r['delta'],r['n'],r['mde'])
    print('INCONCLUSIVE',verdict=='INCONCLUSIVE','extension',verdict=='INCONCLUSIVE' and len(seeds)==10)
    return verdict
