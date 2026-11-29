# Windows: run eight training runs; MLflow server must already be up.
# NOTE: keep this file ASCII-only for Windows PowerShell 5.1 compatibility.
$ErrorActionPreference = 'Continue'
$env:PYTHONIOENCODING = 'utf-8'
Set-Location (Split-Path -Parent $PSScriptRoot)
$python = Join-Path (Get-Location) '.venv\Scripts\python.exe'
$env:MLFLOW_TRACKING_URI = 'http://127.0.0.1:5000'
New-Item -ItemType Directory -Force -Path 'logs' | Out-Null

$experiments = @(
    @{ name = '01_lr_C0.1';  args = @('src\train.py', '--algorithm', 'lr', '--c', '0.1', '--run-name', 'lr_C0.1') },
    @{ name = '02_lr_C1';    args = @('src\train.py', '--algorithm', 'lr', '--c', '1.0', '--run-name', 'lr_C1') },
    @{ name = '03_lr_C10';   args = @('src\train.py', '--algorithm', 'lr', '--c', '10.0', '--run-name', 'lr_C10') },
    @{ name = '04_lr_bal';   args = @('src\train.py', '--algorithm', 'lr', '--c', '1.0', '--class-weight', 'balanced', '--run-name', 'lr_balanced') },
    @{ name = '05_rf_d5';    args = @('src\train.py', '--algorithm', 'rf', '--trees', '100', '--depth', '5', '--run-name', 'rf_100_d5') },
    @{ name = '06_rf_d10';   args = @('src\train.py', '--algorithm', 'rf', '--trees', '200', '--depth', '10', '--run-name', 'rf_200_d10') },
    @{ name = '07_rf_d0';    args = @('src\train.py', '--algorithm', 'rf', '--trees', '200', '--depth', '0', '--run-name', 'rf_200_unlimited') },
    @{ name = '08_rf_leaf2'; args = @('src\train.py', '--algorithm', 'rf', '--trees', '300', '--depth', '10', '--min-samples-leaf', '2', '--run-name', 'rf_300_leaf2') }
)

foreach ($experiment in $experiments) {
    Write-Host "=== $($experiment.name) ==="
    & $python @($experiment.args) 2>&1 | Tee-Object -FilePath "logs\$($experiment.name).txt"
}
