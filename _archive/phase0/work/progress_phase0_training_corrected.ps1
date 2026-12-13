$root=(Split-Path $PSScriptRoot -Parent)
$backfill=(Get-ChildItem "$root\results\stage2p5\phase0" -Recurse -Filter references_backfill_corrected.json -ErrorAction SilentlyContinue|Measure-Object).Count
$same=(Get-ChildItem "$root\results\stage2p5\phase0" -Recurse -Filter f0_same_floor_corrected.json -ErrorAction SilentlyContinue|Measure-Object).Count
"backfill=$backfill/17; f0_same=$same/9; backfill_running=$(Test-Path "$root\results\stage2p5\backfill_missing_references_corrected.lock"); f0_same_running=$(Test-Path "$root\results\stage2p5\f0_same_references_corrected.lock")"
Get-Content "$root\results\stage2p5\backfill_missing_references_corrected.log" -Tail 3 -ErrorAction SilentlyContinue
Get-Content "$root\results\stage2p5\f0_same_references_corrected.log" -Tail 3 -ErrorAction SilentlyContinue
