$root=(Split-Path $PSScriptRoot -Parent)
$hash='edc1ae9a1703ff665095ae85824ef99314d4acf0ba5b1ac7b3b5377c0696e860'
$base=Join-Path $root "results\stage2p5\phase0\$hash"
$all=(Get-ChildItem $base -Recurse -Filter complete.json | Measure-Object).Count
$frames=(Get-ChildItem $base -Recurse -Filter frame_metrics_corrected.json | Measure-Object).Count
$guards=(Get-ChildItem $base -Recurse -Filter guard_metrics_corrected.json | Measure-Object).Count
$lock=Test-Path (Join-Path $root 'results\stage2p5\complete_phase0_corrected.lock')
"worlds=$all; reference_frames=$frames/184; guard_only=$guards/32; worker_running=$lock"
Get-Content (Join-Path $root 'results\stage2p5\complete_phase0_corrected.log') -Tail 12 -ErrorAction SilentlyContinue
