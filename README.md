# LiangJie for Windows

A personal Mandarin tutor for Windows that runs a five-level HSK 3.0 study plan:
a daily timed session, spaced-repetition flashcards, tones, stroke order,
handwriting, reading and self-tests. Personal use only.

- **app/**: the desktop app (Tauri 2 + React + TypeScript)
- **server/**: the local API server (Python FastAPI + SQLite)
- **scripts/**: one-click setup, run and test scripts for Windows

Status: **W0 Foundations**. The window, sidebar, design tokens, a Today screen
layout preview, the central API client and a server health check are in place.
Learning features arrive milestone by milestone (W1 to W6).

## One-time setup (Windows 10 or 11)

Install these once, accepting the defaults:

1. **Python 3.12 or newer** from <https://www.python.org/downloads/windows/>.
   Tick "Add python.exe to PATH" in the installer.
2. **Node.js 22 LTS** from <https://nodejs.org/>.
3. **Rust** from <https://rustup.rs/> (choose the default "MSVC" option; it
   offers to install the Visual Studio C++ Build Tools, say yes).
4. **WebView2** is already part of Windows 11. On Windows 10, install the
   Evergreen runtime from Microsoft if the app window stays blank.

Then open PowerShell in this folder and run:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
```

## Run the app

```powershell
powershell -ExecutionPolicy Bypass -File scripts\dev.ps1
```

This starts the server in a minimised window and opens LiangJie. The first
start compiles the desktop shell and takes several minutes; later starts are
quick. The banner at the top turns green when the app can reach the server.

Your data lives in `%LOCALAPPDATA%\LiangJie\liangjie.db`.

## Run the tests

```powershell
powershell -ExecutionPolicy Bypass -File scripts\test.ps1
```

## Coding rules (from the LiangJie spec)

1. **Centralised networking:** every server call goes through
   `app/src/api/client.ts`. A test fails if any other file calls `fetch`.
2. **Services and view models:** API calls live in `app/src/services/`, screen
   logic in `app/src/hooks/`, and screens only display.
3. **Locked baselines:** once a verified component (such as the avatar) is
   approved, it is not changed unless explicitly requested.
4. **Resilient fallbacks and defensive parsing:** external dependencies have
   local fallbacks; responses are checked for status (200 to 299) and decoded
   against a schema, with a specific error for each failure.
5. **Clean separation:** the server owns data and scoring; the app owns display.
