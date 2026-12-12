$root=(Split-Path $PSScriptRoot -Parent);$p=(Get-ChildItem "$root\results\stage2p5\phase0b_v3" -Recurse -Filter complete_v3.json -ErrorAction SilentlyContinue|Measure-Object).Count
"phase0b=$p/72; phase0b_running=$(Test-Path "$root\results\stage2p5\phase0b_v3.lock"); backfill_running=$(Test-Path "$root\results\stage2p5\backfill_v3.lock"); f0same_running=$(Test-Path "$root\results\stage2p5\f0same_v3.lock")"
Get-Content "$root\results\stage2p5\phase0b_v3.log" -Tail 3 -ErrorAction SilentlyContinue
