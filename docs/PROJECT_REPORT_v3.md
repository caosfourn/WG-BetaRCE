# WG-BetaRCE: project report through 2026-11-29

## Scope and status

This repository is a reproducible research codebase for **WG-BetaRCE**: the
BetaRCE counterfactual-certification method evaluated with Wasserstein-style
model-space shifts inspired by Zhao et al. The project has completed source
audit, three BetaRCE reproduction protocols, a clean-scenario harness, and a
Zhao-style sampler pilot. It is currently in Stage 2.5 controlled-drift
calibration. **Phase A, Phase B, Stage 3, Stage 4 and the guided optimizers
V2/V3 have not run.**

All reported artifacts are stored under `results/`, with configs, seeds,
source digests and manifests. Vendor code remains under `vendor/`; project
changes live under `work/src/` wrappers/adapters.

## 1. Inputs and repository provenance

Two upstream repositories were cloned and pinned:

| Component | Pinned source | Role in this project |
|---|---|---|
| BetaRCE | `istepka/betarce`, commit `f1e1b9892d3d0d055b117b88df7a2e32f296f7f2` | Growing Spheres, BetaRCE method, data wrappers and original experimental design |
| Zhao robustness CE | `zhaoxuan00707/robustness_ce`, commit `2e0516ece736485eefa7b21c94879d545f08fce0` | Paper-method reference for Wasserstein shifts and fine-tuning ideas |

The local paper directory was empty during Stage 0. The audit therefore used
the linked BetaRCE manuscript and Zhao workshop paper. The `data/` directory
contains the BetaRCE datasets. HELOC is represented by the vendor name
`fico`; filtering its negative sentinel values produces 2,502 rows, which is
asserted by the harness. SBA and a verified Zhao Credit dataset are absent.

## 2. Stage 0: audit

`AUDIT.md` records entry points, dependencies, data transformations, paper
figure/table routes and discrepancies. The most consequential findings were:

- BetaRCE's released default runner uses its own protocol rather than a clean
  literal reproduction of the paper: its pool trainer validated on the outer
  test fold, did not restore dropout training mode after validation, and
  cumulatively bootstrapped member data.
- Architecture and Seed scenarios were data-resampled too, confounding their
  intended single-factor interpretations.
- In the released path, original, certification and evaluation models came
  from a shared pool and can overlap. Candidate generation also occurred
  inside an evaluation-model loop rather than once per query.
- The paper's Table 1 description calls for a 95% one-sided lower bound,
  whereas the released `config_exp.yaml` passes 0.9 to a one-sided test.
- The package eagerly imports CARLA. CPLEX is named in dependencies but is
  not needed for Growing Spheres plus BetaRCE; it was not installed.
- Zhao's checkout is an Adult logistic-regression demonstration, not the
  producer for Tables 1–2. It lacks the released end-to-end Table protocol,
  MILP/Proto implementation, SBA/Credit data path and timing producer.

## 3. Stage 1: BetaRCE reproduction

The requested NN + Growing Spheres setting was run on Diabetes and HELOC/FICO
with three folds and three global seeds. The NN is the 3×128 ReLU model with
Adam 1e-3, BCE, patience 5 and the vendor preprocessing. Target Table 1
values are isolated in `targets/stage1.json`, not algorithm code.

Three protocols were compared:

| Protocol | Meaning |
|---|---|
| A | As released: `config_exp.yaml` behavior, including shared pool and cumulative bootstrap behavior |
| B | Paper-as-described training/certification corrections, but still scenario-confounded |
| C | B plus disjoint original/certification/evaluation roles, fixed CFE per query and seeded manifests |

The run created `results/stage1/A`, `B`, and `C`, environment provenance in
`results/stage1/env.txt`, comparison CSVs and plots. The numerical Table 1
reproduction did not meet the provisional tolerances: only 22–29 of 72 cells
were in tolerance. Pairwise qualitative method ordering was much better,
matching 68–72 of 78 comparisons. The source of the numerical gap remains
unidentified; missing evidence includes authors' resolved run YAMLs,
`kdd/01_12` Feather result bundles, checkpoint pools and draw order.

The result was not altered to match paper targets.

### Stage 1 limitations versus the paper, and repository response

