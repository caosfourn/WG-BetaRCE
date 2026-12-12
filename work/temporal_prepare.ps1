param([ValidateSet('prepare','smoke')][string]$Mode='prepare')
$ErrorActionPreference='Stop'
Set-Location -LiteralPath (Split-Path $PSScriptRoot -Parent)
$dir=Join-Path $env:USERPROFILE 'miniconda3\envs\betarce'
$env:Path="$dir;$dir\Library\bin;$dir\Scripts;$env:Path"
$env:OMP_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
$env:OPENBLAS_NUM_THREADS='1'
$lock=[IO.File]::Open((Join-Path (Get-Location) 'results/temporal_audit/prepare.lock'),'OpenOrCreate','ReadWrite','None')
try {
    if($Mode -eq 'prepare'){ & "$dir\python.exe" -Bu work/src/prepare_temporal.py }
    else { & "$dir\python.exe" -Bu work/src/temporal_smoke.py }
    exit $LASTEXITCODE
} finally {$lock.Dispose()}
