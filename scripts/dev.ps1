# Starts the local server in its own window, then the desktop app.
#   powershell -ExecutionPolicy Bypass -File scripts\dev.ps1
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot

Start-Process -FilePath "$root\server\.venv\Scripts\python.exe" `
  -ArgumentList "-m", "liangjie_server" `
  -WorkingDirectory "$root\server" `
  -WindowStyle Minimized

Push-Location "$root\app"
npm run tauri dev
Pop-Location
