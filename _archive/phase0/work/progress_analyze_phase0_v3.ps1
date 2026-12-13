$root=(Split-Path $PSScriptRoot -Parent);$res="$root\results\stage2p5";$n=(Get-ChildItem "$res\phase0","$res\phase0b_v3" -Recurse -Include analysis_v3.json,analysis_backfill_v3.json -ErrorAction SilentlyContinue|Measure-Object).Count
"analysis_records=$n/85; running=$(Test-Path "$res\analyze_phase0_v3.lock"); aggregate_exists=$(Test-Path "$res\phase0_mapping_family_floor_v3.csv")"
Get-Content "$res\analyze_phase0_v3.log" -Tail 8 -ErrorAction SilentlyContinue
