# ClaimDesk start script: backend + customer app + ops app, one command.
# Installs app dependencies automatically on first run.

param(
    [switch]$BackendOnly
)

$root = $PSScriptRoot
$backendPython = Join-Path $root "backend\.venv\Scripts\python.exe"
if (-not (Test-Path $backendPython)) { $backendPython = "python" }

Write-Host "== ClaimDesk ==" -ForegroundColor Cyan

Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root\backend'; & '$backendPython' -m uvicorn main:app --port 8000"
Write-Host "  backend  -> http://localhost:8000  (started)" -ForegroundColor Green

if (-not $BackendOnly) {
    foreach ($app in @("customer-app", "ops-app")) {
        if (Test-Path "$root\$app\package.json") {
            if (-not (Test-Path "$root\$app\node_modules")) {
                Write-Host "  $app : installing dependencies (first run only)…" -ForegroundColor Yellow
                Push-Location "$root\$app"
                npm install --no-fund --no-audit | Out-Null
                Pop-Location
            }
            Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root\$app'; npm run dev"
            Write-Host "  $app -> http://localhost:$(if ($app -eq 'customer-app') {3000} else {3001})  (started)" -ForegroundColor Green
        } else {
            Write-Host "  $app -> not built yet (skipped)" -ForegroundColor DarkGray
        }
    }
}

Write-Host ""
Write-Host "Logins: customer@suredrive.in / customer123   |   ops@suredrive.in / ops123"
Write-Host "Stop everything with:  .\stop.ps1"
