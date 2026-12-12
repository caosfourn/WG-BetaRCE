param([ValidateSet('run','progress')][string]$Mode='run')
$ErrorActionPreference='Stop'
Set-Location -LiteralPath (Split-Path $PSScriptRoot -Parent)
$dir=Join-Path $env:USERPROFILE 'miniconda3\envs\betarce'
$env:Path="$dir;$dir\Library\bin;$dir\Scripts;$env:Path"
$env:OMP_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
$env:OPENBLAS_NUM_THREADS='1'
$out='results\stage3\smoke'
if($Mode -eq 'progress'){
    Get-ChildItem -Path "$out\*\preview.json" | ForEach-Object {
        $loc=$_.Directory.FullName
        $n=@(Get-ChildItem -Path "$loc\eval\*\model.joblib" -ErrorAction SilentlyContinue).Count
        Write-Output "$($_.Directory.Name) new checkpoints $n/75; verified full result: $(Test-Path -LiteralPath "$loc\full.json")"
    }
    return
}
[IO.Directory]::CreateDirectory((Join-Path (Get-Location) $out)) | Out-Null
$lock=[IO.File]::Open((Join-Path (Get-Location) "$out\stage3.lock"),'OpenOrCreate','ReadWrite','None')
try {
    & "$dir\python.exe" -Bu work/src/stage3_smoke.py full
    exit $LASTEXITCODE
} finally { $lock.Dispose() }
