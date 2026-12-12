# Draft Amendment A2 — corrected Phase 0 diagnosis

**Draft only; do not apply to `PREREG.md`.** Written after Phase 0 results were
seen and before any Phase A data exist.

## Evidence motivating the amendment

The corrected guard selects Wine + HELOC/FICO (Diabetes corrected failure rate
25/108 = 23.15%). F0/F2 are chained re-samples, so their F0 floor includes two
generations of sampling noise. F1/F3 have no re-sampling and therefore need an
initialization-only F0-same floor. Until F0-same has been trained, F1/F3 mapping
is provisional. The cache contains 17—not the anticipated 15—corrected-pass
worlds without references (F1: 16 at magnitudes 0.2/0.4; F3: 1 at 0.64).

The primary transition regime remains **the same grid magnitude for both
T0→T1 and T1→T2**; theta0/theta1 directions use independent RNG streams. Under
this regime, `epsilon_data` is the observed history scale and WassFull uses
`kappa * epsilon_data`; WassFull-const uses a calibration-selected absolute
epsilon, independent of each world's history. G2 evaluates the selected
history-scaled sampler against the constant-epsilon comparator under that same
transition regime.

## Option 1 — retain the chain

Keep cumulative T0→T1→T2 windows. Use family-specific floors: F1/F3 use
F0-same initialization-only floors; F2 uses the current chained F0 floor.
Extend F3 epsilon to `{2.5, 10, 40}`. If F3 retains no magnitude after this
extension, G2 is reworded to require the target on both F1 and F2 for both
Wine and HELOC; this removes the former F3 slack. All other G2 thresholds stay
unchanged. Corrected T1-frame guard and T1-frame query cohorts replace their
old-frame versions. Cov0−Cov is paired within (fold, seed) before bootstrap.

Estimated added Phase 0 cost for Wine + HELOC, using measured 4.7 s/model
(Wine) and 1.1 s/model (HELOC), 25 references plus M per new world, six workers:
the 18 extended-F3 worlds cost about 0.75 h; F0-same for the six dataset/fold
cells costs about 0.02 h. Backfilling the 13 selected-pair missing-reference
worlds costs about 0.03 h. These are model-only lower-bound estimates and
exclude filesystem/validation overhead.

## Option 2 — fresh-sample worlds

Replace the chain: each window is an independent with-replacement resample of
the cumulatively shifted base T0 rows; shift is applied to T0 rows, not to a
previous re-sample. Thus all families share one sampling-noise mechanism and
the F0 floor applies to F1/F2/F3. Retain the same-magnitude-per-transition
primary regime, T1-frame guard/query cohort, Wine + HELOC dataset outcome, and
paired Cov0−Cov analysis. G2 and the epsilon-constant comparator retain the
same reading as above, but their calibration worlds use the fresh-sample
generator. This requires a full Phase 0 rerun.

For the existing Wine+HELOC Phase 0 design (216 worlds), the measured model-only
estimate is about 0.75 h at six workers (M + 25 references/world); this is a
lower bound and excludes world construction/transport overhead.

Neither option authorizes Phase A. A chosen option must be appended as a dated
amendment, hashed, and used for a new manifest before any Phase A execution.
