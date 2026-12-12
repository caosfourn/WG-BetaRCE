"""Streaming extraction. Outputs are retrospective cohorts, with no future-fitted transforms."""
import collections
import hashlib
import json
import os
from pathlib import Path
import subprocess
import pandas as pd

ROOT=Path(__file__).resolve().parents[2]
FEATURES=['loan_amnt','annual_inc','dti','delinq_2yrs','inq_last_6mths','open_acc','pub_rec',
          'revol_bal','revol_util','total_acc']
FICO=['fico_range_low','fico_range_high']


def main():
    source=ROOT/'data/lending_club/accepted_2007_to_2018Q4.csv'
    root=ROOT/'results/temporal_audit/prepared_v1'
    root.mkdir(parents=True,exist_ok=True)
    spec=dict(script=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              source_size=source.stat().st_size,source_mtime=source.stat().st_mtime_ns,
              features=FEATURES+['fico_midpoint'],years=[2011,2012,2013,2014],
              commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip())
    key=hashlib.sha256(json.dumps(spec,sort_keys=True).encode()).hexdigest()
    out=root/key
    out.mkdir(exist_ok=True)
    spec['config_hash']=key
    if (out/'done.json').exists():
        print('Already complete',out)
        return
    cols=['id','issue_d','term','loan_status']+FEATURES+FICO
    audit=collections.Counter();parts=[]
    for index,chunk in enumerate(pd.read_csv(source,usecols=cols,dtype=str,chunksize=100000)):
        audit['input_rows']+=len(chunk)
        dates=pd.to_datetime(chunk.issue_d,format='%b-%Y',errors='coerce')
        audit['invalid_issue_date']+=int(dates.isna().sum())
        eligible=dates.dt.year.isin(spec['years'])&chunk.term.str.strip().eq('36 months')
        audit['eligible_before_status']+=int(eligible.sum())
        selected=chunk.loc[eligible].copy()
        if not selected.loan_status.isin(['Fully Paid','Charged Off']).all():
            raise ValueError('Unexpected unresolved cohort label')
        selected['issue_date']=dates.loc[eligible].dt.strftime('%Y-%m-%d')
        selected['default']=selected.loan_status.eq('Charged Off').astype(int)
        for col in FEATURES+FICO:
            converted=pd.to_numeric(selected[col],errors='coerce')
            malformed=selected[col].notna()&converted.isna()
            if malformed.any():raise ValueError(f'Malformed numeric column {col}')
            selected[col]=converted
        if (selected.fico_range_low>selected.fico_range_high).any():
            raise ValueError('Inverted FICO bounds')
        selected['fico_midpoint']=selected[FICO].mean(axis=1,skipna=False)
        selected=selected[['id','issue_date','default']+spec['features']]
        path=out/f'part_{index:03d}.csv'
        # Restart uses deterministic parts; previously completed parts are verified.
        encoded=selected.to_csv(index=False).encode()
        if path.exists() and path.read_bytes()!=encoded:
            raise ValueError('Existing shard differs')
        if not path.exists():
            temp=path.with_suffix('.partial');temp.write_bytes(encoded);os.replace(temp,path)
        parts.append(path)
        audit['selected_rows']+=len(selected)
        print('scanned',audit['input_rows'],'kept',audit['selected_rows'],flush=True)
    frame=pd.concat([pd.read_csv(p,dtype={'id':str}) for p in parts],ignore_index=True)
    if frame.id.isna().any() or frame.id.duplicated().any():raise ValueError('Missing or duplicate loan IDs')
    frame['year']=frame.issue_date.str[:4].astype(int)
    frame.groupby('year').agg(rows=('id','size'),defaults=('default','sum')).to_csv(out/'cohorts.csv')
    stats=[]
    for year,g in frame.groupby('year'):
        for name in spec['features']:
            v=g[name]
            stats.append(dict(year=int(year),feature=name,missing=int(v.isna().sum()),
                minimum=v.min(),median=v.median(),maximum=v.max()))
    pd.DataFrame(stats).to_csv(out/'feature_audit.csv',index=False)
    frame.to_csv(out/'lending_compact.csv',index=False)
    sba=pd.read_csv(ROOT/'data/sba/breast_cancer.csv')
    sba['approval_date']=pd.to_datetime(sba.ApprovalDate,unit='D',origin='1960-01-01')
    assert ((sba.approval_date.dt.year+(sba.approval_date.dt.month>=10).astype(int))==sba.ApprovalFY).all()
    sba.groupby(sba.approval_date.dt.year).agg(rows=('Default','size'),defaults=('Default','sum')).to_csv(out/'sba_cohorts.csv')
    digest=hashlib.sha256()
    with source.open('rb') as f:
        for block in iter(lambda:f.read(8*1024*1024),b''):digest.update(block)
    spec.update(source_sha256=digest.hexdigest(),audit=dict(audit),rows=len(frame))
    (out/'done.json').write_text(json.dumps(spec,indent=2),encoding='utf-8')
    (root/'latest.txt').write_text(str(out),encoding='utf-8')
    print('Complete',out,flush=True)


if __name__=='__main__':main()
