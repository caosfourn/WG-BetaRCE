$root=(Split-Path $PSScriptRoot -Parent);Start-Process powershell.exe -ArgumentList @('-NoProfile','-ExecutionPolicy','Bypass','-File',"$root\work\run_phase0b_v3.ps1") -WindowStyle Hidden
