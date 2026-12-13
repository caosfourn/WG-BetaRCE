$ErrorActionPreference='Stop'
$root=(Split-Path $PSScriptRoot -Parent)
$hash='edc1ae9a1703ff665095ae85824ef99314d4acf0ba5b1ac7b3b5377c0696e860'
$log=Join-Path $root 'results\stage2p5\complete_phase0_corrected.log'
$lock=Join-Path $root 'results\stage2p5\complete_phase0_corrected.lock'
$py=(Join-Path $env:USERPROFILE 'miniconda3\envs\betarce\python.exe')
if (Test-Path $lock) { throw "Existing lock: $lock" }
New-Item -ItemType File -Path $lock | Out-Null
try {
  $envDir=Split-Path -Parent $py
  $env:Path="$envDir;$envDir\Library\bin;$envDir\Scripts;$env:Path"
  Set-Location $root
  # One cached world per Python process: resumable and each compute slice is bounded.
  while ($true) {
    $before=(Get-ChildItem "results\stage2p5\phase0\$hash" -Recurse -Filter frame_metrics_corrected.json | Measure-Object).Count
    & $py -u work\src\correct_phase0_frames.py --limit 1 --config-hash $hash *>> $log
    if ($LASTEXITCODE -ne 0) { throw "Corrected-frame slice failed" }
    $after=(Get-ChildItem "results\stage2p5\phase0\$hash" -Recurse -Filter frame_metrics_corrected.json | Measure-Object).Count
    if ($after -le $before) { break }
  }
  while ($true) {
    $before=(Get-ChildItem "results\stage2p5\phase0\$hash" -Recurse -Filter guard_metrics_corrected.json | Measure-Object).Count
    & $py -u work\src\correct_guard_only.py --limit 1 --config-hash $hash *>> $log
    if ($LASTEXITCODE -ne 0) { throw "Corrected guard-only slice failed" }
    $after=(Get-ChildItem "results\stage2p5\phase0\$hash" -Recurse -Filter guard_metrics_corrected.json | Measure-Object).Count
    if ($after -le $before) { break }
  }
  # Use complete Diabetes + existing Wine/HELOC cache.  Excludes the partial c8 cache.
  & $py -u work\src\analyze_corrected_phase0.py --root $root --tag full_corrected --config-hash $hash --config-dataset "$hash`:diabetes" --config-hash dfdae31512c9ddbdef872e21d36b5d9bb7b173e9ac1407d332aa2def4d1dcaf1 --config-dataset 'dfdae31512c9ddbdef872e21d36b5d9bb7b173e9ac1407d332aa2def4d1dcaf1:wine_quality' --config-dataset 'dfdae31512c9ddbdef872e21d36b5d9bb7b173e9ac1407d332aa2def4d1dcaf1:fico' *>> $log
  if ($LASTEXITCODE -ne 0) { throw "Final corrected aggregation failed" }
} finally { Remove-Item -LiteralPath $lock -ErrorAction SilentlyContinue }
