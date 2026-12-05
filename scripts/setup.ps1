# One-time setup on Windows. Run from the repository folder:
#   powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot

Write-Host "Setting up the LiangJie server (Python)..."
Push-Location "$root\server"
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
Pop-Location

Write-Host "Setting up the LiangJie app (Node)..."
Push-Location "$root\app"
npm install
Pop-Location

Write-Host "Done. Start everything with: powershell -ExecutionPolicy Bypass -File scripts\dev.ps1"
