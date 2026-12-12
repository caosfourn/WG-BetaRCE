$ErrorActionPreference='Stop'
Set-Location -LiteralPath (Split-Path $PSScriptRoot -Parent)
New-Item -ItemType Directory -Force results/temporal_audit | Out-Null
$lock=[IO.File]::Open((Join-Path (Get-Location) 'results/temporal_audit/audit.lock'),'OpenOrCreate','ReadWrite','None')
try {
    & python -u work/src/audit_lending_temporal.py
    exit $LASTEXITCODE
} finally {$lock.Dispose()}
