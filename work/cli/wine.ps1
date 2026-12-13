param([ValidateSet('progress','verify','regression','smoke','matched','check','run','report')][string]$Mode='progress')
$ErrorActionPreference='Stop'
$root=Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
Push-Location -LiteralPath $root
try {
    $env:PYTHONDONTWRITEBYTECODE='1'
    $env:OMP_NUM_THREADS=$env:MKL_NUM_THREADS=$env:OPENBLAS_NUM_THREADS='1'
    $dir=Join-Path $env:USERPROFILE 'miniconda3\envs\betarce'
    $env:Path="$dir;$dir\Library\bin;$dir\Scripts;$env:Path"
    $steps=@{
        regression=@('work/tests/test_stage3_metrics.py','work/src/run_stage3.py')
        matched=@('work/src/stage3_matched.py')
        report=@('work/src/stage3_wine_contrast.py','work/src/stage3_wine_figures.py')
        verify=@('work/src/evaluation/verify_wine.py')
    }
    if ($steps.ContainsKey($Mode)) {
        foreach ($step in $steps[$Mode]) {
            & "$dir\python.exe" -Bu $step
            if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        }
    } elseif ($Mode -eq 'smoke') {
        & .\work\stage3_smoke.ps1 -Mode run
        exit $LASTEXITCODE
    } else {
        & .\work\stage3_wine_f1.ps1 -Mode $Mode
        exit $LASTEXITCODE
    }
} finally { Pop-Location }
