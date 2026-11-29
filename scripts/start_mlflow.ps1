# Windows: start local MLflow Tracking Server (terminal A)
# NOTE: keep this file ASCII-only for Windows PowerShell 5.1 compatibility.
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
$python = Join-Path (Get-Location) '.venv\Scripts\python.exe'
if (-not (Test-Path $python)) { throw 'Create .venv and install requirements.txt first' }

New-Item -ItemType Directory -Force -Path 'mlflow-data\artifacts', 'logs', 'screenshots' | Out-Null
$arguments = @(
    '-m', 'mlflow', 'server',
    '--backend-store-uri', 'sqlite:///mlflow-data/mlflow.db',
    '--artifacts-destination', './mlflow-data/artifacts',
    '--serve-artifacts',
    '--host', '127.0.0.1',
    '--port', '5000'
)
$process = Start-Process -FilePath $python -ArgumentList $arguments -PassThru
$process.Id | Out-File -FilePath 'logs\mlflow_server.pid' -Encoding ascii
Write-Host "MLflow PID = $($process.Id)"

for ($i = 1; $i -le 30; $i++) {
    try {
        $response = Invoke-WebRequest -Uri 'http://127.0.0.1:5000/health' -UseBasicParsing -TimeoutSec 2
        if ($response.StatusCode -eq 200) { Write-Host 'MLflow /health = 200'; exit 0 }
    } catch { Start-Sleep -Seconds 1 }
}
throw 'MLflow server did not answer /health within 30 seconds'
