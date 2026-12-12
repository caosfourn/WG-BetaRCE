param([Parameter(Mandatory=$true)][ValidateSet('main','analysis','extension','progress')][string]$Mode)
$ErrorActionPreference='Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
$py=(Join-Path $env:USERPROFILE 'miniconda3\envs\betarce\python.exe')
$envDir=Split-Path $py -Parent
$env:Path="$envDir;$envDir\Library\bin;$envDir\Scripts;$env:Path"
$env:OMP_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
$env:OPENBLAS_NUM_THREADS='1'
$lock=$null
try {
    if ($Mode -ne 'progress') {
        $lock=[IO.File]::Open((Join-Path (Get-Location) 'results\stage2p5\phase_a_v3.lock'),'OpenOrCreate','ReadWrite','None')
    }
    & $py -u work/src/phase_a_v3.py $Mode
    exit $LASTEXITCODE
} finally { if($lock){$lock.Dispose()} }
