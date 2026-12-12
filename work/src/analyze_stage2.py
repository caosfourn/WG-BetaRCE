"""Analysis reads only Stage 2 results. No published performance targets."""
import json
import warnings
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import spearmanr
import stage2 as run
import samplers_stage2 as s
import stage1p5 as d

OUT=run.OUT


def beta_budget(R,alpha,misses):
    low=misses+1
    high=low
    while s.beta_lower(high-misses,high,alpha)<R:
        high*=2
    while low<high:
        mid=(low+high)//2
        if s.beta_lower(mid-misses,mid,alpha)>=R:
            high=mid
        else:
            low=mid+1
    return low


def save(frame,name,cfg):
    frame.assign(config_hash=cfg["config_hash"],commit=cfg["commit"]).to_csv(OUT/name,index=False)


def math_table(cfg):
    rows=[]
    for R in (.8,.9,.95,.99,.995):
        for alpha in (.8,.9,.95,.99,.995):
            rows.append(dict(R=R,wilks_alpha=alpha,wilks_N=s.wilks_n(R,alpha),beta_alpha=.95,
                **{f"beta_k_misses_{j}":beta_budget(R,.95,j) for j in (0,1,2)}))
    save(pd.DataFrame(rows),"wilks_vs_beta.csv",cfg)


def estimate(g):
    error=g.p_x.to_numpy()-g.p_ref.to_numpy()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        rho=spearmanr(g.p_x,g.p_ref).statistic if len(g)>1 else np.nan
    return np.array([error.mean(),np.abs(error).mean(),rho,(g.p_ref>=.9).mean()])


def bootstrap(g,cfg):
    rng=np.random.default_rng(cfg["bootstrap_seed"])
    clusters=[indices for indices in g.groupby("row_id").indices.values()]
    estimates=[]
    for _ in range(cfg["bootstrap_replicates"]):
        ids=np.concatenate([clusters[i] for i in rng.integers(len(clusters),size=len(clusters))])
        estimates.append(estimate(g.iloc[ids]))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return np.nanquantile(estimates,[.025,.975],axis=0)


