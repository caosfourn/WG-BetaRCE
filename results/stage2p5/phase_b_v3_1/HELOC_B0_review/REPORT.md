# HELOC B0 calibration review · 2026-12-06

No primary Rule A operating point qualified for HELOC B1. All 30 planned worlds passed the guard, and base search succeeded on all 900 queries. There are six matched fold/seed blocks. Inference here concerns calibration only.

At δ=.9, WassTrans κ=256 illustrates why pooling hides important differences. Boundary-normal worlds certified 540/540 CFEs. Mean control-minus-shifted coverage was +15.19 percentage points (folds +12.22, −2.22, +35.56), with mean fallback validity .819. Random-direction worlds certified 50/180. Coverage among those certified improved by 11.67 points on average, but yield fell 72.22 points (folds 73.33, 60.00, 83.33), with fallback validity .602. Direction and magnitude differ in this design. These contrasts cannot isolate the causal effect of direction.

WassFull-const, attainable inflate Bootstrap settings, and retrospective WassMargin filtering supplied no qualifying calibration setting at either δ. Larger margin filters left some worlds without certified CFEs (as many as 17/24 for c=4 at δ=.8). Undefined coverage remains missing. Filtering cached points cannot measure the effect of searching for a replacement.

The secondary local-width rule minimizes the median across positive worlds of the absolute difference between ensemble and reference mean hard disagreement on the same base CFEs. Its optima were κ=64 for WassFull and κ=1 for WassTrans at both thresholds, all on grid boundaries. Minimum gaps were 7.02/7.43 and 16.34/16.80 percentage points respectively. They do not qualify primary operating points.

On the single prespecified validation diagnostic world, train-only minus joint shifting changed yield by zero at every setting. Conditional coverage differences ranged from −10.00 to +3.33 points. This single world cannot establish a general validation effect.

## Reproduction and files

Use the betarce environment and the same PATH as the B0 launcher. From the repository root run `python -B work/src/review_heloc_b0.py margin` followed by `python -B work/src/review_heloc_b0.py tables`. Inputs are the frozen B0 cache. The manifest in each source world records training configuration and commit. The analysis uses 50,000 within-fold paired seed resamples, RNG seed 20261205. Direction means receive equal weight after averaging levels within direction. Strict complete-block calibration leaves bounds undefined if the input includes an undefined world endpoint.

* worlds.csv records metrics and denominators per world/setting.
* by_fold_level.csv retains direction, magnitude and fold with defined coverage counts, coverage, yield and fallback validity.
* rules.csv records the paired upper bounds, local gaps and undefined-world counts.
* margin.csv and margin_curve.csv contain the cached-CFE margin diagnostics.
* validation_train_minus_joint.csv gives paired differences on the validation diagnostic world.

The primary HELOC evaluation has no frozen qualifying κ. Wine calibration remains separately gated. No evaluation outcome or cross-dataset verdict follows from this calibration review.
