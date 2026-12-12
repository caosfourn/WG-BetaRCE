$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root
$python = (Join-Path $env:USERPROFILE 'miniconda3\envs\betarce\python.exe')
$envDir = Split-Path $python -Parent
$env:Path = "$envDir;$envDir\Library\bin;$envDir\Scripts;$env:Path"
$lock = Join-Path $root 'results/stage2p5/confirm_mapping_v3.lock'
$handle = [IO.File]::Open($lock,'OpenOrCreate','ReadWrite','None')
try {
    & $python -u work/src/confirm_mapping_v3.py
    if ($LASTEXITCODE -ne 0) { throw "Confirmation exited with $LASTEXITCODE" }
} finally { $handle.Dispose() }
