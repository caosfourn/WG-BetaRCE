param([ValidateSet('start','worker','progress','check')][string]$Mode='progress')
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
Set-Location -LiteralPath $root
$py=Join-Path $env:USERPROFILE 'miniconda3\envs\betarce\python.exe'
$envDir=Split-Path $py -Parent
$env:Path="$envDir;$envDir\Library\bin;$envDir\Scripts;$env:Path"
$env:OMP_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
$env:OPENBLAS_NUM_THREADS='1'
$out=Join-Path $root 'results\stage2p5\phase_b_v3_1'
if ($Mode -eq 'start') {
    [IO.Directory]::CreateDirectory($out) | Out-Null
    $stamp='wine_b1_'+[Guid]::NewGuid().ToString('N')
    $job=Start-Process powershell -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`" worker" -WindowStyle Hidden -PassThru -RedirectStandardOutput "$out\$stamp.log" -RedirectStandardError "$out\$stamp.err"
    Write-Output "Wine B1 worker PID $($job.Id). Logs: $out\$stamp.log and $out\$stamp.err"
    return
}
$lock=$null
try {
    if ($Mode -eq 'worker') {
        $lock=[IO.File]::Open("$out\wine_b1.lock",'OpenOrCreate','ReadWrite','None')
        & $py -Bu work/src/phase_b_w1.py run
    } else {
        & $py -Bu work/src/phase_b_w1.py $Mode
    }
    exit $LASTEXITCODE
} finally { if ($lock) { $lock.Dispose() } }
