"""Aggregate complete Stage 1 runs. Only this entry point reads paper targets."""
import json
from hashlib import sha256
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml
from stage1 import ROOT, OUT, settings, jobs, atomic

METRICS = ["er","l1","l2","plaus","dist"]
KEY = ["dataset","scenario","method","metric"]

def save(frame,path,cfg):
    frame = frame.assign(commit=cfg["commit"],config_hash=cfg["config_hash"])
    atomic(path,lambda p:frame.to_csv(p,index=False))

def read_setting(folder, kind, cfg):
    frames = []
    for q in range(cfg["queries"]):
        data = pd.read_csv(folder/kind/f"query_{q}.csv",dtype={"method":str})
        expected = cfg["evaluation_models"]
        if not data.groupby("method").size().eq(expected).all():
            raise ValueError(f"Incomplete query {folder} {q}")
        frames.append(data)
    rows = pd.concat(frames,ignore_index=True)
    if rows.row_id.nunique()!=cfg["queries"] or not rows.config_hash.eq(cfg["config_hash"]).all():
        raise ValueError(f"Query selection or configuration differs in {folder}")
    per_query = rows.groupby(["query","method"])
    if not per_query.evaluation_id.nunique().eq(cfg["evaluation_models"]).all():
        raise ValueError(f"Repeated or missing evaluation model in {folder}")
    if rows.protocol.iloc[0]=="C":
        if per_query.status.nunique().max()!=1 or ("cf" in rows and per_query.cf.nunique().max()>1):
            raise ValueError(f"Fixed CFE or failure status changed during C evaluation in {folder}")
    ok = rows.status.eq("success")
    if ok.any() and rows.loc[ok,["l1","l2","plaus","er","cf"]].isna().any().any():
        raise ValueError(f"Successful explanation has missing metrics in {folder}")
    ids = rows.groupby("query").row_id.first().to_numpy(dtype="<i8")
    query_hash = sha256(ids.tobytes()).hexdigest()
    result, failures = [], []
    for method, group in rows.groupby("method"):
        ok = group.status.eq("success")
        counts = group.assign(failed=~ok).groupby("query").failed
        # In A/B a single query can have failed and successful attempts.
        failures.append(dict(method=method, queries=counts.ngroups, any_failed=counts.any().sum(),
                             all_failed=counts.all().sum(), evaluations=len(ok), valid_rows=ok.sum(),
                             base_failed=group.status.eq("base_failed").sum(),
                             posthoc_failed=group.status.eq("posthoc_failed").sum()))
        for metric in METRICS+["ci_low","ci_high"]:
            if (method=="GS" and metric in ("dist","ci_low","ci_high")):
                continue
            values = group.get(metric,pd.Series(dtype=float)).dropna().astype(float)
            result.append(dict(method=method,metric=metric,query_hash=query_hash,n=len(values),total=values.sum(),
                               squares=values.pow(2).sum(),mean=values.mean()))
    return result,failures

def summarize(raw):
    summaries = []
    for key,g in raw.groupby(KEY):
        n = g.n.sum()
        mean = g.total.sum()/n if n else np.nan
        ss = max(0,g.squares.sum()-n*mean**2) if n else np.nan
        seed = g.groupby("seed")[["total","n"]].sum()
        estimates = seed.total/seed.n.replace(0,np.nan)
        summaries.append(dict(zip(KEY,key),mean=mean,n=n,repo_se=np.sqrt(ss/(n*(n-1))) if n>1 else np.nan,
                              fold_seed_mean=g["mean"].mean(),fold_seed_se=g["mean"].sem(),
                              fold_seed_n=g["mean"].count(),global_seed_sd=estimates.std(),
                              global_seed_se=estimates.sem(),global_seed_n=estimates.count()))
    return pd.DataFrame(summaries)

