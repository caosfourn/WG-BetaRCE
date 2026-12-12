## Stage 2

Stage 2 implements Zhao-style Wasserstein samplers inside D and a data-growth pilot. It does not reproduce Zhao Tables 1–2 or their MILP timing comparison. No author replies were present in work/inbox at the start. The optional vendor demo was skipped because it downloads a different dataset and does not contribute to the requested validation.

The final smoke setting took 2.82 seconds excluding process startup, and 15.24 seconds for its command. The six-worker projection was 2.26 hours, below the 12-hour gate. The projection used a 48-fold grid multiplier and a further tenfold dataset/cost factor.

### Recipe and assumptions

Squared Euclidean ground cost and the appendix mean-squared perturbation budget are used. Epsilon equals the squared W2 radius. The rowwise coupling upper-bounds optimal W2 squared. Gaussian shifts are normalized in float64 without clipping; NN input tensors subsequently use float32. Only the internal training partition is perturbed. Labels and validation rows remain fixed.

The supplied Zhao PDF uses Wp(Pnew,Pold) <= epsilon in the main setup and mean d(x,x+delta) <= epsilon in the linearized description. Appendix A.1 explicitly uses squared Euclidean cost and mean squared displacement. This implementation adopts the appendix units. A main-text W2 radius r maps to appendix epsilon=r squared.

D1/D2 are equal random halves of outer training, selected with each replicate seed. Scaling follows D and fits on the outer training fold, so it includes D2 feature ranges. Each model training partition has an internal 80/20 split with seed 42. The model M uses D1, while reference models use D1+D2 with no bootstrap. Full retraining uses the same training recipe and unshifted validation partition.

POT emd2 estimates the squared transport cost with uniform masses and a squared Euclidean matrix. Five subsamples have a fixed, recorded seed rule and at most 2,000 rows per side. These datasets fit under that cap, so all rows participate and repeated estimates have essentially zero spread. This random split estimates a finite-sample noise floor. It does not identify a temporal or deployment shift. Multipliers 0.25, 1, 4 and 16 are examined, with epsilon/d recorded.

NN uses D's 3×128 ReLU network, dropout 0.4, Adam 0.001, batch 128, patience 5 and 100 epochs. Its weight decay is zero, as in D. FT uses full-batch SGD with eta 0.001 and dropout enabled. LR uses the approved separate objective with intercept included in the L2 penalty and gamma=1/n_D1_internal_train, corresponding to the vendor C=1 scaling. Gamma remains fixed for reference retrains and shifted fits. LR Architecture is not applicable.

LR eta is the reciprocal of a conservative smoothness bound, using the augmented original design spectral norm plus sqrt(maximum epsilon), divided into the logistic Hessian bound and adding gamma. It is fixed across the epsilon and step grid within a setting. Full LR fits use trust-region Newton minimization with a damped Newton fallback and a checked gradient residual below 1e-7. Four settings in the earlier source-hash run failed inside SciPy with non-finite trust-region factors; that incomplete run is retained, and the final run uses a new source hash. The fallback preserves the objective and is tested against the primary solver. Seed-only LR refits on the same data converge to the same unique solution, so reference and Seed variability can be zero even with distinct checkpoint IDs.

FT and FullRetrain use matched Gaussian streams for fidelity. Reference streams and checkpoints are separate from all ensembles. The stored D adapters map E1 to cert, E2 to guide, and D evaluation to eval. Regression checks preserve their saved checkpoint IDs, identities, partitions and metrics. Guide models are not used in this pilot.

Common random directions are reused across epsilon multipliers, so grid comparisons are paired. Within each ensemble members use different streams. Base queries follow D cohorts; base GS uses a separately fixed per-query seed for deterministic query-level resume.

### Pilot results

Each row reports query-cluster bootstrap 95% intervals. Clusters are original dataset row IDs, carrying all appearances across seeds/folds. There are 2,000 bootstrap replicates. Shared model-pool dependence between different queries is not included. Spearman correlation is undefined for constant predictions or reference values; these cells are explicitly missing.