The following are protocol discrepancies or engineering faults found in the
released code. They are not claims that the paper is incorrect. Protocol A
preserves the released behavior for comparison; B/C/D progressively correct
the implementation without tuning toward paper numbers.

| Released behavior or limitation | Paper-side expectation | Likely consequence | Repository response |
|---|---|---|---|
| `config_exp.yaml` passes 0.9 to a one-sided Beta lower-bound test | Table 1 caption and §4.1 describe a 95% one-sided lower bound | A looser 10% lower tail can accept candidates that a 5% tail would reject | B/C/D use Jeffreys `Beta(0.5+s, 0.5+k-s)` and accept when `beta.ppf(0.05, ...) >= delta`; unit tests compare against SciPy |
| Pool training validates on the outer test fold | Paper describes an internal training/validation split | Outer-test leakage into early stopping/model selection | B/C/D split the outer training fold 80/20 using the fixed validation seed; outer test rows are evaluation/query rows only |
| Validation switches the NN to `eval()` and the following epoch does not restore training mode | Dropout should be active during all training epochs | Dropout is disabled after the first validation pass | B/C/D call `model.train()` each training epoch after validation |
| Pool members bootstrap the preceding member's sample | Bootstrap members should independently sample the original training partition | Training support cumulatively degrades; Architecture/Seed are unintentionally data-shifted | B/C/D bootstrap directly from the original training partition; D tests the expected ≈0.632 unique-row fraction and member-order independence |
| Seed and Architecture scenarios also bootstrap data | Scenario definitions vary only initialization or architecture | Scenarios are confounded and can appear nearly identical | D uses fixed data/architecture for Seed, fixed data/init for Architecture, and bootstrap-only variation for Bootstrap |
| Architecture grid is width 32–256 in released YAML | Appendix E.4 states widths 64–256 and depth 3–5 | Released Architecture condition has an extra, narrower model region | B/C/D use depth 3–5 and width 64–256; repeated architecture tuples are rejected in D |
| Original, certifier and evaluation draws can overlap in the shared pool | Evaluation models should be independent of the model space used to select/certify a CFE | Selection/certification/evaluation leakage and optimistic ER | C/D partition pools into distinct M, E1/certification and evaluation roles; D adds a disjoint E2 check ensemble and asserts checkpoint/tuple disjointness |
| A generates a CFE inside an evaluation-model loop | One base CFE and one robust CFE should be generated per query before evaluation | A query is evaluated with a mixture of generated points rather than one deployable CFE | C/D generate fixed base and robust CFE per query, record failures and evaluate the same point across evaluation models |
| Draws use global reseeding and pool filenames, making 1/30/32 draws prefix-overlap | Independent role draws and reproducible provenance are required for leak-free evaluation | Original/evaluation/certification samples overlap; draw order is not reliably auditable | C/D seed program entry, log pool/draws/checkpoint IDs and assert role non-overlap |
| Failed base/post-hoc searches can be skipped or cause downstream arithmetic failure | Failures need explicit denominators and an end-to-end interpretation | Reported conditional ER can silently exclude no-recourse cases | C/D store base/post-hoc failure events, conditional ER, fallback-to-base end-to-end ER, no-recourse rate and query-level clustered uncertainty |
| Released grouped SE treats repeated rows as independent | Query/world/fold dependence must be acknowledged | Naive SE can understate uncertainty | The original notebook-style grouped SD/√count is retained for reproduction, while D also reports query-cluster bootstrap intervals and across-seed SD |

Even after these changes, B/C/D are not numerical reproductions of Table 1:
the released historical run configurations, result bundles and pool/draw order
are unavailable. Protocol D is therefore a better-controlled evaluation
harness, not evidence that it duplicates the unpublished paper run exactly.

## 4. Stage 1.5: scenario cleanup and evaluation diagnostics

Stage 1.5 preserved A/B/C and introduced protocol D. D is the principal
pre-Stage-3 harness. It separates roles as original M, search/certification
ensemble E1, fresh check ensemble E2 and evaluation models, with disjoint
checkpoint identifiers and model-defining tuples.

Unlike A/B/C, D changes only the named scenario factor:

- **Seed:** fixed full training data and 3×128 architecture; only initialization/RNG differs.
- **Architecture:** fixed training data and initialization seed; depth/width differs.
- **Bootstrap:** fixed 3×128 architecture/init; independent bootstrap samples from original training rows.

