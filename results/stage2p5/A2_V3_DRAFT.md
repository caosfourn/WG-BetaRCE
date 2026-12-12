# Draft Amendment A2 V3

Draft only; it does not modify PREREG. Written after Phase 0 results and before Phase A data.

It replaces the common floor with family-specific floors: F1/F3 use F0-same and F2 uses chained F0. F2 becomes a covariate-only control and is excluded from G1' and G2. All other model, certifier, alpha, and leak-free role rules remain unchanged.

G1' cells become `(dataset, F1)`. G2 conditions are F1-random, F1-boundary_normal, and F3 only if it retains a magnitude, on Wine and HELOC. At least two retained conditions must pass on both datasets. Cov0 is from F0-same and Cov0-Cov is paired by (fold,seed) before bootstrap.

This replaces the broad grid retention rule with target excess hard-disagreement values {3,6,10} pp, proposed by log-tau interpolation and frozen after Phase 0b; pc1 is dropped. It keeps all other thresholds unchanged.

Primary future magnitudes become persistent: `tau1=tau0*exp(N(0,0.5^2))`, clipped to the mapped range. Same-magnitude worlds remain a one-seed oracle-history subset. Under persistent magnitude, G3 evaluates kappa stability across independently varying future magnitude and WassFull-const remains the global-width comparator. Under same magnitude, G3 is an oracle-history check and the constant comparator tests whether per-world history still improves calibration.

F3 extends epsilon to {2.5,10,40}. If none is retained, F3 is excluded from G2 rather than counted as a pass.

Phase B comparators are WassFull(kappa), WassBoot(kappa) (bootstrap shifted rows then Gaussian shift), WassFull-const, and inflate-delta Bootstrap. Guard and queries use the T1 frame. The fixed dataset rule selected Wine + HELOC.

## Projection

Measured model seconds are Wine 4.7 s and HELOC 1.1 s. For A2's Phase A (F0 plus 2 F1 directions x 3 frozen targets, five seeds, three folds), there are 105 worlds/dataset. Extrapolating 126 models/world (M+25 references+100 Bootstrap pool) gives 3.55 model-hours at six workers; extrapolating 3.205 s per Growing-Spheres query, 30 queries and two delta/k settings gives 1.87 search-hours: about 5.42 h total.

For Phase B, nine 64-member shifted ensembles plus 100 inflate-delta bootstrap models, M and 25 references gives 702 models/world. The model-only projection is about 19.8 h at six workers, above the 18 h gate; search is additional. A1 reductions: 30→15 queries lowers only the 1.87 h search component; dropping pc1 has no effect because V3 already drops it; reducing five to three seeds scales the combined model component to about 11.9 h (plus search), the first reduction likely to clear the gate. These are extrapolations from per-model and single-query smoke measurements.
