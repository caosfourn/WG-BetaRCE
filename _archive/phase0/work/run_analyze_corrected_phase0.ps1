$ErrorActionPreference = 'Stop'
$root = (Split-Path $PSScriptRoot -Parent)
$python = (Join-Path $env:USERPROFILE 'miniconda3\envs\betarce\python.exe')
if (-not (Test-Path -LiteralPath $python)) { throw "BetaRCE Python not found: $python" }

# Cache-only aggregation: no trainer, no Growing Spheres, no Phase A.
& $python -u "$root\work\src\analyze_corrected_phase0.py" --root $root
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host 'Completed. Read results\stage2p5\phase0_analysis_corrected.md first.'