| Family | Dataset | Ensemble | Bias [95% CI] | MAE [95% CI] | Spearman |
|---|---|---|---|---|---:|
| LR | diabetes | Bootstrap | -0.0087 [-0.0698, 0.0526] | 0.4811 [0.4632, 0.4996] | 0.023 |
| LR | diabetes | Seed | 0.4222 [0.3640, 0.4808] | 0.4222 [0.3640, 0.4808] | nan |
| LR | diabetes | WassFT_s1_eps0.25 | 0.4043 [0.3444, 0.4633] | 0.4300 [0.3737, 0.4858] | 0.093 |
| LR | diabetes | WassFT_s1_eps1 | 0.3730 [0.3126, 0.4337] | 0.4277 [0.3736, 0.4825] | 0.063 |
| LR | diabetes | WassFT_s1_eps16 | -0.0729 [-0.1516, 0.0091] | 0.4625 [0.4125, 0.5173] | 0.091 |
| LR | diabetes | WassFT_s1_eps4 | 0.2380 [0.1654, 0.3124] | 0.4317 [0.3807, 0.4824] | 0.062 |
| LR | diabetes | WassFT_s20_eps0.25 | 0.3375 [0.2758, 0.3983] | 0.4262 [0.3749, 0.4775] | 0.121 |
| LR | diabetes | WassFT_s20_eps1 | 0.1791 [0.1096, 0.2508] | 0.4418 [0.3994, 0.4847] | 0.105 |
| LR | diabetes | WassFT_s20_eps16 | -0.4044 [-0.4751, -0.3287] | 0.5472 [0.4928, 0.6056] | -0.002 |
| LR | diabetes | WassFT_s20_eps4 | -0.1562 [-0.2282, -0.0839] | 0.4637 [0.4186, 0.5143] | 0.130 |
| LR | diabetes | WassFT_s5_eps0.25 | 0.3667 [0.3056, 0.4267] | 0.4273 [0.3742, 0.4808] | 0.096 |
| LR | diabetes | WassFT_s5_eps1 | 0.2641 [0.1974, 0.3338] | 0.4303 [0.3822, 0.4770] | 0.125 |
| LR | diabetes | WassFT_s5_eps16 | -0.3473 [-0.4175, -0.2722] | 0.5108 [0.4572, 0.5680] | 0.055 |
| LR | diabetes | WassFT_s5_eps4 | -0.0225 [-0.0974, 0.0548] | 0.4569 [0.4139, 0.5054] | 0.117 |
| LR | diabetes | WassFull_eps0.25 | 0.1090 [0.0477, 0.1703] | 0.4368 [0.4050, 0.4688] | 0.167 |
| LR | diabetes | WassFull_eps1 | -0.1083 [-0.1690, -0.0457] | 0.4699 [0.4412, 0.5013] | 0.122 |
| LR | diabetes | WassFull_eps16 | -0.4225 [-0.4939, -0.3474] | 0.5602 [0.5045, 0.6176] | -0.023 |
| LR | diabetes | WassFull_eps4 | -0.3390 [-0.4048, -0.2689] | 0.5353 [0.4915, 0.5835] | 0.077 |
| LR | fico | Bootstrap | 0.1523 [0.0917, 0.2116] | 0.4785 [0.4569, 0.4985] | 0.209 |
| LR | fico | Seed | 0.5407 [0.4794, 0.6022] | 0.5407 [0.4794, 0.6022] | nan |
| LR | fico | WassFT_s1_eps0.25 | 0.5293 [0.4679, 0.5906] | 0.5369 [0.4759, 0.5973] | 0.075 |
| LR | fico | WassFT_s1_eps1 | 0.5091 [0.4475, 0.5707] | 0.5281 [0.4683, 0.5874] | 0.074 |
| LR | fico | WassFT_s1_eps16 | 0.3203 [0.2488, 0.3882] | 0.4749 [0.4200, 0.5319] | 0.188 |
| LR | fico | WassFT_s1_eps4 | 0.4405 [0.3758, 0.5073] | 0.5157 [0.4592, 0.5745] | 0.069 |
| LR | fico | WassFT_s20_eps0.25 | 0.4838 [0.4215, 0.5461] | 0.5225 [0.4664, 0.5807] | 0.099 |
| LR | fico | WassFT_s20_eps1 | 0.4003 [0.3354, 0.4640] | 0.5022 [0.4490, 0.5582] | 0.164 |
| LR | fico | WassFT_s20_eps16 | -0.1414 [-0.2123, -0.0656] | 0.4100 [0.3572, 0.4657] | 0.174 |
| LR | fico | WassFT_s20_eps4 | 0.1574 [0.0888, 0.2245] | 0.4245 [0.3727, 0.4727] | 0.230 |
| LR | fico | WassFT_s5_eps0.25 | 0.5020 [0.4407, 0.5635] | 0.5263 [0.4683, 0.5853] | 0.095 |
| LR | fico | WassFT_s5_eps1 | 0.4428 [0.3801, 0.5086] | 0.5171 [0.4634, 0.5737] | 0.105 |
| LR | fico | WassFT_s5_eps16 | -0.0025 [-0.0723, 0.0681] | 0.3951 [0.3431, 0.4480] | 0.214 |
| LR | fico | WassFT_s5_eps4 | 0.2868 [0.2180, 0.3527] | 0.4583 [0.4060, 0.5103] | 0.199 |
| LR | fico | WassFull_eps0.25 | 0.1616 [0.1028, 0.2211] | 0.4574 [0.4293, 0.4839] | 0.256 |
| LR | fico | WassFull_eps1 | -0.0265 [-0.0863, 0.0329] | 0.4316 [0.4051, 0.4593] | 0.265 |
| LR | fico | WassFull_eps16 | -0.2252 [-0.2980, -0.1469] | 0.4343 [0.3763, 0.4927] | 0.084 |
| LR | fico | WassFull_eps4 | -0.1770 [-0.2433, -0.1099] | 0.4260 [0.3805, 0.4717] | 0.170 |
| NN | diabetes | Arch | 0.2614 [0.1088, 0.4106] | 0.6737 [0.6256, 0.7206] | -0.321 |
| NN | diabetes | Bootstrap | 0.0902 [0.0279, 0.1520] | 0.2761 [0.2496, 0.3039] | 0.674 |
| NN | diabetes | Seed | 0.2659 [0.1377, 0.3885] | 0.5525 [0.4868, 0.6137] | 0.055 |
| NN | diabetes | WassFT_s1_eps0.25 | 0.6124 [0.5051, 0.7140] | 0.6124 [0.5051, 0.7140] | 0.047 |
| NN | diabetes | WassFT_s1_eps1 | 0.6135 [0.5063, 0.7150] | 0.6135 [0.5063, 0.7150] | 0.032 |
| NN | diabetes | WassFT_s1_eps16 | 0.6142 [0.5051, 0.7165] | 0.6203 [0.5141, 0.7218] | 0.025 |
| NN | diabetes | WassFT_s1_eps4 | 0.6124 [0.5038, 0.7140] | 0.6144 [0.5072, 0.7153] | 0.043 |
| NN | diabetes | WassFT_s20_eps0.25 | 0.5381 [0.4281, 0.6403] | 0.5403 [0.4307, 0.6410] | 0.315 |
| NN | diabetes | WassFT_s20_eps1 | 0.5426 [0.4371, 0.6420] | 0.5482 [0.4432, 0.6492] | 0.309 |
| NN | diabetes | WassFT_s20_eps16 | 0.5357 [0.4051, 0.6591] | 0.6716 [0.5799, 0.7594] | -0.248 |
| NN | diabetes | WassFT_s20_eps4 | 0.5562 [0.4489, 0.6612] | 0.5907 [0.4931, 0.6861] | 0.059 |
| NN | diabetes | WassFT_s5_eps0.25 | 0.5933 [0.4869, 0.6979] | 0.5934 [0.4870, 0.6980] | 0.179 |
| NN | diabetes | WassFT_s5_eps1 | 0.5937 [0.4865, 0.6970] | 0.5943 [0.4883, 0.6970] | 0.137 |
| NN | diabetes | WassFT_s5_eps16 | 0.5989 [0.4892, 0.7066] | 0.6294 [0.5250, 0.7294] | -0.090 |
| NN | diabetes | WassFT_s5_eps4 | 0.5972 [0.4901, 0.6987] | 0.6068 [0.5010, 0.7078] | 0.082 |
| NN | diabetes | WassFull_eps0.25 | 0.2031 [0.0894, 0.3134] | 0.4626 [0.4051, 0.5169] | 0.330 |
| NN | diabetes | WassFull_eps1 | 0.0972 [0.0104, 0.1774] | 0.3339 [0.2927, 0.3751] | 0.638 |
| NN | diabetes | WassFull_eps16 | 0.0055 [-0.0220, 0.0311] | 0.0770 [0.0558, 0.0988] | 0.887 |
| NN | diabetes | WassFull_eps4 | 0.0142 [-0.0413, 0.0613] | 0.1894 [0.1614, 0.2230] | 0.775 |
| NN | fico | Arch | 0.1503 [0.1021, 0.1979] | 0.3314 [0.2962, 0.3642] | 0.455 |
| NN | fico | Bootstrap | 0.1103 [0.0602, 0.1579] | 0.3641 [0.3401, 0.3890] | 0.424 |
| NN | fico | Seed | 0.1426 [0.0982, 0.1850] | 0.2855 [0.2520, 0.3176] | 0.594 |
| NN | fico | WassFT_s1_eps0.25 | 0.5275 [0.4733, 0.5775] | 0.5275 [0.4733, 0.5775] | 0.107 |
| NN | fico | WassFT_s1_eps1 | 0.5270 [0.4735, 0.5773] | 0.5296 [0.4759, 0.5798] | 0.042 |
| NN | fico | WassFT_s1_eps16 | 0.5166 [0.4601, 0.5686] | 0.5372 [0.4815, 0.5879] | -0.039 |
| NN | fico | WassFT_s1_eps4 | 0.5240 [0.4687, 0.5746] | 0.5330 [0.4793, 0.5841] | -0.048 |
| NN | fico | WassFT_s20_eps0.25 | 0.4954 [0.4376, 0.5491] | 0.5182 [0.4636, 0.5660] | 0.103 |
| NN | fico | WassFT_s20_eps1 | 0.4987 [0.4406, 0.5531] | 0.5302 [0.4750, 0.5805] | -0.066 |
| NN | fico | WassFT_s20_eps16 | 0.3897 [0.3127, 0.4605] | 0.5922 [0.5404, 0.6431] | -0.206 |
| NN | fico | WassFT_s20_eps4 | 0.4584 [0.3927, 0.5205] | 0.5568 [0.5020, 0.6087] | -0.155 |
| NN | fico | WassFT_s5_eps0.25 | 0.5195 [0.4654, 0.5722] | 0.5327 [0.4786, 0.5832] | 0.015 |
| NN | fico | WassFT_s5_eps1 | 0.5187 [0.4647, 0.5719] | 0.5353 [0.4803, 0.5863] | 0.011 |
| NN | fico | WassFT_s5_eps16 | 0.4874 [0.4249, 0.5442] | 0.5452 [0.4910, 0.5973] | -0.066 |
| NN | fico | WassFT_s5_eps4 | 0.5004 [0.4416, 0.5543] | 0.5382 [0.4826, 0.5898] | -0.020 |
| NN | fico | WassFull_eps0.25 | 0.1055 [0.0632, 0.1462] | 0.2816 [0.2523, 0.3092] | 0.618 |
| NN | fico | WassFull_eps1 | 0.0569 [0.0129, 0.0988] | 0.2965 [0.2707, 0.3222] | 0.583 |
| NN | fico | WassFull_eps16 | -0.0086 [-0.0625, 0.0423] | 0.3854 [0.3593, 0.4140] | 0.201 |
| NN | fico | WassFull_eps4 | 0.0027 [-0.0473, 0.0498] | 0.3482 [0.3229, 0.3754] | 0.378 |

