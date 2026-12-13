param([ValidateSet('status','audit','prepare','smoke')][string]$Mode='status')
$ErrorActionPreference='Stop'
Push-Location -LiteralPath (Split-Path (Split-Path $PSScriptRoot -Parent) -Parent)
try {
    $base='results/temporal_audit'
    $pointer="$base/prepared_v1/latest.txt"
    if ($Mode -eq 'status') {
        $audited=(Test-Path "$base/lending_manifest.json") -and (Test-Path "$base/lending_cohorts.csv")
        $prepared=$false
        $runs=0
        if (Test-Path $pointer) {
            $folder=(Get-Content -LiteralPath $pointer -Raw).Trim()
            $prepared=(Test-Path "$folder/done.json") -and (Test-Path "$folder/lending_compact.csv")
            if (Test-Path "$folder/smoke") {
                $runs=@(Get-ChildItem "$folder/smoke/*/result.json" -File).Count
            }
        }
        Write-Output "audit=$audited prepared=$prepared smoke_results=$runs"
        return
    }
    if ($Mode -eq 'audit') {
        & .\work\audit_lending_temporal.ps1
    } else {
        if ($Mode -eq 'smoke' -and !(Test-Path $pointer)) { throw 'Run prepare first.' }
        if ($Mode -eq 'prepare') { New-Item -ItemType Directory -Force $base | Out-Null }
        & .\work\temporal_prepare.ps1 -Mode $Mode
    }
    exit $LASTEXITCODE
} finally { Pop-Location }