Key findings:

- At delta 0.9, conditional evaluation ER was about 0.97–0.98 in the D
  settings. For example, D Bootstrap gave 0.9718 on Diabetes and 0.9701 on
  HELOC/FICO; D Seed gave 0.9806 and 0.9829 respectively.
- E1 posterior predictions, E2 and evaluation validity were close in the
  fresh-ensemble probe, but E2 acceptance was appreciably lower at delta 0.8
  for Bootstrap than for Seed/Architecture.
- Cumulative bootstrap in A did shrink unique training support: the mean fell
  from 676 rows for member 0 to 45.2 for member 49. D Bootstrap's mean unique
  row fraction was 0.6315 with essentially zero member-order slope, matching
  the expected independent-bootstrap behavior.
- A had larger held-out ensemble disagreement than B/C/D. This supports the
  observation that A is more diverse, but it does not isolate a single causal
  mechanism because A changes several training factors simultaneously.
- Protocol D coverage and end-to-end results exposed failure/no-recourse
  differences that the old row-level ER did not show. Diabetes had no-recourse
  rates from 0.0667 to 0.1333 depending on scenario; HELOC/FICO had zero in
  these D runs.

The full D results, fresh-ensemble probe, diversity tables and limitations are
in `results/stage1p5/` and `REPORT.md`.

## 5. Stage 2: Zhao-style samplers in harness D

Stage 2 did **not** claim to reproduce Zhao Tables 1–2. Instead it implemented
the paper-described sampler concept inside the D harness:

- a `ModelSpaceSampler` abstraction with Bootstrap, Seed and Architecture
  adapters plus Wasserstein fine-tuning and full-retraining samplers;
- Gaussian shifts in transformed/scaled feature space, labels fixed and
  rescaled to exact mean squared displacement epsilon;
- POT squared-Euclidean transport calibration from D1/D2 random splits;
- NN and a separate strongly-convex LR recipe for theorem diagnostics;
- Wilks calculation `ceil(log(1-alpha)/log(R))`, including the distinction
  between the paper's rounded 1,378 and the minimum sufficient integer 1,379
  for R=0.995, alpha=0.999.

The Stage 2 pilot trained M on D1 and reference models on D1∪D2. It found
that NN Wasserstein fine-tuning at eta 1e-3 and 1–20 steps was often nearly
identical to M, while Wasserstein full retraining was epsilon-sensitive. The
pilot is limited: the D1/D2 split is iid, and NN Diabetes collapsed in six of
nine settings (180 base-GS failures out of 270 attempts). Its metrics are
therefore not evidence for performance on temporal or covariate drift.

The exact sampler validation, epsilon tables, fidelity results, theorem plot,
Wilks table and pilot outputs are under `results/stage2/`.

## 6. Stage 2.5: controlled-drift worlds

Stage 2.5 was designed to test the actual calibration question before any
full WG-BetaRCE experiment. A world is `(dataset, fold, seed, family,
direction, magnitude)` with T0 pre-history, T1 current data, M trained on T1,
and T2 future data used only for 25 reference retrains. A restricted public
object prevents samplers from receiving T2 or reference models.

Families are F0 uniform resampling, F1 translation, F2 tilted resampling, F3
exact mean-square Gaussian shifts and F4 label-flip stress. Original
preregistration is frozen in `results/stage2p5/PREREG.md`; its A1 and A1.6
amendments are already recorded there. No new amendment has been applied.

### 6.1 Compute gate and Phase 0

The original full plan projected 43.36 hours at six workers, over the 12-hour
gate. A1 replaced it with Phase 0 mapping, then a Bootstrap-only Phase A
gate, then Phase B only after approval. Phase 0 was run as cacheable,
model-only calibration and later corrected to evaluate guards in each world's
T1 frame.

The complete corrected aggregation contains 324 worlds and 282 worlds with
reference-model metrics. Diabetes has a corrected guard failure rate of
25/108 = 23.15%, so the fixed fallback selects **Wine + HELOC/FICO** for the
future both-dataset design. Wine has 2/108 corrected guard failures and
HELOC/FICO has 0/108.

