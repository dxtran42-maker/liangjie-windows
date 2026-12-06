# Builds the Windows installer: LiangJie_<version>_x64-setup.exe
#
#   powershell -ExecutionPolicy Bypass -File scripts\build-installer.ps1
#
# 1. Packages the Python server into server\dist\liangjie-server\ (PyInstaller).
# 2. Builds the desktop app in release mode with the server bundled inside.
# The installer lands in app\src-tauri\target\release\bundle\nsis\.
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot

Write-Host "1/2  Packaging the server..." -ForegroundColor Cyan
Push-Location "$root\server"
& .\.venv\Scripts\python.exe -m pip install --quiet "pyinstaller>=6.10,<7"
Push-Location packaging
& ..\.venv\Scripts\pyinstaller.exe liangjie-server.spec --noconfirm --distpath ..\dist --workpath ..\build
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed" }
Pop-Location
Pop-Location

Write-Host "2/2  Building the app and installer (several minutes the first time)..." -ForegroundColor Cyan
Push-Location "$root\app"
npm run tauri build -- --config src-tauri/tauri.release.conf.json
if ($LASTEXITCODE -ne 0) { throw "Tauri build failed" }
Pop-Location

$installer = Get-ChildItem "$root\app\src-tauri\target\release\bundle\nsis\*-setup.exe" | Select-Object -First 1
Write-Host "Done: $($installer.FullName)" -ForegroundColor Green
