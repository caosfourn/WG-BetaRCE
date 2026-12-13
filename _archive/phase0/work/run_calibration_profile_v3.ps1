$ErrorActionPreference='Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
$py=(Join-Path $env:USERPROFILE 'miniconda3\envs\betarce\python.exe')
$envDir=Split-Path $py -Parent
$env:Path="$envDir;$envDir\Library\bin;$envDir\Scripts;$env:Path"
$handle=[IO.File]::Open((Join-Path (Get-Location) 'results/stage2p5/calibration_profile_v3.lock'),'OpenOrCreate','ReadWrite','None')
try {
    & $py -u work/src/profile_calibration_v3.py
    exit $LASTEXITCODE
} finally { $handle.Dispose() }
