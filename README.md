# WG-BetaRCE — algorithm source snapshot

This branch contains the research implementation, YAML configurations, tests,
PowerShell launchers, comparison targets, and audit documentation. It has an
independent Git history so that trained checkpoints and local datasets are not
included in pushes.

## Obtain the source

```powershell
git clone --branch algorithm-only --recurse-submodules https://github.com/caosfourn/WG-BetaRCE.git
cd WG-BetaRCE
```

The official repositories are pinned submodules; their code is not modified.
Paper targets are isolated in `targets/` for comparison, not optimization.

## Layout

- `work/src/`: BetaRCE reproduction, clean scenario harness, Wasserstein
  samplers, controlled-drift experiments, evaluation, and temporal-data tooling.
- `work/configs/`: experiment configurations.
- `work/test*.py` and `work/src/test*.py`: validation tests.
- `work/*.ps1`: launchers and progress commands.
- `docs/`: audit and temporal experiment planning.
- `Makefile`: stage entry points.

## Runtime prerequisites and limitations

Use the project's existing `betarce` conda environment. This source snapshot
does not include that environment or claim to be a standalone reproducibility
bundle. Consult `docs/AUDIT.md` and the pinned vendor requirements for dependencies.
Several PowerShell launchers assume Windows and a conda environment below
`$env:USERPROFILE/miniconda3/envs/betarce`; inspect their paths before use.

Datasets, trained models, experiment results, frozen preregistrations/manifests,
and calibration artifacts are intentionally excluded. Historical analysis and
later-stage scripts require those local artifacts and will not run from this
snapshot alone. Do not fabricate replacement manifests or treat missing results
as completed experiments. Make targets may launch substantial training; inspect
the relevant configuration and prerequisites first.

The original full local workspace and its experiment history remain separate
and unchanged. No experiment was run to publish this source snapshot.
