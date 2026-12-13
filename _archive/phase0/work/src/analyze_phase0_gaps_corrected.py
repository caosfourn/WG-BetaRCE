"""Additional cache-only Phase 0 diagnostics; deliberately cannot train models."""
from __future__ import annotations
import csv, json, sys
from collections import defaultdict
from pathlib import Path
from statistics import median
import joblib
import numpy as np
from scipy.stats import spearmanr

sys.path.insert(0, "work/src")
import stage1p5 as d
import stage2p5 as p

ROOT = Path.cwd()
OUT = ROOT / "results/stage2p5"
EDC = OUT / "phase0/edc1ae9a1703ff665095ae85824ef99314d4acf0ba5b1ac7b3b5377c0696e860"
DF = OUT / "phase0/dfdae31512c9ddbdef872e21d36b5d9bb7b173e9ac1407d332aa2def4d1dcaf1"
FAM = {"F0": 0, "F1": 1, "F2": 2, "F3": 3, "F4": 4}
DIR = {"none": 0, "random": 1, "pc1": 2, "boundary_normal": 3}
KEY = ("dataset", "fold", "seed", "family", "direction", "magnitude")

def load(path): return json.loads(path.read_text(encoding="utf-8"))
def write(path, rows):
    fields = sorted({k for row in rows for k in row}) if rows else []
    with path.open("w", newline="", encoding="utf-8") as h:
        w = csv.DictWriter(h, fields); w.writeheader(); w.writerows(rows)
def selected():
    for root in (EDC, DF):
        for complete in root.rglob("complete.json"):
            meta = load(complete)
            # Full corrected set: Diabetes from EDC, Wine/HELOC from DF.
            if root == EDC and meta["dataset"] != "diabetes": continue
            side = complete.with_name("frame_metrics_corrected.json") if meta.get("references_trained") else complete.with_name("guard_metrics_corrected.json")
            if not side.exists(): raise RuntimeError(f"missing corrected sidecar {side}")
            t1 = [r for r in load(side) if r["frame"] == "t1"]
            if len(t1) != 1: raise RuntimeError(side)
            row = dict(meta); row.update(t1[0]); row["folder"] = str(complete.parent)
            yield row
def guard(row): return bool(row["corrected_guard_pass"])
def med(vals): return median(vals) if vals else None

def sample_chain(row):
    """Recreate F0/F2 row-index ancestry; no World construction or training."""
    dataset, fold, seed, family, direction, magnitude = (row[k] for k in KEY)
    prep = d.DatasetPreprocessor(d.Dataset(dataset), random_state=345, cross_validation_folds=3, fold_idx=fold, one_hot=True)
    train, _, y, _ = prep.get_data(); x0 = train.to_numpy(float); y0 = np.asarray(y)
    streams = np.random.SeedSequence([seed, fold, FAM[family], DIR[direction]]).spawn(4)
    r0, r1 = [np.random.default_rng(q) for q in streams[:2]]
    if family == "F0":
        i1 = r0.choice(len(x0), len(x0), replace=True)
        i2local = r1.choice(len(i1), len(i1), replace=True)
        i2 = i1[i2local]
    elif family == "F2":
        preliminary = None
        if direction == "boundary_normal":
            preliminary = joblib.load(Path(row["folder"]) / "generation_theta0/model.joblib")
        u0 = p.draw_direction(direction, x0, preliminary, r0)
        w1 = np.exp(np.clip(magnitude * (x0 @ u0), -30, 30)); w1 /= w1.sum()
        i1 = r0.choice(len(x0), len(x0), replace=True, p=w1)
        # theta1 direction is based on T1 and consumes only random-direction RNG.
        x1 = x0[i1]
        model = joblib.load(Path(row["folder"]) / "M/model.joblib") if direction == "boundary_normal" else None
        u1 = p.draw_direction(direction, x1, model, r1)
        w2 = np.exp(np.clip(magnitude * (x1 @ u1), -30, 30)); w2 /= w2.sum()
        i2 = i1[r1.choice(len(i1), len(i1), replace=True, p=w2)]
    else: raise ValueError(family)
    def summary(ix):
        nuniq = len(np.unique(ix)); return nuniq / len(x0), len(ix) / nuniq
    a, ma = summary(i1); b, mb = summary(i2)
    return dict(dataset=dataset, fold=fold, seed=seed, family=family, direction=direction, magnitude=magnitude,
                t1_distinct_t0_fraction=a, t1_mean_row_multiplicity=ma,
                t2_distinct_t0_fraction=b, t2_mean_row_multiplicity=mb)

