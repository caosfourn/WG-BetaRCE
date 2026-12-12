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