These estimates describe this random data-growth experiment. They do not establish a best sampler or transfer performance under real temporal shifts.

### Width and fidelity

LR, diabetes: FT held-out agreement with M ranges from 0.9171 to 0.9991 across grid cells. Some FT cells differ from M on more than 1% of held-out predictions. Width diagnostics alone do not establish that a space is too wide.
LR, fico: FT held-out agreement with M ranges from 0.9290 to 0.9995 across grid cells. Some FT cells differ from M on more than 1% of held-out predictions. Width diagnostics alone do not establish that a space is too wide.
NN, diabetes: FT held-out agreement with M ranges from 0.9983 to 1.0000 across grid cells. The FT model space is almost identical to M by the descriptive 99% agreement criterion.
NN, fico: FT held-out agreement with M ranges from 0.9833 to 0.9999 across grid cells. Some FT cells differ from M on more than 1% of held-out predictions. Width diagnostics alone do not establish that a space is too wide.
LR, base_cfe: matched FT/full mean agreement 0.6313, mean absolute probability gap 0.0545, pooled across the grid. The CSV preserves each setting.
LR, heldout: matched FT/full mean agreement 0.9404, mean absolute probability gap 0.0408, pooled across the grid. The CSV preserves each setting.
NN, base_cfe: matched FT/full mean agreement 0.5029, mean absolute probability gap 0.0825, pooled across the grid. The CSV preserves each setting.
NN, heldout: matched FT/full mean agreement 0.9193, mean absolute probability gap 0.0631, pooled across the grid. The CSV preserves each setting.