def main():
    rows = list(selected())
    missing = [r for r in rows if not r["references_trained"] and guard(r)]
    missing_out = [{k:r[k] for k in KEY} | {"corrected_balanced_accuracy":r["corrected_balanced_accuracy"], "corrected_positive_fraction":r["corrected_positive_fraction"]} for r in missing]
    write(OUT / "phase0_missing_references_v2_corrected.csv", missing_out)
    chain = [sample_chain(r) for r in rows if r["family"] in ("F0", "F2")]
    write(OUT / "phase0_chain_rows_v2_corrected.csv", chain)
    chain_summary=[]; chain_groups=defaultdict(list)
    for row in chain: chain_groups[(row['dataset'],row['family'])].append(row)
    for (ds, fam), rs in sorted(chain_groups.items()):
        chain_summary.append(dict(dataset=ds,family=fam,n_worlds=len(rs),
            t1_distinct_t0_fraction_mean=np.mean([x['t1_distinct_t0_fraction'] for x in rs]),
            t2_distinct_t0_fraction_mean=np.mean([x['t2_distinct_t0_fraction'] for x in rs]),
            t1_mean_row_multiplicity_mean=np.mean([x['t1_mean_row_multiplicity'] for x in rs]),
            t2_mean_row_multiplicity_mean=np.mean([x['t2_mean_row_multiplicity'] for x in rs])))
    write(OUT / "phase0_chain_summary_v2_corrected.csv", chain_summary)
    f0=defaultdict(list)
    for r in rows:
        if r['family']=='F0' and r['references_trained']:
            f0[(r['dataset'],r['fold'])].append(r)
    floors={k:(np.mean([x['corrected_hard_disagreement'] for x in v]),np.mean([x['corrected_probability_mae'] for x in v])) for k,v in f0.items()}
    groups=defaultdict(list)
    for r in rows: groups[tuple(r[k] for k in ('dataset','family','direction','magnitude'))].append(r)
    mapping=[]
    for k, rs in sorted(groups.items()):
        refs=[r for r in rs if r['references_trained']]
        hard=[r['corrected_hard_disagreement'] for r in refs]
        prob=[r['corrected_probability_mae'] for r in refs]
        excess_h=[]; excess_p=[]
        for r in refs:
            fl=floors.get((r['dataset'],r['fold']))
            if fl: excess_h.append(r['corrected_hard_disagreement']-fl[0]); excess_p.append(r['corrected_probability_mae']-fl[1])
        ex=med(excess_h)
        reason = 'no_reference' if not refs else ('no_f0_floor' if ex is None else ('below_1pp' if ex < .01 else ('above_10pp' if ex > .10 else 'in_range')))
        mapping.append(dict(dataset=k[0],family=k[1],direction=k[2],magnitude=k[3],n_worlds=len(rs),n_reference_worlds=len(refs),
            median_hard_disagreement=med(hard),median_probability_mae=med(prob),
            median_excess_hard_disagreement_pp=None if ex is None else 100*ex,
            median_excess_probability_mae=med(excess_p),retention_decision=reason))
    write(OUT / "phase0_mapping_detail_v2_corrected.csv",mapping)
    matched=[]
    for r in mapping:
        if r['family'] in ('F1','F2'):
            matched.append(r)
    write(OUT / "phase0_matched_directions_v2_corrected.csv",matched)
    corr=[]
    for label, rs in [('pooled',rows)]+[(f'{ds}|{fam}|{dire}|{mag}',v) for (ds,fam,dire,mag),v in groups.items() if fam in ('F1','F2','F3')]:
        use=[r for r in rs if r['family'] in ('F1','F2','F3') and (r['oracle_t1_t2'] is not None or r.get('realized_w2_t1_t2') is not None)]
        if not use: continue
        x=np.array([r['epsilon_data'] for r in use]); y=np.array([r['oracle_t1_t2'] if r['oracle_t1_t2'] is not None else r['realized_w2_t1_t2'] for r in use])
        rho,pv=spearmanr(x,y) if len(use)>=2 and np.ptp(x)>0 and np.ptp(y)>0 else (np.nan,np.nan)
        corr.append(dict(group=label,n_worlds=len(use),spearman_rho=rho,spearman_pvalue=pv,epsilon_varies=bool(np.ptp(x)>0),future_shift_varies=bool(np.ptp(y)>0)))
    write(OUT / "phase0_epsilon_correlation_v2_corrected.csv",corr)
    md = OUT / "phase0_cache_analysis_v2_corrected.md"
    byfam=defaultdict(list)
    for r in missing: byfam[(r['family'],r['magnitude'])].append(r)
    lines=["# Phase 0 cache-only diagnostics (corrected)","","## Missing corrected-guard-passing references","",f"There are **{len(missing)}** corrected-guard-passing worlds without 25 reference models.",""]
    for (fam,mag),rs in sorted(byfam.items()): lines.append(f"- {fam}, magnitude {mag}: {len(rs)} worlds.")
    lines += ["", "Excluding them makes mapping conditional on the old guard/reference-training decision. It can bias medians when these worlds have different model width; it is not missing at random.", "", "## Chain provenance", "", "The generator applies resampling to the previous window, not directly to T0: `rows = rng.choice(n, n, replace=True)` in `apply_family` for F0, and the same weighted `rng.choice` for F2. In `World.__init__`, `_t2_x` is formed by `apply_family(family, t1_all, ..., r1)`. Thus F0/F2 chain ancestry can thin distinct T0 support; see `phase0_chain_summary_v2_corrected.csv`.", "", "## Corrected guard/query path", "", "The corrected evaluator builds T1-frame held-out rows with `side_transform(world.xt, world.ytest, family, magnitude, u0, ...)`, then computes `balanced_accuracy_score(y, mp > .5)` and the predicted-positive fraction on those rows. It does not yet change the stored Phase A query generator. Therefore current cached query cohorts are **not demonstrated** to come from T1-frame rows; the needed future generator change is to draw the 30 query indices from this `t1x, t1y` frame before Growing Spheres.", "", "## Magnitudes", "", "`world_jobs` chooses one grid `magnitude` per world; `World.__init__` passes that same scalar to both T0→T1 and T1→T2. Only directions/RNG streams theta0/theta1 are independent. Within-level correlations are undefined whenever either quantity is constant; see `phase0_epsilon_correlation_v2_corrected.csv`."]
    md.write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(f'wrote cache-only diagnostics: {len(rows)} worlds; {len(missing)} missing-reference corrected-pass worlds')
if __name__=='__main__': main()