def baseline_pool(summary,raw):
    # Notebook cells 50/53: equal mean of the three scenario means; second
    # level SE is SD/sqrt(3) of the three scenario-level SEs.
    mask = (summary.method=="GS") & summary.metric.isin(["l1","l2","plaus"])
    retained = summary.loc[~mask]
    pooled = []
    for (dataset,metric),group in summary.loc[mask].groupby(["dataset","metric"]):
        x = raw[(raw.dataset==dataset)&(raw.metric==metric)&(raw.method=="GS")]
        byfold = x.groupby(["seed","fold"])["mean"].mean()
        byseed = x.groupby(["seed","scenario"])[["total","n"]].sum()
        seeds = (byseed.total/byseed.n.replace(0,np.nan)).groupby("seed").mean()
        pooled.append(dict(dataset=dataset,scenario="pooled",method="GS",metric=metric,
                           mean=group["mean"].mean(),n=group.n.sum(),repo_se=group.repo_se.sem(),
                           fold_seed_mean=byfold.mean(),fold_seed_se=byfold.sem(),fold_seed_n=byfold.count(),
                           global_seed_sd=seeds.std(),global_seed_se=seeds.sem(),global_seed_n=seeds.count()))
    return pd.concat([retained,pd.DataFrame(pooled)],ignore_index=True)

