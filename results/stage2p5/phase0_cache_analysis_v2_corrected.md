# Phase 0 cache-only diagnostics (corrected)

## Missing corrected-guard-passing references

There are **17** corrected-guard-passing worlds without 25 reference models.

- F1, magnitude 0.2: 6 worlds.
- F1, magnitude 0.4: 10 worlds.
- F3, magnitude 0.64: 1 worlds.

Excluding them makes mapping conditional on the old guard/reference-training decision. It can bias medians when these worlds have different model width; it is not missing at random.

## Chain provenance

The generator applies resampling to the previous window, not directly to T0: `rows = rng.choice(n, n, replace=True)` in `apply_family` for F0, and the same weighted `rng.choice` for F2. In `World.__init__`, `_t2_x` is formed by `apply_family(family, t1_all, ..., r1)`. Thus F0/F2 chain ancestry can thin distinct T0 support; see `phase0_chain_summary_v2_corrected.csv`.

## Corrected guard/query path

The corrected evaluator builds T1-frame held-out rows with `side_transform(world.xt, world.ytest, family, magnitude, u0, ...)`, then computes `balanced_accuracy_score(y, mp > .5)` and the predicted-positive fraction on those rows. It does not yet change the stored Phase A query generator. Therefore current cached query cohorts are **not demonstrated** to come from T1-frame rows; the needed future generator change is to draw the 30 query indices from this `t1x, t1y` frame before Growing Spheres.

## Magnitudes

`world_jobs` chooses one grid `magnitude` per world; `World.__init__` passes that same scalar to both T0→T1 and T1→T2. Only directions/RNG streams theta0/theta1 are independent. Within-level correlations are undefined whenever either quantity is constant; see `phase0_epsilon_correlation_v2_corrected.csv`.
