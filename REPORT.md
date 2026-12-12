# WG-BetaRCE research report

## Stage 0 discrepancies

Stage 0 examined source and inputs. Experimental outcomes, run-to-run variance, timing and acceptance decisions are pending. [AUDIT.md](AUDIT.md) contains the complete output map, commit identifiers, assumptions and repeatable checks.

| Issue | Evidence | Consequence for interpretation |
|---|---|---|
| BetaRCE confidence convention | Paper §4.1 and Table 1 caption specify a one-sided 95% lower bound. App. K labels comparisons 0.9. The released `config_exp.yaml` and `BetaRob.__get_left_bound_beta` select a 10% lower tail. | A default run and the requested Table 1 protocol can accept different candidates. |
| Validation uses evaluation data | Paper App. E.1 describes an internal 80/20 training split. The active NN ensemble path passes the outer test fold to `train_K_mlps` as validation for early stopping. | Test labels influence model selection. Validation also leaves dropout disabled for subsequent epochs. |
| Changes across ensemble members | `train_K_mlps` reassigns the worker's training arrays to their bootstrap resample every iteration. The NN pool uses one worker by default. YAML architecture widths start at 32, paper App. E.4 at 64. | Architecture and Seed runs can change the training data as well as the named factor. |
| Evaluation and certification overlap | `Experiment.sample_classifiers` draws 1, 30 and 32 models from the same 50 checkpoints, repeatedly resetting the seed. CFE generation is inside the evaluation loop. | Evaluation includes familiar checkpoints. The 30 evaluations of a query can use different generated CFEs. |
| Published plots and tables have missing intermediate inputs | The results notebook expects consolidated Feather files, older column names and cross-scenario runs. The parameter launcher misspells the YAML name. Multi-k sampling passes a list as a NumPy shape. RobX's supplied τ grid is narrower than App. E.3. The analytic maximum-δ script uses a different prior from the runtime certifier. | The current scripts do not establish the configuration or data lineage of every published cell. |
| Zhao shift and training | Paper §2 and App. A.2 describe a data-derived radius, fine-tuning the old NN and applying weight decay. `model.py` passes a fixed radius, rescales Gaussian numeric noise and fits a new logistic regression with a shared, refitted preprocessor. | The demo represents a different distribution of changed models. |
| Zhao certification and search | `model.py` evaluates 30 draws and reports summary scores. Its 1,378 constant limits feature-edit iterations. No Wilks decision, Proto or MILP search consumes the scores. | The demo cannot produce Table 1 or the MILP timing comparison in Table 2. |
| Wilks rounding | At the paper's R and α, the real-valued sample count is 1378.0942927. Direct evaluation of 1−Rᴺ crosses the requested confidence between 1,378 and 1,379. | Distinguish the published rounded example from the minimum sufficient integer. |

