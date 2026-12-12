# Phase 0 corrected-frame cache-only aggregation

This report is derived solely from cached models and corrected sidecars; no training or Phase A work ran.

- Corrected worlds aggregated: 324.
- Worlds with reference-model metrics: 282.
- Diabetes corrected guard failure rate: 23.148%.
- Mechanical dataset branch: **Wine + HELOC**.

## Retention implementation

A magnitude is eligible when its median fold-level excess hard disagreement is in [1, 10] percentage points above the same-dataset/fold F0 floor. When more than three eligible magnitudes occur for a dataset/family/direction, this cache-only script retains the three smallest magnitudes and records `retention_rank`. This tie-break was not in the original preregistration and must remain a draft A2 decision, not a preregistered result.

## Output files

- `phase0_worlds_full_corrected.csv`: one T1-frame row per world, including old and corrected guards and excess metrics.
- `phase0_f0_floor_full_corrected.csv`: F0 floor by dataset/fold.
- `phase0_mapping_full_corrected.csv`: mapping and retention flags for reference-eligible worlds.
- `phase0_guard_failures_full_corrected.csv`: guard failures by dataset/family/direction/magnitude/fold.
