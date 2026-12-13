$root=(Split-Path $PSScriptRoot -Parent);Start-Process powershell.exe -ArgumentList @('-NoProfile','-ExecutionPolicy','Bypass','-File',"$root\work\run_analyze_phase0_v3.ps1") -WindowStyle Hidden
Write-Host 'Started cache-only V3 analysis. Use progress_analyze_phase0_v3.ps1.'