def run():
    cfg = settings(False)
    paper = json.loads((ROOT/"targets/stage1.json").read_text())
    all_compare, all_fig, selections = [], [], []
    for protocol in "ABC":
        root = OUT/protocol
        if not all((root/cfg["config_hash"]/f"{ds}_{seed}_{fold}_{scenario}"/"complete.json").is_file()
                   for _,p,ds,seed,fold,scenario in jobs(cfg) if p==protocol):
            continue
        raw, failed, figures = [], [], []
        for _,p,ds,seed,fold,scenario in jobs(cfg):
            if p!=protocol:
                continue
            folder = root/cfg["config_hash"]/f"{ds}_{seed}_{fold}_{scenario}"
            if not (folder/"complete.json").exists():
                raise RuntimeError(f"Awaiting full setting {folder}")
            for kind in ("table","figure"):
                if not (folder/kind).is_dir():
                    continue
                result,fail = read_setting(folder,kind,cfg)
                meta = dict(dataset=ds,seed=seed,fold=fold,scenario=scenario)
                (raw if kind=="table" else figures).extend(dict(item,**meta) for item in result)
                failed.extend(dict(item,**meta,experiment=kind) for item in fail)
        raw = pd.DataFrame(raw)
        resolved = dict(cfg,protocol=protocol,checkpoint_pool=cfg["pool_corrected"] if protocol=="C"
                        else cfg["released"]["experiments_setup"]["n_pretrain"],
                        lower_tail=0.1 if protocol=="A" else 0.05,
                        comparison_operator=">" if protocol=="A" else ">=",
                        bootstrap_source="previous_member" if protocol=="A" else "original_internal_train",
                        validation_source="outer_test" if protocol=="A" else "internal_training_split",
                        dropout_restored_each_epoch=protocol!="A",disjoint_roles=protocol=="C",
                        generation_unit="query" if protocol=="C" else "query_evaluation_pair")
        atomic(root/"protocol.yaml",lambda p:p.write_text(yaml.safe_dump(resolved,sort_keys=False),encoding="utf8"))
        selections.append(raw[["dataset","seed","fold","scenario","query_hash"]].drop_duplicates())
        summary = summarize(raw)
        save(raw,root/"fold_seed_results.csv",cfg)
        save(summary,root/"summary.csv",cfg)
        fail = pd.DataFrame(failed)
        fail["frac_queries_any_failure"] = fail.any_failed/fail.queries
        fail["frac_queries_all_failed"] = fail.all_failed/fail.queries
        fail["frac_base_attempts_failed"] = fail.base_failed/fail.evaluations
        fail["frac_posthoc_failed_given_base"] = fail.posthoc_failed/(fail.evaluations-fail.base_failed).replace(0,np.nan)
        save(fail,root/"failures.csv",cfg)
        table = baseline_pool(summary[summary.metric.isin(METRICS)],raw)
        table["paper"] = [paper[r.dataset][r.method][r.metric] if r.scenario=="pooled"
                          else paper[r.dataset][r.method][r.metric][paper["scenario_order"].index(r.scenario)]
                          for r in table.itertuples()]
        table["diff"] = table["mean"]-table.paper
        table["provisional_tolerance"] = np.where(table.metric=="er",.03,.15*table.paper)
        table["tolerance"] = np.maximum(table.provisional_tolerance,1.96*table.global_seed_sd)
        table["pass_provisional"] = table["diff"].abs()<=table.provisional_tolerance
        table["pass"] = (table["diff"].abs()<=table.tolerance)&(table.global_seed_n==len(cfg["seeds"]))
        all_compare.append(table.set_index(KEY).drop(columns="paper").add_prefix(protocol+"_"))
        if figures:
            fig = summarize(pd.DataFrame(figures)).assign(protocol=protocol)
            save(fig,root/"figure_points.csv",cfg)
            all_fig.append(fig)
    if len(all_compare)!=3:
        print(f"Aggregated {len(all_compare)} complete protocols. Full comparison awaits all three.")
        return
    hashes = pd.concat(selections).groupby(["dataset","seed","fold","scenario"]).query_hash
    if not hashes.nunique().eq(1).all() or not hashes.size().eq(3).all():
        raise ValueError("Query cohorts differ across protocols")
    combined = pd.concat([table.set_index(KEY).paper,*all_compare],axis=1).reset_index()
    combined["B_minus_A"] = combined.B_mean-combined.A_mean
    combined["C_minus_B"] = combined.C_mean-combined.B_mean
    save(combined,OUT/"comparison.csv",cfg)
    # Ordering includes base and both deltas where all three targets exist.
    ordering = []
    for (ds,metric),g in combined.groupby(["dataset","metric"]):
        for scenario in cfg["scenarios"]:
            group = g[g.scenario.isin([scenario,"pooled"])].set_index("method")
            for i,a in enumerate(group.index):
                for b in group.index[i+1:]:
                    pair = dict(dataset=ds,metric=metric,scenario=scenario,first=a,second=b)
                    expected = np.sign(group.loc[a,"paper"]-group.loc[b,"paper"])
                    for p in "ABC":
                        diff = group.loc[a,p+"_mean"]-group.loc[b,p+"_mean"]
                        pair[p+"_same_order"] = bool(np.isfinite(diff) and np.sign(diff)==expected)
                    ordering.append(pair)
    save(pd.DataFrame(ordering),OUT/"ordering.csv",cfg)
    figures = pd.concat(all_fig)
    fig,axes = plt.subplots(4,3,figsize=(12,12),sharex=True,sharey=True,layout="constrained")
    for row,(ds,p) in enumerate((ds,p) for ds in cfg["plot_datasets"] for p in "BC"):
        for col,sc in enumerate(cfg["scenarios"]):
            ax = axes[row,col]
            g = figures[(figures.dataset==ds)&(figures.protocol==p)&(figures.scenario==sc)].pivot(index="method",columns="metric",values="mean")
            gs = g.loc["GS","er"]
            g = g.drop(index="GS")
            d = g.index.astype(float)
            ax.plot(d,g.er,"o-",label="Empirical robustness")
            ax.plot(d,g.ci_low,"--",label="Mean lower bound")
            ax.plot(d,g.ci_high,"--",label="Mean upper bound")
            ax.axhline(gs,color="gray",ls=":",label="GrowingSpheres")
            ax.set_title(f"{ds} · {p} · {sc}")
            ax.set(ylim=(0,1.02),xlabel="δ",ylabel="Validity")
    axes[0,0].legend(fontsize=8)
    fig.savefig(OUT/"figure2.png",dpi=160,metadata={"Description":cfg["config_hash"]+" "+cfg["commit"]})
    plt.close(fig)
    write_findings(cfg,combined,pd.DataFrame(ordering))

