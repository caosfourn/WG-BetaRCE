# Stage 2.5 preregistration

Date: 2026-11-25. This document is frozen before any Stage 2.5 result is generated.
Any later change belongs only in a dated `AMENDMENTS` section and is flagged in `REPORT.md`.

## Design

The independent replicate is a controlled-drift world: `(dataset, outer fold,
replicate seed, family, direction type, magnitude)`. The only model family is
the D 3x128 ReLU NN. Features are transformed by the D preprocessor with its
scaler fit to the outer-train fold. `T0` starts as that outer-train fold. The
world generator produces `T1 = F(T0; theta0)` and `T2 = F(T1; theta1)`, using
independent RNG streams for theta0 and theta1 from the same family-specific
distribution. M trains on T1. The algorithm sees only M, T1 and
`epsilon_data = W2^2(T0,T1)`; it cannot receive T2, theta1, reference models,
or any object that exposes them. Reference models are 25 independent full
retrainings on T2.

Families are F0 uniform resampling control, F1 translation, F2 tilted
resampling, F3 isotropic Gaussian exact mean-square shift, and F4 label-flip
stress. F1 and F2 directions are random, top principal component, and
boundary-normal. F3 has no direction. F4 is never used for calibration.
Translation records tau squared as an oracle diagnostic. F2 records realised
POT W2 squared. The x-space sampler budget is in squared-W2 units.

Every trained model uses an internal 80/20 T-window training/validation split
with seed 42, 100 epoch limit and patience 5. All model checkpoints, RNG
streams and identifying tuples are disjoint across M, certification models,
and reference models. A world fails its guard if M held-out predicted-positive
fraction is outside [0.05,0.95] or balanced accuracy is at most 0.6. Failures
are counted and retained; a Diabetes arm is stopped if full-outer-train M still
collapses, rather than changing its recipe.

## Hypotheses

H1: Bootstrap certification can under-cover future controlled-drift references
in at least one in-family world condition.

H2: A Wasserstein full-retraining ensemble calibrated on disjoint worlds can
produce realised validity at least as high as its requested delta on same-world
distribution backtests.

H3: The kappa that matches realised output-space width is materially more
stable across rotated calibration/evaluation splits than a kappa chosen from
one base model alone.

H4: Increasing NN fine-tuning steps and learning rate can widen output-space
change toward the reference width, but may reduce held-out accuracy.

## Fixed grids and selection rules

Initial calibration-only candidate magnitudes are F1 tau in
`{0.02,0.05,0.10,0.20,0.40}`, F2 beta in
`{0.10,0.25,0.50,1.00,2.00}`, F3 epsilon in
`{0.0025,0.01,0.04,0.16,0.64}`, and F4 label-flip q in
`{0.05,0.10,0.20}`. A deterministic mapping stage retains the smallest
ordered subset whose observed reference-versus-M hard disagreement covers the
interval closest to 1--10%; its mapping is recorded. The mapping is derived
from calibration worlds only and is frozen before backtesting.

Certification uses alpha 0.95, Jeffreys one-sided beta lower bounds, deltas
0.8 and 0.9, k=32 for delta 0.8 and k=64 for delta 0.9. Wasserstein full
retrain kappas are `{0.25,1,4,16,64,256}`. Bootstrap, Seed and Architecture
use clean D scenarios. The inflate-delta comparator is Bootstrap with deltas
`{0.95,0.99}` and k `{64,100}`. There are 30 D query cohort rows per fold;
there is one base CFE and one robust CFE for each query and setting. FT width
check uses steps `{20,100,500,2000}` and eta `{1e-3,1e-2,1e-1}` with no
certification run.

Rule A selects the smallest kappa whose pooled calibration-world mean V has a
world-cluster bootstrap 90% lower bound at least delta. Rule B selects the
kappa whose median width ratio is nearest one. Calibration/evaluation worlds
are split by outer fold and replicate, rotate across three folds, and are
disjoint. Tests are T-same, T-larger (lower to upper magnitudes), T-family
(F1 to F2 and reverse), and F4 stress, which reports no coverage claim.

## Metrics and inference

For CFE z, realised validity is the mean of 25 reference-model target
indicators. Per world, V is mean validity of certified CFEs, Cov is the
fraction of certified CFEs with validity at least delta, end-to-end validity
uses the base CFE after robust failure, and no-recourse/failure rates are
reported. Width is hard disagreement and probability MAE against M on held-out
rows, with ensemble/reference ratio. Reliability and Brier use individual
reference-model outcomes. Distance-to-base L1 is mean and median conditional
on success. Every aggregate uses at least 2,000 world-cluster bootstrap
resamples and reports its number of worlds.

## Mechanical verdict

G1 holds if, for at least one in-family F1/F2 evaluation condition, Bootstrap
has pooled Cov upper 95% CI below 0.95 or mean V upper 95% CI below delta.

G2 holds if, in T-same evaluation, Rule-A WassFull has mean V lower 95% CI at
least delta minus 0.01 in at least two of F1--F3 on both datasets, and its
median distance-to-base is no larger than the inflate-delta comparator that
reaches the same V.

