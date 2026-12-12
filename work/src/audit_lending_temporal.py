"""Streaming metadata-only audit. No model training and no borrower records output."""
import collections
import csv
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'results/temporal_audit'


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    path=ROOT/'data/lending_club/accepted_2007_to_2018Q4.csv'
    counts=collections.Counter()
    fields=['issue_d','loan_status','term','last_pymnt_d','last_credit_pull_d']
    missing=collections.Counter()
    rows=0
    with path.open(encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f)
        assert set(fields)<=set(reader.fieldnames)
        for row in reader:
            rows+=1
            counts[tuple((row.get(k) or '').strip() for k in fields[:3])]+=1
            missing.update(k for k in fields if not row.get(k))
            if rows%100000==0:
                print(f'{rows:,} rows scanned',flush=True)
    with (OUT/'lending_cohorts.csv').open('w',newline='',encoding='utf-8') as f:
        writer=csv.writer(f)
        writer.writerow(fields[:3]+['count'])
        writer.writerows((*key,n) for key,n in sorted(counts.items()))
    sha=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(8*1024*1024),b''):
            sha.update(block)
    result=dict(source='https://www.kaggle.com/datasets/wordsforthewise/lending-club',
        file=path.name,bytes=path.stat().st_size,sha256=sha.hexdigest(),rows=rows,missing=dict(missing),
        script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (OUT/'lending_manifest.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print('Audit completed',flush=True)


if __name__=='__main__':
    main()