The corrected cache analysis showed that F0/F2 use chained resampling: about
62–64% of T0 rows are distinct in T1 and about 45–47% are distinct in T2.
Thus their F0 width includes resampling-thinning noise. Seventeen
corrected-guard-passing worlds lack 25 reference models: 16 are F1 at tau
0.2/0.4 and one is F3 at epsilon 0.64. Excluding them biases the old mapping
because missing references are conditional on the old guard decision.

The common-floor mapping initially retained no F3 magnitude. F1/F3 mapping is
therefore explicitly provisional until an initialization-only F0-same floor is
available; F2 continues to use chained F0 as its appropriate covariate-shift
control.

### 6.2 Current V3 preparation

V3 adds launchers only; none has been run:

- Backfill 25 references for corrected-guard-passing Wine/HELOC worlds that
  lack them (13 worlds in the selected pair).
- Train F0-same references on T1 itself, for two selected datasets × three
  folds, to measure initialization-only variation.
- Run Phase 0b refined F1 worlds: random and boundary-normal directions,
  targets 3/6/10 percentage-point excess, three folds and seeds 345/346
  (72 worlds). Tau proposals are frozen only after the Phase 0b decision;
  currently they are interpolation/extrapolation proposals.

Wine tau proposals interpolate within observed ranges. HELOC proposals for
both random and boundary-normal directions require extrapolation, so they
carry high uncertainty. The proposal table is
`results/stage2p5/phase0b_tau_proposals_v3.csv`.

The V3 draft amendment, `results/stage2p5/A2_V3_DRAFT.md`, is not applied. It
proposes family-specific floors, F2 as a covariate-only control, dropping PC1,
persistent future magnitude as primary, an extended F3 grid, and the proposed
WassFull/WassBoot/constant-epsilon/inflate-delta Phase B comparison.

### 6.3 Phase A/B remain blocked

No Phase A result exists, hence no G1-prime, G2, G3, GO, PIVOT-NEG or
PIVOT-PARTIAL decision exists. The V3 estimate is approximately 5.42 hours
for its Phase A condition set at six workers. The Phase B model-only estimate
is about 19.8 hours before search, above the 18-hour phase gate. Under A1's
ordered reductions, reducing queries helps search only, dropping PC1 has no
effect because V3 already drops it, and reducing five to three evaluation
seeds is the first likely reduction to bring the model component below the
gate. These are extrapolations from measured per-model and smoke-search times.

## 7. Reproducibility and engineering controls

- Vendored repositories are not edited. Changes are wrappers/adapters in
  `work/src/` and protocol-specific configs/launchers in `work/`.
- Stage results are separated by directory and resumable cache/model manifests.
- Protocol D and later harnesses assert role disjointness using checkpoint IDs
  and identifying tuples.
- Unit tests cover the Beta quantile calculation against SciPy, Gaussian-shift
  equality/labels/RNG behavior, sampler-role isolation and relevant Stage 2.5
  generator guards.
- Long training tasks are deliberately placed behind PowerShell background
  launchers with lock files and progress scripts. Analysis-only scripts use
  cached models/data and do not train.
- Paper targets are held in `targets/` and are not used by algorithm code.

## 8. Current decision point and next work

The immediate choice is whether to run the V3 backfill, F0-same and Phase 0b
launchers. After they finish, run the family-specific-floor cache analysis,
review retained F1/F3 conditions and only then decide whether to apply a dated
A2 amendment. Phase A must not begin before that decision. Stage 3/4 remains
out of scope until the Stage 2.5 gate is resolved.

## Primary artifacts

| Topic | Location |
|---|---|
| Audit | `AUDIT.md` |
| Consolidated Stage 1/1.5/2 report | `REPORT.md` |
| Stage 1 results | `results/stage1/` |
| Stage 1.5 diagnostics | `results/stage1p5/` |
| Stage 2 samplers and pilot | `results/stage2/` |
| Frozen Stage 2.5 preregistration | `results/stage2p5/PREREG.md` |
| Phase 0 corrected results | `results/stage2p5/phase0_*_full_corrected.*` |
| Phase 0 chain/mapping diagnostics | `results/stage2p5/phase0_*_v2_corrected.*` |
| V3 tau proposals and A2 draft | `results/stage2p5/phase0b_tau_proposals_v3.csv`, `results/stage2p5/A2_V3_DRAFT.md` |