### LR theorem sanity check

Theorem 1 concerns convex losses and exact regularized minimizers. Numerical minimizers here satisfy the reported gradient tolerance. It is an upper bound, not an equality or a prediction of a log-log slope. These checks provide no theorem claim for NN models or few-step FT.

Lx is estimated as the maximum ratio of the change in the per-example parameter gradient at theta_old to the feature displacement norm over all sampled row pairs in each setting. This finite-pair estimate can underestimate a global Lipschitz constant. The plotted bound uses this estimate and fixed gamma.

| Dataset | Log-log slope | Shift draws | Max gradient residual | Fraction below estimated bound |
|---|---:|---:|---:|---:|
| diabetes | 0.872 | 1152 | 9.4e-10 | 1.000 |
| fico | 0.479 | 1152 | 9.3e-10 | 1.000 |

Wilks uses the ceiling of log(1-alpha)/log(R). The test verifies the paper's rounded example against the minimum sufficient integer. The comparison table varies Wilks R and alpha and fixes Beta's one-sided alpha at D's 0.95, with zero, one and two failures.

### Failures and rerun

LR, diabetes: 0 base GS failures out of 270 attempts. Pilot metrics condition on successful base CFEs.
LR, fico: 0 base GS failures out of 270 attempts. Pilot metrics condition on successful base CFEs.
NN, diabetes: 180 base GS failures out of 270 attempts. Pilot metrics condition on successful base CFEs.
NN, fico: 0 base GS failures out of 270 attempts. Pilot metrics condition on successful base CFEs.

NN Diabetes has 180 failures out of 270 attempts, with all searches failing in 6 settings. Its pilot represents only 90 successful CFEs. This selection materially limits generalization; the full seed/fold matrix was attempted and failures were retained. original_model_diagnostics.csv records held-out probability ranges and class proportions without retraining or altering the search.
In those 6 all-failure NN Diabetes settings, M's held-out positive prediction fraction ranged from 0.000 to 0.000. This describes the saved models and does not prove that no recourse exists outside the sampled search region.

Activate betarce and run make stage2. The PowerShell entry point is powershell -ExecutionPolicy Bypass -File work/run_stage2.ps1. An explicit Python command is & "C:/Users/admin/miniconda3/envs/betarce/python.exe" work/src/run_stage2.py with the environment and Library/bin on PATH. POT 0.9.7.post1 is installed in work/deps/stage2 and loaded explicitly. pip freeze recorded the editable CARLA path but could not resolve its Git remote due to a permission error; this environment provenance limitation is retained in env.txt. Configs, source digests, seeds, data digests and vendor commit are recorded in each setting manifest. Stage 1 and Stage 1.5 artifacts are read-only inputs.