def main():
    cfg=run.settings(False)
    d.save_json(OUT/"analysis_manifest.json",dict(config=cfg,sources={
        name:d.digest((d.ROOT/"work/src"/name).read_bytes()) for name in
        ("analyze_stage2.py","validate_stage2.py","diagnose_stage2.py","test_stage2.py","run_stage2.py")}))
    root=OUT/"pilot"/cfg["config_hash"]
    expected=run.jobs(cfg)
    folders=[root/f"{family}_{ds}_{seed}_{fold}" for _,family,ds,seed,fold in expected]
    if not all((p/"complete.json").exists() for p in folders):
        raise RuntimeError("Full pilot is incomplete")
    import yaml
    (OUT/"config.yaml").write_text(yaml.safe_dump(cfg),encoding="utf8")
    def collect(name):
        tables=[]
        for p in folders:
            path=p/f"{name}.csv"
            if path.stat().st_size>3:
                tables.append(pd.read_csv(path))
        return pd.concat(tables,ignore_index=True)
    math_table(cfg)
    predictions=collect("predictions")
    save(predictions,"pilot_per_query.csv",cfg)
    summaries=[]
    for key,g in predictions[predictions.sampler!="Reference"].groupby(["family","dataset","sampler"]):
        g=g.reset_index(drop=True)
        value=estimate(g)
        bounds=bootstrap(g,cfg)
        row=dict(zip(["family","dataset","sampler"],key),cfes=len(g),unique_queries=g.row_id.nunique())
        for j,metric in enumerate(("bias","mae","spearman","reference_validity_ge_09")):
            row[metric]=value[j]
            row[metric+"_low"],row[metric+"_high"]=bounds[:,j]
            row[metric+"_valid_bootstrap_note"]="Constant-rank samples produce undefined correlations"
        summaries.append(row)
    summary=pd.DataFrame(summaries)
    save(summary,"pilot_metrics.csv",cfg)
    width=collect("width")
    fidelity=collect("fidelity")
    epsilon=collect("epsilon")
    grid=collect("epsilon_grid")
    queries=collect("queries")
    for name,frame in (("width",width),("fidelity",fidelity),("epsilon_subsamples",epsilon),
                       ("epsilon_grid",grid),("queries",queries)):
        save(frame,name+".csv",cfg)
    width_summary=width.groupby(["family","dataset","sampler"])[
        ["disagreement","probability_std","agreement_with_M"]].mean().reset_index()
    save(width_summary,"width_summary.csv",cfg)
    fidelity_summary=fidelity.groupby(["family","dataset","multiplier","steps","location"])[
        ["agreement","probability_mae"]].mean().reset_index()
    save(fidelity_summary,"fidelity_summary.csv",cfg)
    eps=epsilon.groupby(["family","dataset","seed","fold"]).agg(
        calibrated=("w2_squared","mean"),minimum=("w2_squared","min"),maximum=("w2_squared","max"),
        subsample_sd=("w2_squared","std"),n1=("n1","first"),n2=("n2","first")).reset_index()
    save(eps,"epsilon_calibration.csv",cfg)
    th=collect("theorem")
    slopes=[]
    fig,axes=plt.subplots(1,2,figsize=(11,4.5),layout="constrained")
    for ax,(dataset,g) in zip(axes,th.groupby("dataset")):
        # Maximum finite displacement quotient at old optimum across all
        # sampled row pairs. This is an estimate, not a global Lipschitz proof.
        estimates=g.groupby(["seed","fold"]).lx_pair_estimate.max()
        g=g.copy()
        g["lx_estimate"]=[estimates.loc[(r.seed,r.fold)] for r in g.itertuples()]
        g["estimated_bound"]=g.lx_estimate*np.sqrt(g.epsilon)/g.gamma
        save(g,f"theorem_{dataset}.csv",cfg)
        means=g.groupby("multiplier")[["epsilon","theta_distance","estimated_bound"]].mean()
        slope=np.polyfit(np.log(np.sqrt(means.epsilon)),np.log(means.theta_distance),1)[0]
        slopes.append(dict(dataset=dataset,slope=slope,draws=len(g),
                           max_gradient_residual=g.gradient_residual.max(),
                           fraction_below_estimated_bound=(g.theta_distance<=g.estimated_bound).mean()))
        ax.loglog(np.sqrt(means.epsilon),means.theta_distance,"o-",label="Mean minimizer movement")
        ax.loglog(np.sqrt(means.epsilon),means.estimated_bound,"s--",label="Estimated bound")
        ax.set(title=f"{dataset} · slope {slope:.2f}",xlabel="√epsilon",ylabel="Parameter L2 distance")
        ax.legend()
    fig.savefig(OUT/"theorem1.png",dpi=180,
                metadata={"Description":cfg["config_hash"]+" "+cfg["commit"]})
    plt.close(fig)
    save(pd.DataFrame(slopes),"theorem_slopes.csv",cfg)
    for family,g in summary.groupby("family"):
        table=g.pivot(index="sampler",columns="dataset",values="bias")
        mae=g.pivot(index="sampler",columns="dataset",values="mae")
        fig,axes=plt.subplots(1,2,figsize=(10,10),layout="constrained")
        for ax,data,title in zip(axes,(table,mae),("Signed validity bias","Validity MAE")):
            im=ax.imshow(data,aspect="auto",cmap="coolwarm" if title.startswith("Signed") else "viridis")
            ax.set_xticks(range(len(data.columns)),data.columns)
            ax.set_yticks(range(len(data)),data.index)
            ax.set_title(title)
            for i in range(len(data)):
                for j in range(len(data.columns)):
                    ax.text(j,i,f"{data.iloc[i,j]:.3f}",ha="center",va="center",fontsize=8,
                            bbox=dict(facecolor="white",alpha=.75,edgecolor="none",pad=1))
            fig.colorbar(im,ax=ax,shrink=.5)
        fig.savefig(OUT/f"pilot_{family}.png",dpi=150,
                    metadata={"Description":cfg["config_hash"]+" "+cfg["commit"]})
        plt.close(fig)
        fig,axes=plt.subplots(2,2,figsize=(14,15),layout="constrained")
        for row,(dataset,subset) in enumerate(g.groupby("dataset")):
            subset=subset.sort_values("sampler")
            positions=np.arange(len(subset))
            for col,metric in enumerate(("bias","mae")):
                ax=axes[row,col]
                ax.hlines(positions,subset[metric+"_low"],subset[metric+"_high"],color="steelblue")
                ax.scatter(subset[metric],positions,color="navy",s=14)
                ax.set_yticks(positions,subset.sampler,fontsize=8)
                ax.invert_yaxis()
                ax.set(title=f"{family} · {dataset} · {metric}",xlabel="Estimate and query-cluster 95% CI")
                ax.grid(axis="x",alpha=.2)
        fig.savefig(OUT/f"pilot_intervals_{family}.png",dpi=150,
                    metadata={"Description":cfg["config_hash"]+" "+cfg["commit"]})
        plt.close(fig)
    write_report(cfg,summary,width,fidelity,eps,pd.DataFrame(slopes),queries)


