$root=(Split-Path $PSScriptRoot -Parent)
Get-ChildItem "$root\results\stage2p5\phase0" -Recurse -Filter complete.json | Measure-Object
Get-ChildItem "$root\results\stage2p5\phase0" -Recurse -Filter guard_metrics_corrected.json | Measure-Object
Get-Content "$root\results\stage2p5\corrected_guard_only.log" -Tail 20 -ErrorAction SilentlyContinue