def write_findings(cfg,comparison,ordering):
    er = comparison[(comparison.metric=="er")&(comparison.method=="0.9")]
    lines = ["### Full-run findings","",
             "Mean ER at δ = 0.9 is conditional on successful CFEs. Differences are percentage points.","",
             "| Dataset | Scenario | A | B | C | B−A (pp) | C−B (pp) |",
             "|---|---|---:|---:|---:|---:|---:|"]
    for r in er.itertuples():
        lines.append(f"| {r.dataset} | {r.scenario} | {r.A_mean:.3f} | {r.B_mean:.3f} | {r.C_mean:.3f} | {100*r.B_minus_A:+.1f} | {100*r.C_minus_B:+.1f} |")
    if (er.B_n>0).all() and (er.B_mean==1).all():
        lines.extend(["","At δ=0.9, B's 95% lower bound is 0.8842 for 31/32 votes and 0.9422 for 32/32. Every accepted candidate has unanimous certification votes. All 30 evaluation checkpoints belong to that ensemble. This accounts for B's perfect conditional ER in every scenario. A's 90% one-sided bound admits 31/32 votes; C's disjoint evaluation models can disagree even after unanimous certification."])
    distances = comparison[(comparison.metric=="dist") & (comparison.method=="0.9")]
    lines.extend(["","Mean L1 distance from the GS base at δ=0.9, giving equal weight to each scenario.","",
                  "| Dataset | A | B | C | B−A | C−B |","|---|---:|---:|---:|---:|---:|"])
    for dataset,g in distances.groupby("dataset"):
        a,b,c = g[["A_mean","B_mean","C_mean"]].mean()
        lines.append(f"| {dataset} | {a:.3f} | {b:.3f} | {c:.3f} | {b-a:+.3f} | {c-b:+.3f} |")
    lines.extend(["","| Protocol | Within provisional tolerance | Within variance-adjusted tolerance | Matching pairwise order |",
                  "|---|---:|---:|---:|"])
    for p in "ABC":
        provisional = comparison[p+"_pass_provisional"].sum()
        adjusted = comparison[p+"_pass"].sum()
        order = ordering[p+"_same_order"].sum()
        lines.append(f"| {p} | {provisional}/{len(comparison)} | {adjusted}/{len(comparison)} | {order}/{len(ordering)} |")
    primary_pass = comparison.B_pass.all() and ordering.B_same_order.all()
    lines.extend(["",f"Primary protocol B hard gate: **{'PASS' if primary_pass else 'FAIL'}**.",
                  "The tolerance for each cell is the larger of the provisional threshold and 1.96 times its run-to-run SD. Three independent seed runs give an imprecise SD. Both decisions remain visible in the comparison CSV.",
                  "", "| Protocol (table experiments) | GS attempts failed | Post-hoc attempts failed given base success, δ=0.8 | Same, δ=0.9 |",
                  "|---|---:|---:|---:|"])
    for p in "ABC":
        failure = pd.read_csv(OUT/p/"failures.csv",dtype={"method":str})
        f = failure[failure.experiment=="table"].groupby("method").sum(numeric_only=True)
        def rate(method,numerator,denominator):
            return f"{int(f.loc[method,numerator])}/{int(denominator)}"
        gs = rate("GS","base_failed",f.loc["GS","evaluations"])
        rates = [rate(m,"posthoc_failed",f.loc[m,"evaluations"]-f.loc[m,"base_failed"]) for m in ("0.8","0.9")]
        lines.append(f"| {p} | {gs} | {rates[0]} | {rates[1]} |")
    lines.extend(["","Counts above use evaluation rows. C repeats each generation outcome 30 times. Query-level any/all failure rates and conditional post-hoc failure rates are in each protocol's failures.csv.",
                  "", "A→B changes validation data, dropout, resampling, architecture range and the certificate together. B→C changes model overlap and CFE reuse together. Outer folds and query rows match across protocols. These contrasts measure combined changes and sampling variation. Shifts in the set of successful CFEs affect the conditional metric means.",
                  "",f"Vendor commit `{cfg['commit']}`. Resolved config `{cfg['config_hash']}`."])
    report = ROOT/"REPORT.md"
    previous = report.read_text(encoding="utf8").split("\n### Full-run findings\n")[0].rstrip()
    atomic(report, lambda p:p.write_text(previous+"\n\n"+"\n".join(lines)+"\n",encoding="utf8"))

if __name__=="__main__":
    run()
