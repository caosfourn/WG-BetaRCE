$ErrorActionPreference='Stop'
$root=(Split-Path $PSScriptRoot -Parent)
$lock=Join-Path $root 'results\stage2p5\complete_phase0_corrected.lock'
if (Test-Path $lock) { throw "Already running: $lock. Use progress_complete_phase0_corrected.ps1." }
Start-Process -FilePath 'powershell.exe' -ArgumentList @('-NoProfile','-ExecutionPolicy','Bypass','-File',"$root\work\complete_phase0_corrected_worker.ps1") -WindowStyle Hidden
Write-Host 'Started cache-only corrected Phase 0 completion in the background.'
Write-Host 'Progress: powershell -ExecutionPolicy Bypass -File .\work\progress_complete_phase0_corrected.ps1'