Paper evidence for the Stage 0 audit came from the [BetaRCE manuscript](https://arxiv.org/pdf/2408.04842) and the [Zhao workshop paper](https://openreview.net/pdf/ab334fc10d53d72e1da40aa17b4ed7924d08a28f.pdf). The local paper files were absent during that audit and are now present. Verified Zhao SBA/Credit data and the contents of the pinned CARLA submodule remain missing. All six BetaRCE inputs were identified, including HELOC's coded-missing-value filter. No dataset was substituted.

## Stage 1 · BetaRCE, neural network with GrowingSpheres

Stage 0 describes the inputs at audit time. The BetaRCE PDF is now present. The Stage 1 training runner reads the vendored experiment YAML, the local dataset wrappers and the requested overrides. Only the comparison script reads the Table 1 targets. Training and acceptance use independent inputs.

### Runtime and rerun

The prepared betarce environment imports the required stack. It uses Python 3.10.22 and CPU Torch 2.4.1. The Python build and pip freeze are in `results/stage1/env.txt`. Pip could identify CARLA's editable local directory but could not resolve its Git remote. The wrapper loads the GS module without executing the eager baseline package initializer. It uses the vendor data preprocessor, MLP class, training loop and GS search. No solver is used. The two-query smoke run (Diabetes, Seed, fold 0, three evaluation models) took 14.5 s for A, 27.4 s for B and 49.8 s for C. These times include pool training and query processing with three concurrent jobs.

From the workspace root, use the prepared environment:

```sh
conda activate betarce
make stage1
```

PowerShell equivalent on this host, where GNU make is absent:

```powershell
$e = 'C:/Users/admin/miniconda3/envs/betarce'
$env:Path = "$e;$e/Library/bin;$e/Scripts;$env:Path"
& "$e/python.exe" work/src/run_stage1.py
```

The underlying commands are `python work/src/test_stage1.py`, `python work/src/stage1.py --smoke`, `python work/src/stage1.py` and `python work/src/compare_stage1.py`. The full local run uses six independent single-threaded CPU workers (`--workers 6`). Worker count only changes scheduling. A completed setting has `complete.json`. Each model and completed query checkpoint is written atomically. The per-setting manifest contains the vendor Git commit, complete config, dataset and wrapper digests, environment digest, protocol, global seed, fold and scenario. Matching settings resume under the same hash. Each protocol has a separate model directory.

### Protocol decisions and deviations

An initial wrapper attempted to enable dropout with a top-level PyTorch pre-hook. The vendor training loop calls `self.forward` directly and bypasses that hook. Its B/C caches under full-run hash `bf6de2b7824153a26b46d29e46ccfa065e1b5da8940ac47414dd4d5ac159eabb` are superseded and excluded. The corrected class restores training mode inside its actual training forward pass. A regression test records the dropout module's mode on each training and validation pass over three epochs. The corrected smoke passed, and the full experiment was restarted under a fresh digest. In the final run, query selection uses the same 50-slot draw to position the query RNG across A/B/C, independently of C's larger model pool.

- A uses the released 50-member scenario pool, model training loop with cumulative bootstrap, outer-fold early stopping, the original dropout behavior, widths 32–256 in Architecture, and a strict one-sided 90% lower-bound test. A and B regenerate CFEs inside the evaluation loop. Both replay the repeated seed reset at post-hoc construction. The overlap test measured M∩cert = 1, M∩eval = 1, cert∩eval = 30 and M∩cert∩eval = 1.
- All protocols have fixed entry seeds 345, 346 and 347. A's original unseeded pretraining permutation cannot be reconstructed. We seed it for repeatability and initialize each independently runnable setting with the replicate seed. The outer folds always use 345. Checkpoint enumeration for A/B follows the local filesystem. The released pools and cluster directory order are unavailable. Per-setting bootstraps, original training row indices, model specs and actual role draws are recorded in pool.json and draws.json.
- Crash handling in the wrapper records missing base and post-hoc results explicitly. Direct module loading bypasses unrelated dependencies and the cluster launcher. Bound lookups reuse the posterior quantile for each possible vote count. The wrapper batches NN votes and recomputes near-threshold predictions individually (within 0.0001 of 0.5). This is a numerical implementation difference from released scalar inference. GS sampling, ranking, radius and stopping rule use vendor code. Memoized searches restore the NumPy RNG state and require identical query-local RNG states. The parameter-launcher typo does not affect these runs.
- B and C use the 5% lower tail with acceptance at equality, widths 64–256, and vendor patience 5 with dropout restored before gradient forwards. They split the shuffled outer training fold 80/20 before bootstrapping, using the fixed model seed 42 for that internal split. Validation rows stay outside all member training bootstraps. The split is unstratified, following the vendor single-model helper. Feature scaling still fits on the outer training fold. Each bootstrap starts from the same internal training partition. The NN retains its stopping-epoch weights and the 100-epoch limit. All scenarios, even Seed and Architecture, still train on a bootstrap sample. Other GS settings, mutable-feature policy, preprocessing and metrics follow A.
- C draws 100 members per setting, rejects repeated architecture tuples during pool construction, and partitions one permutation into 1 original, 32 certification and 30 evaluation models. Runtime checks enforce unique checkpoint IDs and unique tuples of initialization seed, network dimensions and digest of the ordered bootstrap indices. For each query and requested δ it evaluates one fixed CFE across the 30 models. Within-search certification-ensemble reuse is retained by design.
- Diabetes and HELOC supply the table. A row-count assertion checks the negative-sentinel filter leaves 2,502 HELOC rows. Figure runs use Diabetes and Wine, separately from the table search stream, for B/C across all three scenarios and the same three seeds. They use the 95% one-sided acceptance test and report both endpoints of the central 90% posterior interval, which shares the same lower endpoint. Plausibility uses 15 training neighbors. All proximities use transformed features.
- ER and distance means condition on a successfully generated CFE. Failed generations have missing metric values and explicit reason codes. Each CSV reports its metric count or links through its config hash to the run manifest. The GS distance to base is undefined. Base distance/plausibility paper rows pool across scenarios, whereas GS ER is scenario-specific. Row-level SEs use the notebook's grouped sample SD/√count, including its second grouping for pooled GS distances. Fold/seed summaries use the setting means; global-seed SD and SE first aggregate the three folds of each replicate. Fold/seed cells share folds across replicates and should not be interpreted as nine independent datasets.

### Full-run findings

Mean ER at δ = 0.9 is conditional on successful CFEs. Differences are percentage points.

| Dataset | Scenario | A | B | C | B−A (pp) | C−B (pp) |
|---|---|---:|---:|---:|---:|---:|
| diabetes | Architecture | 0.979 | 1.000 | 0.977 | +2.1 | -2.3 |
| diabetes | Bootstrap | 0.977 | 1.000 | 0.978 | +2.3 | -2.2 |
| diabetes | Seed | 0.976 | 1.000 | 0.979 | +2.4 | -2.1 |
| fico | Architecture | 0.977 | 1.000 | 0.979 | +2.3 | -2.1 |
| fico | Bootstrap | 0.979 | 1.000 | 0.968 | +2.1 | -3.2 |
| fico | Seed | 0.978 | 1.000 | 0.977 | +2.2 | -2.3 |

At δ=0.9, B's 95% lower bound is 0.8842 for 31/32 votes and 0.9422 for 32/32. Every accepted candidate has unanimous certification votes. All 30 evaluation checkpoints belong to that ensemble. This accounts for B's perfect conditional ER in every scenario. A's 90% one-sided bound admits 31/32 votes; C's disjoint evaluation models can disagree even after unanimous certification.

Mean L1 distance from the GS base at δ=0.9, giving equal weight to each scenario.

| Dataset | A | B | C | B−A | C−B |
|---|---:|---:|---:|---:|---:|
| diabetes | 0.491 | 0.306 | 0.339 | -0.185 | +0.032 |
| fico | 2.065 | 0.960 | 0.995 | -1.105 | +0.035 |

| Protocol | Within provisional tolerance | Within variance-adjusted tolerance | Matching pairwise order |
|---|---:|---:|---:|
| A | 29/72 | 27/72 | 68/78 |
| B | 19/72 | 21/72 | 71/78 |
| C | 22/72 | 22/72 | 72/78 |

Primary protocol B hard gate: **FAIL**.
The tolerance for each cell is the larger of the provisional threshold and 1.96 times its run-to-run SD. Three independent seed runs give an imprecise SD. Both decisions remain visible in the comparison CSV.

| Protocol (table experiments) | GS attempts failed | Post-hoc attempts failed given base success, δ=0.8 | Same, δ=0.9 |
|---|---:|---:|---:|
| A | 7200/48600 | 6727/41400 | 7901/41400 |
| B | 3600/48600 | 2730/45000 | 3360/45000 |
| C | 2700/48600 | 2760/45900 | 4230/45900 |

Counts above use evaluation rows. C repeats each generation outcome 30 times. Query-level any/all failure rates and conditional post-hoc failure rates are in each protocol's failures.csv.

A→B changes validation data, dropout, resampling, architecture range and the certificate together. B→C changes model overlap and CFE reuse together. Outer folds and query rows match across protocols. These contrasts measure combined changes and sampling variation. Shifts in the set of successful CFEs affect the conditional metric means.

Vendor commit `f1e1b9892d3d0d055b117b88df7a2e32f296f7f2`. Resolved config `ba1ce27fb47482b9eee14e97a1cb6d50460b8146f08e7e3636484d7421935043`.



## Stage 1.5

Stage 1 numerical reproduction was not achieved under A/B/C. Qualitative reproduction was achieved for most pairwise orders (68–72 of 78).
The numerical gap remains unidentified. Resolved historical YAMLs, kdd/01_12 Feather bundles, checkpoint pools and draw ordering are missing. The original experimental artifacts are needed to establish how these protocols relate to the published runs.

Protocol D is the main harness for Stage 3 onward. C remains the reference with disjoint evaluation roles and a shared fixed bootstrap in Seed and Architecture.

D uses five seeds (345–349), three folds, three scenarios and two datasets. M/E1/evaluation retain C partition positions, with E2 occupying positions 63–94. All 95 roles have distinct checkpoint IDs and identifying tuples. Seeds 345–347 use the same query cohorts as C. Seeds 348–349 use the same selection procedure.

The smoke test used both datasets and all scenarios, one fold and two queries. Wall times were 50.4–79.1 seconds per setting. Multiplying the slowest full setting by 15 and by 90/6 gave a conservative 4.95-hour projection. The full run passed the 12-hour gate.

### Fresh ensemble and evaluation

| Dataset | Scenario | Delta | CFEs | E1 posterior mean | E2 validity | Eval validity | E2 unanimous | E2 accepts |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| diabetes | Architecture | 0.8 | 390 | 0.9478 | 0.9507 | 0.9438 | 0.3667 | 0.7462 |
| diabetes | Architecture | 0.9 | 390 | 0.9848 | 0.9853 | 0.9805 | 0.7359 | 0.7359 |
| diabetes | Bootstrap | 0.8 | 331 | 0.9387 | 0.9232 | 0.9181 | 0.1903 | 0.5861 |
| diabetes | Bootstrap | 0.9 | 267 | 0.9848 | 0.9758 | 0.9718 | 0.5655 | 0.5655 |
| diabetes | Seed | 0.8 | 390 | 0.9486 | 0.9434 | 0.9457 | 0.3103 | 0.7128 |
| diabetes | Seed | 0.9 | 390 | 0.9848 | 0.9804 | 0.9806 | 0.6179 | 0.6179 |
| fico | Architecture | 0.8 | 450 | 0.9471 | 0.9456 | 0.9443 | 0.3156 | 0.7244 |
| fico | Architecture | 0.9 | 450 | 0.9848 | 0.9807 | 0.9816 | 0.6222 | 0.6222 |
| fico | Bootstrap | 0.8 | 450 | 0.9432 | 0.9289 | 0.9227 | 0.2244 | 0.6044 |
| fico | Bootstrap | 0.9 | 450 | 0.9848 | 0.9725 | 0.9701 | 0.5289 | 0.5289 |
| fico | Seed | 0.8 | 450 | 0.9480 | 0.9443 | 0.9453 | 0.3378 | 0.7156 |
| fico | Seed | 0.9 | 450 | 0.9848 | 0.9823 | 0.9829 | 0.6511 | 0.6511 |

### Conditional and end-to-end outcomes

| Dataset | Scenario | Delta | Conditional ER | End-to-end ER | Coverage | No recourse |
|---|---|---:|---:|---:|---:|---:|
| diabetes | Architecture | 0.8 | 0.9438 | 0.9438 | 0.9718 | 0.1333 |
| diabetes | Architecture | 0.9 | 0.9805 | 0.9805 | 0.9872 | 0.1333 |
| diabetes | Bootstrap | 0.8 | 0.9181 | 0.8223 | 0.9486 | 0.0667 |
| diabetes | Bootstrap | 0.9 | 0.9718 | 0.7797 | 0.9513 | 0.0667 |
| diabetes | Seed | 0.8 | 0.9457 | 0.9457 | 0.9872 | 0.1333 |
| diabetes | Seed | 0.9 | 0.9806 | 0.9806 | 0.9718 | 0.1333 |
| fico | Architecture | 0.8 | 0.9443 | 0.9443 | 0.9778 | 0.0000 |
| fico | Architecture | 0.9 | 0.9816 | 0.9816 | 0.9800 | 0.0000 |
| fico | Bootstrap | 0.8 | 0.9227 | 0.9227 | 0.9489 | 0.0000 |
| fico | Bootstrap | 0.9 | 0.9701 | 0.9701 | 0.9489 | 0.0000 |
| fico | Seed | 0.8 | 0.9453 | 0.9453 | 0.9689 | 0.0000 |
| fico | Seed | 0.9 | 0.9829 | 0.9829 | 0.9844 | 0.0000 |

### Protocol comparison

Values below aggregate each protocol over its available seeds. The matched three-seed comparison is supplied separately in D_vs_C_matched_seeds.csv.

| Protocol | Dataset | Scenario | Delta | Conditional ER | Distance to base |
|---|---|---|---:|---:|---:|
| A | diabetes | Architecture | 0.8 | 0.9411 | 0.2987 |
| A | diabetes | Architecture | 0.9 | 0.9772 | 0.3934 |
| A | diabetes | Bootstrap | 0.8 | 0.9267 | 0.5428 |
| A | diabetes | Bootstrap | 0.9 | 0.9787 | 0.8017 |
| A | diabetes | Seed | 0.8 | 0.9391 | 2.1184 |
| A | diabetes | Seed | 0.9 | 0.9787 | 0.3586 |
| A | fico | Architecture | 0.8 | 0.9270 | 1.8330 |
| A | fico | Architecture | 0.9 | 0.9769 | 2.5830 |
| A | fico | Bootstrap | 0.8 | 0.9321 | 1.4609 |
| A | fico | Bootstrap | 0.9 | 0.9799 | 2.0001 |
| A | fico | Seed | 0.8 | 0.9295 | 1.4732 |
| A | fico | Seed | 0.9 | 0.9775 | 1.9063 |
| B | diabetes | Architecture | 0.8 | 0.9616 | 0.2236 |
| B | diabetes | Architecture | 0.9 | 1.0000 | 0.2883 |
| B | diabetes | Bootstrap | 0.8 | 0.9528 | 0.3441 |
| B | diabetes | Bootstrap | 0.9 | 1.0000 | 0.4953 |
| B | diabetes | Seed | 0.8 | 0.9620 | 0.1417 |
| B | diabetes | Seed | 0.9 | 1.0000 | 0.2084 |
| B | fico | Architecture | 0.8 | 0.9602 | 0.5235 |
| B | fico | Architecture | 0.9 | 1.0000 | 0.7976 |
| B | fico | Bootstrap | 0.8 | 0.9548 | 1.0521 |
| B | fico | Bootstrap | 0.9 | 1.0000 | 1.5362 |
| B | fico | Seed | 0.8 | 0.9607 | 0.5686 |
| B | fico | Seed | 0.9 | 1.0000 | 0.7849 |
| C | diabetes | Architecture | 0.8 | 0.9376 | 0.1555 |
| C | diabetes | Architecture | 0.9 | 0.9774 | 0.2528 |
| C | diabetes | Bootstrap | 0.8 | 0.9220 | 0.4082 |
| C | diabetes | Bootstrap | 0.9 | 0.9777 | 0.5694 |
| C | diabetes | Seed | 0.8 | 0.9413 | 0.1302 |
| C | diabetes | Seed | 0.9 | 0.9790 | 0.1940 |
| C | fico | Architecture | 0.8 | 0.9415 | 0.4827 |
| C | fico | Architecture | 0.9 | 0.9788 | 0.6997 |
| C | fico | Bootstrap | 0.8 | 0.9200 | 1.0593 |
| C | fico | Bootstrap | 0.9 | 0.9684 | 1.4839 |
| C | fico | Seed | 0.8 | 0.9395 | 0.5473 |
| C | fico | Seed | 0.9 | 0.9769 | 0.8011 |
| D | diabetes | Architecture | 0.8 | 0.9438 | 0.1478 |
| D | diabetes | Architecture | 0.9 | 0.9805 | 0.2267 |
| D | diabetes | Bootstrap | 0.8 | 0.9181 | 0.3952 |
| D | diabetes | Bootstrap | 0.9 | 0.9718 | 0.5379 |
| D | diabetes | Seed | 0.8 | 0.9457 | 0.1159 |
| D | diabetes | Seed | 0.9 | 0.9806 | 0.1718 |
| D | fico | Architecture | 0.8 | 0.9443 | 0.4564 |
| D | fico | Architecture | 0.9 | 0.9816 | 0.6545 |
| D | fico | Bootstrap | 0.8 | 0.9227 | 1.0721 |
| D | fico | Bootstrap | 0.9 | 0.9701 | 1.4958 |
| D | fico | Seed | 0.8 | 0.9453 | 0.5159 |
| D | fico | Seed | 0.9 | 0.9829 | 0.7289 |

### Diversity diagnostics

| Protocol | Scenario | Location | Pairwise disagreement | Mean probability SD |
|---|---|---|---:|---:|
| A | Architecture | 0.8 | 0.1311 | 0.1677 |
| A | Architecture | 0.9 | 0.0469 | 0.1384 |
| A | Architecture | heldout | 0.1836 | 0.1519 |
| A | Bootstrap | 0.8 | 0.1325 | 0.1472 |
| A | Bootstrap | 0.9 | 0.0440 | 0.1297 |
| A | Bootstrap | heldout | 0.1867 | 0.1411 |
| A | Seed | 0.8 | 0.1300 | 0.1550 |
| A | Seed | 0.9 | 0.0459 | 0.1312 |
| A | Seed | heldout | 0.1617 | 0.1309 |
| B | Architecture | 0.8 | 0.0797 | 0.0724 |
| B | Architecture | 0.9 | 0.0000 | 0.0607 |
| B | Architecture | heldout | 0.0585 | 0.0441 |
| B | Bootstrap | 0.8 | 0.0884 | 0.0925 |
| B | Bootstrap | 0.9 | 0.0000 | 0.0777 |
| B | Bootstrap | heldout | 0.1103 | 0.0728 |
| B | Seed | 0.8 | 0.0761 | 0.0607 |
| B | Seed | 0.9 | 0.0000 | 0.0551 |
| B | Seed | heldout | 0.0477 | 0.0342 |
| C | Architecture | 0.8 | 0.0769 | 0.0653 |
| C | Architecture | 0.9 | 0.0000 | 0.0562 |
| C | Architecture | heldout | 0.0570 | 0.0429 |
| C | Bootstrap | 0.8 | 0.0904 | 0.0947 |
| C | Bootstrap | 0.9 | 0.0000 | 0.0786 |
| C | Bootstrap | heldout | 0.1083 | 0.0718 |
| C | Seed | 0.8 | 0.0754 | 0.0604 |
| C | Seed | 0.9 | 0.0000 | 0.0547 |
| C | Seed | heldout | 0.0479 | 0.0342 |
| D | Architecture | 0.8 | 0.0752 | 0.0519 |
| D | Architecture | 0.9 | 0.0000 | 0.0473 |
| D | Architecture | heldout | 0.0578 | 0.0375 |
| D | Bootstrap | 0.8 | 0.0880 | 0.0915 |
| D | Bootstrap | 0.9 | 0.0000 | 0.0771 |
| D | Bootstrap | heldout | 0.1126 | 0.0730 |
| D | Seed | 0.8 | 0.0735 | 0.0484 |
| D | Seed | 0.9 | 0.0000 | 0.0450 |
| D | Seed | heldout | 0.0416 | 0.0272 |
D Bootstrap unique-row fraction mean 0.6315, range 0.5844–0.6773. Member-order slope mean -0.000001, range -0.000087–0.000102 per member.

A mean unique training rows decline from 676.0 at member 0 to 45.2 at member 49.
Architecture, 0.9: A disagreement 0.0469, B 0.0000, C 0.0000. The A > B/C ordering is supported. The protocol contrasts change multiple training factors and cannot isolate causation.
Architecture, heldout: A disagreement 0.1836, B 0.0585, C 0.0570. The A > B/C ordering is supported. The protocol contrasts change multiple training factors and cannot isolate causation.
Bootstrap, 0.9: A disagreement 0.0440, B 0.0000, C 0.0000. The A > B/C ordering is supported. The protocol contrasts change multiple training factors and cannot isolate causation.
Bootstrap, heldout: A disagreement 0.1867, B 0.1103, C 0.1083. The A > B/C ordering is supported. The protocol contrasts change multiple training factors and cannot isolate causation.
Seed, 0.9: A disagreement 0.0459, B 0.0000, C 0.0000. The A > B/C ordering is supported. The protocol contrasts change multiple training factors and cannot isolate causation.
Seed, heldout: A disagreement 0.1617, B 0.0477, C 0.0479. The A > B/C ordering is supported. The protocol contrasts change multiple training factors and cannot isolate causation.

### Definitions and limitations

At delta 0.9, B/C/D require all 32 E1 votes to agree. Their E1 hard-label disagreement at accepted points is therefore zero by construction. A admits one dissenting vote. Accepted-point hard disagreement alone cannot establish the cumulative-bootstrap mechanism. Held-out disagreement and probability standard deviations are also reported.

Per-CFE validity uses all 30 evaluation models. Coverage is the fraction with validity at least delta. For A/B, distinct accepted points are re-evaluated on the stored evaluation pool and retained once per distinct point within their query. Candidate means weight these distinct points equally; bootstrap clusters retain every point belonging to the same original query. The operational end-to-end measure retains each released query/evaluation attempt and uses its base point on post-hoc failure. Query failure tables report both any and all failures because A/B can return different points for the same query. A/B have no single fixed deployed CFE, so their query means describe their mixture of generated points.

Cluster bootstrap uses 2,000 draws with seed 20261122, sampling original dataset row IDs. All appearances of a row across folds and seeds stay together. Across-seed SD is also reported. Model-pool dependence across different queries is not covered by this bootstrap. Wilson intervals on pooled evaluation votes are descriptive binomial intervals; cluster intervals accompany them and account for repeated queries.

First-versus-later passing candidate analysis is unavailable. The unchanged GS entry point returns the nearest passing point in its successful shell and does not expose the complete candidate trace. E2 never influences selection. E2 is disjoint and freshly sampled at pool construction, but each candidate uses the same E2 within a setting.

D Bootstrap row fractions, member-order slopes, all metric denominators and query-level records are supplied in the CSVs. D uses five seeds while A/B/C diagnostics use their three existing seeds. Comparisons of means may reflect that difference. Stage 1.5 uses the existing environment and vendor commit; Stage 1 caches are read-only inputs.

### Rerun

Activate betarce, then run `make stage1p5`. On Windows use `& "C:/Users/admin/miniconda3/envs/betarce/python.exe" work/src/run_stage1p5.py` after adding its environment and Library/bin to PATH. Model and query manifests resume by configuration digest. Email drafts are in drafts/email_betarce_authors.md and drafts/email_zhao_authors.md.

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

## Stage 2.5

**Mechanical verdict: NOT RUN — 12-hour gate exceeded.** No G1/G2/G3 verdict is computed because no calibration or evaluation worlds were generated.

`PREREG.md` was frozen before the smoke run with SHA-256 `b77a658a4be3f23faa33d5dd5474a1392ca3a7f7388141f6a86a73b9e841e6ee`. The controlled-drift generator implements F0--F4, fixed independent theta streams, POT squared-W2 measurement, a restricted public sampler API containing M/T1/epsilon_data only, and disjoint M/reference/certification checkpoint checks. Unit tests cover translation transport cost, Gaussian equality and label preservation, static T2/reference isolation, and independent world streams.

The smoke setting used Diabetes/F1/random/tau=0.10, four references and a four-model WassFull ensemble. It measured 4.17 seconds for model work and 3.20 seconds for two queries containing a base and one robust Growing-Spheres search. Extrapolating the preregistered 1,170 worlds, 638 models per world, 30 queries, and 20 robust search settings gives 43.36 hours at six workers: 16.02 model-construction hours and 27.34 search hours. The full run was therefore not started.

The required priority-preserving reduction is documented in `results/stage2p5/STATUS.md`: HELOC, F0--F4, kappas {1,4,16,64}, and seeds 345--347 projects to 10.47 hours. It cannot satisfy the preregistered both-dataset G2 condition and therefore requires a dated PREREG amendment before execution. A cross-dataset one-seed alternative projects to 6.99 hours but has weak replicate-level inference. No Stage 1, 1.5, or 2 artifact was modified.

## Stage 2.5 · Phase B first-look outcome

**Tier 2 for Wine.** WassTrans at the B0-selected κ=16 met both prespecified control-relative margins in all four Wine F1 conditions. The Holm-adjusted first-look p-value was 0.000160 at a Wine scope threshold of 0.00625. The G3 ratios were 1.15 and 1.19 for δ=.8 and .9. HELOC B0 did not identify a primary operating point. A joint two-dataset claim is unavailable. The scheduled first look resolves the Wine claim.

All 150 Wine evaluation worlds passed the guard. Base search succeeded on all 4,500 queries. Each condition had 30 matched fold/seed pairs. Coverage is the fraction of certified CFEs meeting the evaluation validity threshold. End-to-end validity averages correctness over 25 reference retrains for each query, with base fallback. All queries in these arms were certified. Distance is L1 from the base CFE in transformed feature space, averaged within world and then across worlds.

| Condition | δ | Coverage (%) | End-to-end validity (%) | Mean distance to base |
|---|---:|---:|---:|---:|
| Bootstrap control, τ=0 | .8 | 95.89 | 96.17 | .185 |
| Bootstrap control, τ=0 | .9 | 96.11 | 98.50 | .238 |
| F1 boundary-normal, τ=.0335 | .8 | 97.11 | 98.12 | .303 |
| F1 boundary-normal, τ=.0335 | .9 | 98.67 | 99.56 | .371 |
| F1 random, τ=.1669 | .8 | 99.22 | 99.45 | 1.170 |
| F1 random, τ=.1669 | .9 | 100.00 | 100.00 | 1.431 |
| F2 tilted resampling, β=.5 | .8 | 99.44 | 99.39 | 1.033 |
| F2 tilted resampling, β=.5 | .9 | 99.00 | 99.72 | 1.242 |
| F3 Gaussian, ε=.16 | .8 | 99.67 | 99.72 | 1.964 |
| F3 Gaussian, ε=.16 | .9 | 99.78 | 99.92 | 2.383 |

F3 met its registered secondary criterion. F2 is descriptive. Direction and magnitude vary together in the F1 comparison. Distances describe optimizer displacement, with no implication that each feature change is actionable. The primary conclusion concerns fixed absolute counterfactual targets on these Wine splits under simulated drift. Natural temporal drift remains untested.

Reproduce the primary decision from the repository root in the betarce environment with `python -B work/src/wine_b1_decision.py`. The frozen design is in `results/stage2p5/phase_b_A3_draft_v3_1.md`, the HELOC calibration report in `results/stage2p5/phase_b_v3_1/HELOC_B0_review/REPORT.md`, and the Wine evaluation cache in `results/stage2p5/phase_b_v3_1/Wine_B1`.

## Stage 3 · matched Wine F1 comparison with 100 evaluation retrains

All 60 worlds completed (three folds × ten seeds × two directions). The query-level audit reproduced ER, coverage and mean L1 distance-to-base for all 480 world/settings from 14,400 query-setting rows. Four methods used the same 30 queries and 100 evaluation models within each world. Each certified all 30 queries at both thresholds. Each evaluation set contains the 25 B1 references and 75 further retrains. The κ=16 setting was selected during B0. The κ=1 configurations are descriptive boundary choices.

At δ=.9, mean coverage on boundary-normal worlds was 79.33% for Bootstrap, 69.00% for WassFull(1), 69.78% for WassTrans(1) and 99.22% for WassTrans(16). On random worlds the corresponding means were 70.44%, 80.56%, 93.89% and 100%. Increasing the translation budget from κ=1 to 16 increased mean coverage by 29.44 percentage points on boundary-normal worlds (paired 95% interval 26.44 to 32.33) and 6.11 points on random worlds (2.56 to 10.33). Mean L1 distance from the base CFE increased by 0.202 and 0.981 respectively. At δ=.8 the corresponding coverage gains were 25.67 and 8.67 points. The two directions use different τ values. These comparisons apply to the specified Wine splits and simulated shifts.

Intervals use 5,000 paired seed resamples within each fold, with equal world weighting. They describe this follow-up comparison; the registered B1 decision remains based on its original 25 references. Reproduce the cache-only audit and direct κ contrast with `python -B work/src/stage3_wine_contrast.py` in the betarce environment.

### Calibration and runtime on the matched Wine worlds

At δ=.9 on random-direction worlds the mean certified lower bound was .9361 for Bootstrap and .9306 for WassTrans(16). Mean validity on the same future reference ensembles was .8201 and 1.0000 respectively. Thus a larger certificate value did not imply higher cross-shift validity. The lower bound describes votes under the certification sampler; transferring that bound to a future retrain distribution is an empirical question. Each cell contains 900 certified CFEs across 30 worlds.

Mean robust search time at δ=.9 was .2289 seconds per query for WassTrans(16) versus .0889 for Bootstrap on random worlds. On boundary-normal worlds the corresponding means were .1068 and .0886 seconds. Base GS time is reported separately. Per-fit construction times are estimates from checkpoint intervals and include serialization and scheduling. Historical full-run search evaluation counts are unavailable; exact point-by-model search counts were measured in the two-query smoke replay. The pooled ECE-style gap groups by certification votes and averages absolute differences between lower bounds and observed validity, weighted by CFE count. It measures discrepancy from a lower bound, so a positive gap can also reflect conservatism.

Use make stage3 in the prepared betarce environment for the regression, smoke, matched comparisons and figures. To regenerate just the calibration curves and runtime tables from completed caches, run python -B work/src/stage3_wine_figures.py.
