"""Training/timing smoke on past calibration cohorts only; no performance claim."""
import json
import hashlib
import time
from pathlib import Path
import numpy as np
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import balanced_accuracy_score
import stage2p5 as p


def main():
    root=p.d.ROOT/'results/temporal_audit/prepared_v1'
    source=Path((root/'latest.txt').read_text())
    spec=json.loads((source/'done.json').read_text())
    data=p.pd.read_csv(source/'lending_compact.csv')
    key=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    out=source/'smoke'/key
    out.mkdir(exist_ok=True,parents=True)
    p.torch.set_num_threads(1)
    # Timing-only cap, selected without target stratification or future outcomes.
    current=data[data.year==2012].sample(n=min(2000,(data.year==2012).sum()),random_state=345)
    future=data[data.year==2013].sample(n=min(2000,(data.year==2013).sum()),random_state=346)
    perm=np.random.RandomState(42).permutation(len(current))
    tr,va,held=np.split(perm,[int(.64*len(current)),int(.8*len(current))])
    imp=SimpleImputer(strategy='median')
    scale=StandardScaler()
    x=current[spec['features']].to_numpy()
    if np.isnan(x[tr]).all(axis=0).any():raise ValueError('All-missing training feature requires review')
    imp.fit(x[tr]);scale.fit(imp.transform(x[tr]))
    transform=lambda a:scale.transform(imp.transform(a))
    x=transform(x);xf=transform(future[spec['features']].to_numpy())
    y=current.default.to_numpy();yf=future.default.to_numpy()
    config=dict(parent=spec,script_sha256=key,seed=345,train_cap=2000,mode='timing_only',future_year=2013)
    (out/'config.json').write_text(json.dumps(config,indent=2))
    begin=time.perf_counter()
    m=p.cached(out,'M',lambda:p.s.train('NN',x[tr],y[tr],x[va],y[va],345,0))
    prob=m.predict_proba(x[held])
    result=dict(ba=balanced_accuracy_score(y[held],prob>.5),positive=float(np.mean(prob>.5)),
                model_seconds=time.perf_counter()-begin)
    cut=int(.8*len(future))
    refs=[p.cached(out,f'ref/{i}',lambda i=i:p.s.train('NN',xf[:cut],yf[:cut],xf[cut:],yf[cut:],900+i,0)) for i in range(3)]
    result['disagreement']=float(np.mean([r.predict_crisp(x[held])!=(prob>.5) for r in refs]))
    result['seconds']=time.perf_counter()-begin
    (out/'result.json').write_text(json.dumps(result,indent=2))
    print(result)


if __name__=='__main__':main()
