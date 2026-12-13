$ErrorActionPreference='Stop'
$root=(Split-Path $PSScriptRoot -Parent)
$lock=Join-Path $root 'results\stage2p5\corrected_guard_only.lock'
$log=Join-Path $root 'results\stage2p5\corrected_guard_only.log'
if (Test-Path $lock) { throw "Existing lock: $lock" }
New-Item -ItemType File -Path $lock | Out-Null
try {
  $py=(Join-Path $env:USERPROFILE 'miniconda3\envs\betarce\python.exe'); $envDir=Split-Path -Parent $py
  $env:Path="$envDir;$envDir\Library\bin;$envDir\Scripts;$env:Path"; Set-Location $root
  while ($true) {
    $before=(Get-ChildItem results\stage2p5\phase0 -Recurse -Filter guard_metrics_corrected.json | Measure-Object).Count
    & $py -u work\src\correct_guard_only.py --limit 1 *>> $log
    if ($LASTEXITCODE -ne 0) { throw "Guard-only slice failed" }
    $after=(Get-ChildItem results\stage2p5\phase0 -Recurse -Filter guard_metrics_corrected.json | Measure-Object).Count
    if ($after -le $before) { break }
  }
} finally { Remove-Item -LiteralPath $lock -ErrorAction SilentlyContinue }
