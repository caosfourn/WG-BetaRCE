$root=(Split-Path $PSScriptRoot -Parent);Start-Process powershell.exe -ArgumentList @('-NoProfile','-ExecutionPolicy','Bypass','-File',"$root\work\run_backfill_v3.ps1") -WindowStyle Hidden
