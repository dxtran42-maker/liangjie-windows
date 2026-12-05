# Runs every automated test.
#   powershell -ExecutionPolicy Bypass -File scripts\test.ps1
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot

Push-Location "$root\server"; .\.venv\Scripts\python.exe -m pytest -q; Pop-Location
Push-Location "$root\app"; npm run typecheck; npm test; Pop-Location