def write_report(cfg,summary,width,fidelity,eps,slopes,queries):
    timing=json.loads((OUT/"runtime_projection.json").read_text())
    lines=["## Stage 2", "",
      "Stage 2 implements Zhao-style Wasserstein samplers inside D and a data-growth pilot. It does not reproduce Zhao Tables 1–2 or their MILP timing comparison. No author replies were present in work/inbox at the start. The optional vendor demo was skipped because it downloads a different dataset and does not contribute to the requested validation.",
      "", f"The final smoke setting took {timing['smoke_seconds']:.2f} seconds excluding process startup, and {timing['smoke_command_wall_seconds']:.2f} seconds for its command. The six-worker projection was {timing['projected_hours']:.2f} hours, below the 12-hour gate. The projection used a 48-fold grid multiplier and a further tenfold dataset/cost factor.",
      "", "### Recipe and assumptions", "",
      "Squared Euclidean ground cost and the appendix mean-squared perturbation budget are used. Epsilon equals the squared W2 radius. The rowwise coupling upper-bounds optimal W2 squared. Gaussian shifts are normalized in float64 without clipping; NN input tensors subsequently use float32. Only the internal training partition is perturbed. Labels and validation rows remain fixed.",
      "", "The supplied Zhao PDF uses Wp(Pnew,Pold) <= epsilon in the main setup and mean d(x,x+delta) <= epsilon in the linearized description. Appendix A.1 explicitly uses squared Euclidean cost and mean squared displacement. This implementation adopts the appendix units. A main-text W2 radius r maps to appendix epsilon=r squared.",
      "", "D1/D2 are equal random halves of outer training, selected with each replicate seed. Scaling follows D and fits on the outer training fold, so it includes D2 feature ranges. Each model training partition has an internal 80/20 split with seed 42. The model M uses D1, while reference models use D1+D2 with no bootstrap. Full retraining uses the same training recipe and unshifted validation partition.",
      "", "POT emd2 estimates the squared transport cost with uniform masses and a squared Euclidean matrix. Five subsamples have a fixed, recorded seed rule and at most 2,000 rows per side. These datasets fit under that cap, so all rows participate and repeated estimates have essentially zero spread. This random split estimates a finite-sample noise floor. It does not identify a temporal or deployment shift. Multipliers 0.25, 1, 4 and 16 are examined, with epsilon/d recorded.",
      "", "NN uses D's 3×128 ReLU network, dropout 0.4, Adam 0.001, batch 128, patience 5 and 100 epochs. Its weight decay is zero, as in D. FT uses full-batch SGD with eta 0.001 and dropout enabled. LR uses the approved separate objective with intercept included in the L2 penalty and gamma=1/n_D1_internal_train, corresponding to the vendor C=1 scaling. Gamma remains fixed for reference retrains and shifted fits. LR Architecture is not applicable.",
      "", "LR eta is the reciprocal of a conservative smoothness bound, using the augmented original design spectral norm plus sqrt(maximum epsilon), divided into the logistic Hessian bound and adding gamma. It is fixed across the epsilon and step grid within a setting. Full LR fits use trust-region Newton minimization with a damped Newton fallback and a checked gradient residual below 1e-7. Four settings in the earlier source-hash run failed inside SciPy with non-finite trust-region factors; that incomplete run is retained, and the final run uses a new source hash. The fallback preserves the objective and is tested against the primary solver. Seed-only LR refits on the same data converge to the same unique solution, so reference and Seed variability can be zero even with distinct checkpoint IDs.",
      "", "FT and FullRetrain use matched Gaussian streams for fidelity. Reference streams and checkpoints are separate from all ensembles. The stored D adapters map E1 to cert, E2 to guide, and D evaluation to eval. Regression checks preserve their saved checkpoint IDs, identities, partitions and metrics. Guide models are not used in this pilot.",
      "", "Common random directions are reused across epsilon multipliers, so grid comparisons are paired. Within each ensemble members use different streams. Base queries follow D cohorts; base GS uses a separately fixed per-query seed for deterministic query-level resume.",
      "", "### Pilot results", "",
      "Each row reports query-cluster bootstrap 95% intervals. Clusters are original dataset row IDs, carrying all appearances across seeds/folds. There are 2,000 bootstrap replicates. Shared model-pool dependence between different queries is not included. Spearman correlation is undefined for constant predictions or reference values; these cells are explicitly missing.",
      "", "| Family | Dataset | Ensemble | Bias [95% CI] | MAE [95% CI] | Spearman |",
      "|---|---|---|---|---|---:|"]
    for r in summary.itertuples():
        lines.append(f"| {r.family} | {r.dataset} | {r.sampler} | {r.bias:.4f} [{r.bias_low:.4f}, {r.bias_high:.4f}] | {r.mae:.4f} [{r.mae_low:.4f}, {r.mae_high:.4f}] | {r.spearman:.3f} |")
    lines+=["","These estimates describe this random data-growth experiment. They do not establish a best sampler or transfer performance under real temporal shifts.",
            "", "### Width and fidelity",""]
    for (family,ds),g in width[width.sampler.str.startswith("WassFT")].groupby(["family","dataset"]):
        agg=g.groupby("sampler").agreement_with_M.mean()
        lines.append(f"{family}, {ds}: FT held-out agreement with M ranges from {agg.min():.4f} to {agg.max():.4f} across grid cells. "+
                     ("The FT model space is almost identical to M by the descriptive 99% agreement criterion." if agg.min()>=.99 else
                      "Some FT cells differ from M on more than 1% of held-out predictions. Width diagnostics alone do not establish that a space is too wide."))
    for (family,location),g in fidelity.groupby(["family","location"]):
        lines.append(f"{family}, {location}: matched FT/full mean agreement {g.agreement.mean():.4f}, mean absolute probability gap {g.probability_mae.mean():.4f}, pooled across the grid. The CSV preserves each setting.")
    lines+=["","### LR theorem sanity check","",
      "Theorem 1 concerns convex losses and exact regularized minimizers. Numerical minimizers here satisfy the reported gradient tolerance. It is an upper bound, not an equality or a prediction of a log-log slope. These checks provide no theorem claim for NN models or few-step FT.",
      "", "Lx is estimated as the maximum ratio of the change in the per-example parameter gradient at theta_old to the feature displacement norm over all sampled row pairs in each setting. This finite-pair estimate can underestimate a global Lipschitz constant. The plotted bound uses this estimate and fixed gamma.",
      "", "| Dataset | Log-log slope | Shift draws | Max gradient residual | Fraction below estimated bound |",
      "|---|---:|---:|---:|---:|"]
    for r in slopes.itertuples():
        lines.append(f"| {r.dataset} | {r.slope:.3f} | {r.draws} | {r.max_gradient_residual:.2g} | {r.fraction_below_estimated_bound:.3f} |")
    lines+=["","Wilks uses the ceiling of log(1-alpha)/log(R). The test verifies the paper's rounded example against the minimum sufficient integer. The comparison table varies Wilks R and alpha and fixes Beta's one-sided alpha at D's 0.95, with zero, one and two failures.",
      "", "### Failures and rerun",""]
    for (family,ds),g in queries.groupby(["family","dataset"]):
        lines.append(f"{family}, {ds}: {g.cf.isna().sum()} base GS failures out of {len(g)} attempts. Pilot metrics condition on successful base CFEs.")
    diabetes=queries[(queries.family=="NN") & (queries.dataset=="diabetes")]
    failed_settings=diabetes.groupby(["seed","fold"]).cf.apply(lambda x:x.isna().all()).sum()
    lines += ["", f"NN Diabetes has {diabetes.cf.isna().sum()} failures out of {len(diabetes)} attempts, with all searches failing in {failed_settings} settings. Its pilot represents only {diabetes.cf.notna().sum()} successful CFEs. This selection materially limits generalization; the full seed/fold matrix was attempted and failures were retained. original_model_diagnostics.csv records held-out probability ranges and class proportions without retraining or altering the search."]
    diagnostics=pd.read_csv(OUT/"original_model_diagnostics.csv")
    failures=diagnostics[(diagnostics.family=="NN") & (diagnostics.dataset=="diabetes") & (diagnostics.failed_queries==diagnostics.attempted)]
    if len(failures):
        lines.append(f"In those {len(failures)} all-failure NN Diabetes settings, M's held-out positive prediction fraction ranged from {failures.predicted_positive_fraction.min():.3f} to {failures.predicted_positive_fraction.max():.3f}. This describes the saved models and does not prove that no recourse exists outside the sampled search region.")
    lines+=["", "Activate betarce and run make stage2. The PowerShell entry point is powershell -ExecutionPolicy Bypass -File work/run_stage2.ps1. An explicit Python command is & \"C:/Users/admin/miniconda3/envs/betarce/python.exe\" work/src/run_stage2.py with the environment and Library/bin on PATH. POT 0.9.7.post1 is installed in work/deps/stage2 and loaded explicitly. pip freeze recorded the editable CARLA path but could not resolve its Git remote due to a permission error; this environment provenance limitation is retained in env.txt. Configs, source digests, seeds, data digests and vendor commit are recorded in each setting manifest. Stage 1 and Stage 1.5 artifacts are read-only inputs."]
    report=d.ROOT/"REPORT.md"
    previous=report.read_text(encoding="utf8").split("\n## Stage 2\n")[0]
    report.write_text(previous.rstrip()+"\n\n"+"\n".join(lines)+"\n",encoding="utf8")
    (OUT/"findings.md").write_text("\n".join(lines)+"\n",encoding="utf8")


if __name__=="__main__":
    main()



