$ErrorActionPreference = 'Stop'
$stagePython = (Join-Path $env:USERPROFILE 'miniconda3\envs\betarce\python.exe')
$stageEnvironment = Split-Path -Parent $stagePython
$env:Path = "$stageEnvironment;$stageEnvironment/Library/bin;$stageEnvironment/Scripts;$env:Path"
Set-Location (Split-Path -Parent $PSScriptRoot)
& $stagePython -u work/src/phase0_stage2p5.py --workers 6 *>> results/stage2p5/phase0_task.log
