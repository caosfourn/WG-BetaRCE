param([ValidateSet('run','check','progress')][string]$Mode='progress')
$ErrorActionPreference='Stop'
Set-Location -LiteralPath (Split-Path $PSScriptRoot -Parent)
$dir=Join-Path $env:USERPROFILE 'miniconda3\envs\betarce'
$env:Path="$dir;$dir\Library\bin;$dir\Scripts;$env:Path"
$env:OMP_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
$env:OPENBLAS_NUM_THREADS='1'
$lock=$null
try {
    if($Mode -ne 'progress'){
        $lock=[IO.File]::Open((Join-Path (Get-Location) 'results\stage3\wine_f1.lock'),'OpenOrCreate','ReadWrite','None')
    }
    & "$dir\python.exe" -Bu work/src/stage3_wine_f1.py $Mode
    exit $LASTEXITCODE
} finally { if($lock){$lock.Dispose()} }
