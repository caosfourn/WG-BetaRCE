# WG-BetaRCE · Stage 0 audit

**2026-11-21.** All six BetaRCE datasets are present. The checkout contains the search and certification algorithms, but its default experiment differs from the published Table 1 protocol in ways that affect both training and evaluation. Zhao's checkout contains an Adult logistic-regression demonstration. Neither of Zhao's tables has a released end-to-end producer in this checkout. No models were trained and no reproduction pass/fail decision is possible at this stage.

## Evidence and scope

| Input | Audited source |
|---|---|
| BetaRCE | [Pinned repository](https://github.com/istepka/betarce/tree/f1e1b9892d3d0d055b117b88df7a2e32f296f7f2). Paths below are relative to `vendor/betarce`. |
| Zhao | [Pinned repository](https://github.com/zhaoxuan00707/robustness_ce/tree/2e0516ece736485eefa7b21c94879d545f08fce0). Implementation references are to `vendor/zhao/model.py`. |
| Paper editions | The local `papers/` directory is empty. BetaRCE includes a separate `appendix.pdf`. Numbering and paper-side claims below use the authors' [31-page BetaRCE manuscript](https://arxiv.org/pdf/2408.04842) and [8-page Zhao workshop paper](https://openreview.net/pdf/ab334fc10d53d72e1da40aa17b4ed7924d08a28f.pdf). Identity with any intended local editions is unverified. |
| Execution | Read-only source inspection, notebook cell inspection, CSV checks and scalar arithmetic on Windows, Python 3.13.7 and Git 2.52.0.windows.1. The enclosing workspace has no Git commit. The two vendor trees have separate commits. No environment installation, accelerator benchmark, solver checkout or training run was performed. |

## Input data

Each present CSV below matches its namesake under `vendor/betarce/data` byte for byte by SHA-256. The root also contains COMPAS and German credit. Zhao cites Credit and SBA without supplying loaders or source-file fingerprints that would establish a match to another local file.

| Requested dataset | Local file | Raw records | Loader or identity evidence |
|---|---|---:|---|
| Diabetes | diabetes.csv | 768 | Eight numeric predictors, target `Outcome`. The BetaRCE wrapper retains zeros. Zhao cites Smith et al. but provides no Diabetes loader. |
| HELOC | fico.csv | 10,459 | `fico()` removes every row with a negative predictor, leaving 2,502. Target `RiskPerformance`. Plain missing-value removal would retain the negative sentinel codes. |
| Wine | wine_quality.csv | 6,497 | Target `quality` already binarized. The supplied fetch script uses UCI 186 and original quality > 5. |
| Breast Cancer | breast_cancer.csv | 569 | UCI 17, 30 numeric predictors, target `diagnosis`. |
| Car | car_eval.csv | 1,728 | UCI 19. Wrapper maps six ordered features to integers and treats them as continuous. Target is 0 for unacc and 1 for acc/good/vgood. |
| Rice | rice.csv | 3,810 | UCI 545, seven numeric predictors, target `class`. |
| Adult | adult.csv | 32,561 | Target `income`, dotted names such as `education.num`. Zhao fetches OpenML Adult v2 using different names and ignores this CSV. Equivalence of rows, missing-value conventions and splits is unverified. |
| SBA | missing | — | No identified SBA source file, schema or split. |
| Credit | missing/unidentified | — | No verified Zhao Credit file. German and HELOC remain distinct inputs. |

Source locations are `data/fetch.py`, `src/datasets/dataset_wrappers.py` (functions named for each BetaRCE dataset), `src/datasets/dataset.py` and `src/datasets/preprocessor.py`. The dataset registry calls wrappers with their default relative paths. The preprocessor drops feature rows with NaNs, aligns labels, then fits min-max scaling, the categorical encoder and the label encoder on the training partition. All six requested wrappers declare no categorical predictors after their own transformations. The GS setup marks every transformed feature mutable, including HELOC's declared frozen feature. Car search can consequently propose fractional codes.

## BetaRCE execution and dependencies

`experiment_runner.py` selects Hydra's `config_dev` by default. The paper launchers use `-cn config_exp` and call `Experiment`, which pretrains in its constructor and then runs the requested combinations. `experiments/all.sh` sweeps the base-plus-post-hoc methods. `just_base.sh` actually requests ROAR/RBR and has a space inside the dataset assignment. `params.sh` requests `config_ex_params`, while the file supplied is `configs/config_exp_params.yaml`. The scripts reference the authors' absolute cluster paths, Conda initialization and Submitit/Slurm. None is a portable local or Kaggle entry point as supplied.

`environment.yml` describes Python 3.11.7 with platform-specific builds. The pip and Conda specifications disagree, including NumPy 2.1.3 versus 1.26.3 and SciPy 1.14.1 versus 1.12.0. Both specify pandas 1.5.3. The pip file includes scikit-learn 1.4.0, Torch 2.4.1, Hydra 1.3.2, joblib 1.3.2, LightGBM 4.5.0, DiCE, Alibi, TensorFlow 2.15.0, recourse and plotting packages. It omits the Feather engine and Hydra Submitit launcher from its explicit requirements. The NumPy 2 pin also conflicts with the TensorFlow 2.15 NumPy range. The default NN training device is CPU.

**Licensed solver.** The pip list pins IBM CPLEX 22.1.1.2. The GS and Beta quantile algorithms themselves do not invoke a solver. However, the package initializer eagerly imports CARLA alongside GS. The tracked CARLA gitlink is `93ec673aed6477339c254d4ae2fe80d248a12cfd`, and its directory is empty here. The README clone example points at CARLA itself. This is a concrete import dependency for the unmodified runner. No CPLEX entitlement was verified.

### From split to result row

1. **Three-fold experiment.** `DatasetPreprocessor` uses shuffled stratified folds with seed 345. Two folds train and one supplies test queries. For each dataset/fold/scenario/classifier, `Experiment.pretrain_classifiers` uses `n_pretrain=50` despite the separate YAML field `pretrain_N=100`. The runner draws one original model, 30 evaluation models and 30 test rows without replacement per draw. The loop generates the base CFE *inside* the evaluation-model loop, so there are up to 2,700 query/model attempts per setting. This differs from generating one CFE per query and evaluating that fixed CFE 30 times.
2. **Model-space draws.** `src/experiments_utils.py:get_B` varies architecture, bootstrap seed or training seed according to the scenario. Integer architecture parameters are sampled uniformly with inclusive endpoints. Variable seeds are sampled without replacement from 0–999. Other seeds default to 42. `src/classifiers/mlpclassifier.py:train_K_mlps` bootstraps a full training set with replacement **for every member**, then reassigns that sample to its local training array. Thus subsequent members in the same worker bootstrap the previous sample. Even a fixed bootstrap seed does not keep the actual rows fixed across models. The default NN uses one worker, so this applies across its pool. It confounds both Architecture and Seed with training-data changes.
3. **NN fitting.** Fixed network 3 × 128 ReLU, sigmoid output, BCE, Adam at 0.001, batch 128, dropout 0.4, maximum 100 epochs, patience 5, class threshold 0.5. Architecture varies depth 3–5 and width **32–256** in YAML versus **64–256** in paper App. E.4. The single-model helper has an internal 80/20 split. The pool trainer actually used receives the outer test fold as validation for early stopping. Paper App. E.1 specifies an internal training split. Validation calls `eval()` and the subsequent epoch does not restore training mode, disabling dropout after the first validation. Early stopping retains the last weights.
4. **Candidate and ensemble reuse.** `Experiment.sample_classifiers` reads unsorted filenames from the same pool and resets NumPy's global seed to 345 on every draw. With identical directory order, the draws of 1, 30 and 32 are prefixes of the same permutation. That puts the original and evaluation models inside the certification sample. Reloading a checkpoint creates another object with the same fitted parameters. Even without deterministic ordering, 32 and 30 distinct draws from 50 must overlap by at least 12. `get_posthoc_explainer` binds the sampled prediction functions once per explainer. `BetaRob.generate` uses them for the base CFE, every candidate and the final recheck. Thus the reported validity and search are coupled in two distinct ways.
5. **Quantiles and search.** With s target votes among k, the posterior is Beta(0.5+s, 0.5+k−s). Search requires original-model target validity and `ppf(1-beta) > delta`. Logged central intervals use `stats.beta.interval(beta,...)`. A central 90% interval has a 5% lower tail. Table 1's caption and §4.1 specify the 95% one-sided bound, while `config_exp.yaml` passes 0.9 to the one-sided test, giving a 10% tail. App. K also labels its comparisons 0.9. Actual historical run configs are missing. The main YAML sets k=32 and δ in {0.8, 0.9}. GS uses L2 shells of width 0.1, 100 samples per iteration, cap 100 and threshold 0.5. Post-hoc search starts at the base CFE and returns it immediately if already accepted. Evidence is in `src/explainers/posthoc/betarob.py`, `src/explainers/base/growingspheres.py` and the YAML.
6. **Parameter sweeps.** The parameter YAML asks for k=8 through 52 in steps of 4 and both confidence and δ from 0.6 through 0.9 in steps of 0.1. Its defaults select Breast Cancer/Architecture. The runner passes the entire k list to NumPy as the draw *shape* before iterating the scalar parameter combinations. A singleton [32] works as a one-dimensional shape. The multi-k config cannot implement the intended independent ensemble sizes this way, and k=52 already exceeds the default pool. Non-achievable combinations are filtered by the all-success one-sided bound.
7. **Scoring.** `get_m1_m2_records` targets the opposite of the original model's query prediction and records whether the evaluation model predicts it at the CFE. ER averages those indicators. `calculate_metrics` computes L1 and Euclidean L2 to the query and mean Euclidean distance to **15** nearest training rows. A comment says 50 and the index constructor says 20, but the actual query overrides both. Table distance to base is L1 between post-hoc and base CFEs. Code also saves L2. Notebook cells 50 and 53–55 group by dataset, scenario and method, compute grouped means and sample SD/√count, and pool certain baseline metrics across scenarios. Repeated rows share queries and models. These SEs are distinct from across-fold/seed SEs in the proposed unified harness.
8. **Failure and provenance.** A missing base CFE skips post-hoc. A failed post-hoc CFE can leave `rb_record` unset and still reach distance arithmetic, interrupting the job. `Experiment._setup` saves YAML in a timestamped directory. Feather chunks and joblib caches use iteration/model indices. The cache key omits the config and commit, pretraining overwrites entries, and there is no completion manifest or resume cursor. A configured random seed does not seed the initial pretraining permutation at program entry. Exact original pools, realized draws and denominators for failed searches are unavailable.

### Paper output map

Notebook cell numbers are zero-based JSON indices in `experiments/notebooks/final_visualizations_rebuttal.ipynb` (abbreviated below as the results notebook). Its inputs include five consolidated Feather files under `kdd/01_12`. None is tracked. Its saved schemas include names such as `beta_confidence` and `robust_counterfactual_L1_distance_from_base_cf` where the runner writes `beta` and `robust_counterfactual_L1_distance_from_base`. Notebook outputs show the analysis workflow but do not establish a clean regeneration chain from this runner.

| Paper item | Inputs and transformation | Released route and limitation |
|---|---|---|
| Fig. 1 | Synthetic decision regions, query, base and robust CFEs | `experiments/visualizations/toy_example.ipynb` exports the toy panels. PNG assets are in `images/paper`. |
| Fig. 2 | Diabetes/Wine, GS base, ER by δ alongside mean central interval endpoints and base-method references | Results notebook robustness/CI plots. Requires the sweep and base results. Main two-δ config alone is insufficient. |
| Fig. 3 | HELOC, α/δ vs ER at k=32 and k vs width of 90% interval | Confidence/k sweep sections, cells 59–73. Cell 69 excludes a crashed k=56 run. Current parameter config selects another dataset and k range. |
| Table 1 | Diabetes/HELOC, NN, GS post-hoc base, comparators, distances and scenario ER with SE | `all.sh`, `just_base.sh`, then comparative notebook cells 43–55. App. E describes selecting baseline settings by ER, with two RobX settings. Its τ grid spans 0.4–0.8 while YAML contains only 0.5. Reported run configs and intermediate tables are missing. |
| Fig. 4 | Beta prior densities | `experiments/visualizations/beta_distr_vis.py`. Analytic plot. |
| Fig. 5 and Table 2 | Bound attainable with all successes vs k and confidence | `max_delta_analysis_plot.py` plots a one-sided PPF but exports a table using a central interval. It sets prior parameters to 1,1. Paper App. D describes 0.5,0.5 and the runtime certifier uses 0.5,0.5. |
| Figs. 6, 7 | Extended Fig. 2 with GS and DiCE respectively | Same CI analysis, filtered by base method and dataset. |
| Fig. 8 | ER and credible interval behavior across confidence levels | Parameter results, notebook confidence sweep. |
| Fig. 9 | k sweep for interval/robustness behavior | k-sweep results and notebook cells 65–73. |
| Tables 3, 4 | ER matrix for generation scenario vs evaluation scenario, GS and DiCE respectively | Results notebook reads generalization data and exports LaTeX. Main YAML disables generalization and the current Python runner contains no implementation of its config flag. Off-diagonal rows require another producer. |
| Fig. 10 | Post-hoc generation time vs δ | Notebook timing section, cells 78–84, consumes parameter results. The runner times `generate` after constructing the explainer and loading estimators. |
| Fig. 11 | Eight illustrative GS search steps | App. H specifies the drawing and selection. Toy visualization assets exist. Exact eight-panel assembly was not identified. |
| Fig. 12 and Table 5 | Distance to base vs changes in proximity/plausibility, Pearson and Spearman coefficients | `experiments/notebooks/rebuttal_correlation.ipynb` contains the correlation analysis. Requires result rows. |
| Tables 6, 7, 8, 9 | Comparative table expanded by dataset/model/base method | Same metrics workflow as Table 1. App. K identifies NN/GS, NN/DiCE, LightGBM/GS and LR/GS respectively. Current YAML contains those model families. |

The unnumbered dataset and model tables in App. E document input characteristics and settings. They can be checked against the dataset wrappers and YAML. LightGBM uses fixed leaves/estimators/min-child/subsample 15/30/20/0.8, LR uses lbfgs/L2/C=1/max_iter=100. Both set fixed seed 42. The YAML contains the DiCE, FACE, RBR and ROAR parameter grids listed in App. E.3. The `all.sh` overrides disable end-to-end methods for that sweep. [BetaRCE manuscript, §§4.1–4.4 and appendices D–K](https://arxiv.org/pdf/2408.04842)

## Zhao execution and paper-to-code comparison

`python model.py` executes at import time, downloads OpenML Adult v2, takes a stratified 80/20 split (seed 42), standardizes numeric features and one-hot encodes categoricals with unknown categories ignored. It attempts one query only if the first test row is predicted negative. Imports require NumPy, pandas and scikit-learn. No environment lock, CLI, solver dependency, seed for Gaussian draws, PyTorch training entry, checkpoint, or experiment config is supplied at HEAD. Git history contains a deleted Adult PyTorch notebook (`32aa387:robustness_ce.ipynb`), with a 64/32 classifier and an adversarial-example experiment. Its training settings do not establish the settings of the workshop experiments.

| Audit question | Workshop protocol | Evidence in the checked-out code |
|---|---|---|
| (a) How is ε computed? | App. A.2 estimates shift from historical and newly arrived data using Wasserstein distance. The theoretical perturbation budget is in mean squared feature-displacement units. Ground cost, squaring in the estimator, transport solver and preprocessing for this calibration are unspecified. The 10% remark explicitly describes prior work. | Main passes literal 0.005. No distance between datasets is computed. Neither W₂ nor W₂² nor a POT call appears in the calibration path. |
| (b) Which perturbation? | Gaussian feature perturbation, labels fixed, constrained mean squared displacement. | `sample_perturbations` draws iid Gaussian entries with SD 0.1 on **raw numeric columns only**. If m is the mean squared row norm, it multiplies by √(ε/(m+10⁻¹²)). Pre-fit cost becomes εm/(m+10⁻¹²), just below ε for m>0 in exact arithmetic. This measures the paired displacement, an upper bound on optimal squared transport cost under the corresponding coupling. Categoricals and labels are unchanged. |
| (c) Steps, lr, weight decay? | Starts at old weights, one or a few gradient steps. App. A.2 specifies weight decay. Exact step count, lr and decay coefficient for the experiments are unresolved. | `fine_tune_model` constructs a fresh sklearn LR with lbfgs and max_iter=200, fits to completion or iteration cap. No warm start, step size or explicit weight-decay coefficient. LR uses library regularization defaults. The shared `preprocessor` instance is refit in each pipeline, which can also mutate the transforms held by the original model. |
| (d) N and Wilks test? | Lemma 2.1 uses independent model draws for a fixed CFE. Compare the minimum target score to the decision threshold. The paper rounds the log expression to 1,378. | `robustness_check` defaults to 50, main passes 30. It returns minimum, mean, maximum and fraction ≥0.5. No R/α calculation or acceptance loop uses the minimum. The literal 1,378 caps CE search iterations. |
| (e) Algorithm 2 distance increase? | App. A.2 describes progressively increasing the Proto validity-loss weight or requiring a higher MILP output probability. The increment schedule is unspecified. | `generate_counterfactual` increments education-num by 1 up to 16, or hours-per-week by 5 up to 99 only if the education key is absent. It tests base probability ≥0.5 and returns the last point even on exhaustion. No Proto, MILP, distance schedule or robustness-conditioned retry. |

**Integer sample size.** At R=0.995 and α=0.999, log(1−α)/log(R)=1378.0942927. At 1,378 the attained confidence is 0.9989995272. At 1,379 it is 0.9990045296. The paper's rounded example and the minimum integer satisfying the inequality are different. [Zhao et al., Lemma 2.1 and Appendix A.2](https://openreview.net/pdf/ab334fc10d53d72e1da40aa17b4ed7924d08a28f.pdf)

| Paper item | Required producer | Availability |
|---|---|---|
| Table 1 | Shuffle into equal D1/D2 halves, train feed-forward NN on D1, generate 100 CEs per dataset, test base and D1+D2 model validity, average L1 and signed LOF inlier predictions. Methods include Proto/MILP with Ours, RF or APΔS, and ROAR. | No corresponding loaders, split IDs, Proto/MILP code, updated-model trainer, LOF evaluator or aggregation in the checkout. The single-row Adult LR workflow cannot generate any paper row under this protocol. |
| Table 2 | Mean seconds per CFE for **MILP-APΔS and MILP-Ours**, by dataset. App. A.2 names an i7-8700 CPU. | Neither timing implementation is present. Solver backend, version, licensing and timing boundaries are unresolved. A Proto timing alone cannot reproduce this comparison. |

No numbered experimental figures appear in this workshop PDF. Theorem 1 bounds parameter movement under its assumptions. A fit to the demo's LR coefficients would additionally need a common feature coordinate system because the demo refits its scaler. [Zhao workshop paper](https://openreview.net/pdf/ab334fc10d53d72e1da40aa17b4ed7924d08a28f.pdf)

## Assumptions and outstanding evidence

- The public manuscripts identified above stand in for the missing local papers for this audit. Published performance targets were never inputs to these checks.
- The pinned source establishes what this checkout does. Historic result bundles, resolved run YAMLs, exact model pools and split indices would be needed to identify which implementation produced the published BetaRCE values. Stage 1's requested 95% one-sided bound is explicitly supported by the Table 1 caption.
- Zhao dataset identities, per-dataset feature treatment, NN training and fine-tuning settings, ε estimator, CE loss schedules, LOF settings, seeds and solver details require author artifacts or explicit assumptions for a reconstruction. These are future Stage 2 dependencies. None blocks the Stage 0 audit.

## Rerunning the audit checks

From the workspace root in PowerShell, these read-only commands reproduce the principal checks. Table/figure attribution is manual source review using the pinned files and paper editions above.

```powershell
git -C vendor/betarce rev-parse HEAD
git -C vendor/zhao rev-parse HEAD
git -C vendor/betarce ls-files -s src/explainers/CARLA
Get-ChildItem -Force papers,vendor/betarce/src/explainers/CARLA
Get-ChildItem -Recurse -File -Filter *.pdf
Get-ChildItem data/*.csv | ForEach-Object { [pscustomobject]@{File=$_.Name; Rows=(Get-Content $_.FullName | Measure-Object -Line).Lines-1; VendorMatch=(Get-FileHash $_.FullName).Hash -eq (Get-FileHash (Join-Path vendor/betarce/data $_.Name)).Hash} }
python -c "import csv; r=list(csv.DictReader(open('data/fico.csv'))); print(len(r),sum(all(float(v)>=0 for k,v in row.items() if k!='RiskPerformance') for row in r))"
Get-Content vendor/betarce/configs/config_exp*.yaml
rg -n 'get_B|bootstrap_data|X_val=X_test|early_stopping_patience|sample_classifiers|pool_hps|plausibility_neighbours|stats.beta' vendor/betarce/src
python -X utf8 -c "import json,pathlib; p=next(pathlib.Path('vendor/betarce/experiments/notebooks').glob('final*')); print('\n'.join(str(i)+' '+''.join(c['source']).splitlines()[0] for i,c in enumerate(json.loads(p.read_text(encoding='utf8'))['cells']) if c['source']))"
Get-Content vendor/zhao/model.py
git -C vendor/zhao log --all --oneline
git -C vendor/zhao show 32aa387:robustness_ce.ipynb
python -c "import math; r=.995; n=math.log(.001)/math.log(r); print(n,math.ceil(n),1-r**1378,1-r**1379)"
```
