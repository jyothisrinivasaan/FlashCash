# One-time setup (Windows). Requires Python 3.11+ and Node 20+.
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot\backend
if (-not (Test-Path .venv)) { python -m venv .venv }
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install torch --index-url https://download.pytorch.org/whl/cpu
.venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
.venv\Scripts\python.exe -m app.ml.forecaster
Set-Location $PSScriptRoot\frontend
npm install
Write-Host "Setup done. Add OPENROUTER_API_KEY to backend\.env, then run .\start.ps1"
