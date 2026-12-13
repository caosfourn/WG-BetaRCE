param([string]$Python = (Join-Path $env:USERPROFILE 'miniconda3\envs\betarce\python.exe'))
$ErrorActionPreference = 'Stop'
$stageDirectory = Split-Path -Parent $Python
$env:Path = "$stageDirectory;$stageDirectory/Library/bin;$stageDirectory/Scripts;$env:Path"
Push-Location (Split-Path -Parent $PSScriptRoot)
try {
    & $Python work/src/run_stage2p5.py
    if ($LASTEXITCODE -ne 0) { throw "Stage 2.5 failed with exit code $LASTEXITCODE" }
} finally { Pop-Location }