G3 holds if rotation-specific kappa-hat values remain within a factor of 4.

Verdict is GO only if G1, G2 and G3 hold. It is PIVOT-NEG if G1 fails and
PIVOT-PARTIAL if G1 holds while G2 or G3 fails. The verdict is computed by
code from these rules and begins the Stage 2.5 report.

## AMENDMENTS

### A1 — 2026-11-27

The original monolithic plan is replaced by phased execution because its smoke
projection was 43.36 hours at six workers, above the 12-hour gate. Thresholds
remain unchanged except where this amendment explicitly replaces them. Every
subsequent manifest records this amended document's SHA-256.

Phase 0 maps magnitudes on calibration worlds only using M plus 25 reference
retrainings and no Growing Spheres. It reports mapping and guard pass rates.
Phase A performs only Bootstrap certification on all evaluation worlds from
the retained magnitudes and F0 control, with delta=0.8/k=32 and
delta=0.9/k=64 drawn from a shared clean Bootstrap pool of 100. It stops for
the G1-prime decision. Phase B requires both G1-prime and explicit approval;
it runs WassFull kappa `{1,4,16,64}`, the constant-epsilon comparator, and
inflate-delta comparator on retained F1--F3 worlds. Phase A results never
select Phase B conditions. Seed and Architecture samplers are excluded because
they do not model data shift.

Each phase receives a component projection from measured model-construction
and Growing-Spheres timings. Its gate is 18 hours. If exceeded, reductions are
proposed in this order: 30 to 15 queries per world, drop top-PC direction,
then fewer seeds. Both datasets and F1--F3 are retained unless impossible.

G1 is replaced by G1-prime. For each dataset and delta, let Cov0 and V0 be
the F0-control values. G1-prime holds if at least two in-family F1/F2
evaluation conditions in at least two distinct `(dataset,family)` cells have
a Bootstrap coverage-drop `Cov0-Cov` with world-cluster bootstrap lower 95% CI
above 0.03 after Holm correction over all in-family conditions at family-wise
0.05. The former absolute criterion is secondary only. G1-prime failure gives
PIVOT-NEG and Phase B will not run.

Phase B adds WassFull-const: Rule A selects its absolute epsilon from the
kappa grid times the calibration-world median epsilon_data. Persistent
magnitude F1/F2, with tau1=tau0 exp(N(0,0.25 squared)) clipped to the mapped
grid, is permitted only if the Phase B projection stays inside its gate; the
iid condition remains primary. G3 is reported on the grid and by log-linear
interpolation of V against log kappa, with the interpolated values used for
G3. If over 20% of Diabetes Phase-0 worlds fail the M guard, Diabetes is
replaced by Wine through the vendor wrapper, retaining the both-dataset G2
form and documenting the replacement in REPORT.md.

### A1.6 — 2026-11-27

After the A1 smoke, the execution host repeatedly terminated silent
multi-process Phase-0 launches at its 30-second foreground limit. Calibration
magnitude mapping will therefore use seed 345 across all three folds; Phase A
retains evaluation seeds 345--349. For a Phase-A evaluation fold, its mapping
uses only the other two folds, keeping the mapping world disjoint from that
evaluation world. This changes neither thresholds nor the Phase-A evaluation
set. It is a compute-execution amendment and is recorded in all new manifests.

### A2 — 2026-12-05 — approved Phase A

Written after Phase 0b, its confirmation and the calibration timing profile,
before any Phase A evaluation data exist. Incorporate the full revised
phase_a_design_v3.md, SHA-256 746b88814fdf086b50dead4d91b1c2070193f28e422a8605082486d8fce8afa1.
Its deviation ledger supersedes conflicting A1/A1.2/A1.6 provisions.
Use Wine and HELOC, F1 at tau=0 as the paired distinct-row control
(T2=T1=T0), persistent positive F1 and seed-352 same-magnitude oracle.
Folds overlap calibration; inference is conditional on those splits.
Evaluate seeds 352–361, extend only on INCONCLUSIVE with 362–366,
maximum 45 pairs/condition. Primary coverage drop >0.03, at least 15
defined pairs, 18 contrasts, one Holm rejection in each dataset for G1'.
Separate secondary certification-rate drop family (>0), same pairing and
15-pair threshold. For each family spend one-sided 0.025 at each of the
two looks (total 0.05); use simultaneous upper futility bounds with
0.025/18 per contrast at each look. Report absolute criteria alongside.
Non-rejection is not evidence of adequacy. PIVOT-NEG additionally requires
that in the dataset establishing futility every contrast has total
80%-power MDE strictly below 0.10 coverage units (10 pp), including the
0.03 null margin, using observed paired SD as specified in the design.
Otherwise return INCONCLUSIVE unless G1' passes. After the second look
INCONCLUSIVE is terminal. No automatic Phase B. Record both the approved
design digest and the amended PREREG digest in each new manifest.
