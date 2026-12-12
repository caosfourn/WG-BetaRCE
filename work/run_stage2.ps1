param([string]$Python = (Join-Path $env:USERPROFILE 'miniconda3\envs\betarce\python.exe'))
$ErrorActionPreference = 'Stop'
$environmentDirectory = Split-Path -Parent $Python
$env:Path = "$environmentDirectory;$environmentDirectory/Library/bin;$environmentDirectory/Scripts;$env:Path"
Push-Location (Split-Path -Parent $PSScriptRoot)
try {
    & $Python work/src/run_stage2.py
    if ($LASTEXITCODE -ne 0) { throw "Stage 2 failed with exit code $LASTEXITCODE" }
} finally {
    Pop-Location
}
