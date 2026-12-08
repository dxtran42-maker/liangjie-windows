# LiangJie for Windows

A personal Mandarin tutor for Windows that runs a five-level HSK 3.0 study plan:
a daily timed session, spaced-repetition flashcards, tones, stroke order,
handwriting, reading and self-tests. Personal use only.

- **app/**: the desktop app (Tauri 2 + React + TypeScript)
- **server/**: the local API server (Python FastAPI + SQLite)
- **scripts/**: one-click setup, run and test scripts for Windows

Status: **complete (W1 to W6)**. W1 covered accounts and content. On first start you create a profile
(username and password); after that the app signs you in, and "Keep me signed
in" skips the password for 30 days at a time. Settings holds your name, level,
course start date, minutes a day, pace, look and tutor size. The server holds
the full HSK 3.0 word list (10,947 words with English glosses) and the Level 1
course from the study plan: 24 weeks, the daily routine, 10 sentence patterns,
3 dialogues, 3 checkpoints and 12 radicals. Today shows your current week, its
grammar and its 24 new words.

W2 adds the core study tools: **Learn** (four new words at a time with audio,
stroke animation and a dictionary of 124,000 entries), **Review** (spaced
repetition flashcards, keys Space and 1 to 4), **Read** (graded texts where
every word is clickable, with pinyin and English toggles), **Write** (watch,
trace or write from memory with the mouse, each stroke checked) and
Lín lǎoshī, the tutor avatar. Audio uses Microsoft's natural online voice and
falls back to the Windows voice offline; for the fallback, add the Chinese
(Simplified) speech pack in Windows Settings > Time & language > Speech.

W3 adds the daily routine: **Start session** on Today runs your level's
blocks (Review, New material, Listening, Speaking, Writing at Level 1) with a
countdown each, the right tool inside each block, and your place saved if you
stop. **Course** shows the five levels and every week's theme, grammar,
checkpoint and how many of its words you have started. **Progress** shows your
streak, minutes, a six-month study calendar, words by level and the weekly
review checklist with notes for your tutor.

W4 adds speaking, tones and grammar: **Pronounce** has a tone listening quiz
(which tones you mix up is tracked), a tone lab that records your voice and
draws its pitch against the tone's shape, and every dialogue to shadow. Learn
gains **Grammar** drills (put the sentence pieces in order) built from the
patterns and dialogues you have reached. Write now counts characters you can
write from memory towards the level's handwriting goal (100 at Level 1).

W5 adds **Tests** and the installer. Each checkpoint week has a test: 20 word
questions, 10 tone questions and 5 sentence questions, plus a speaking part you
mark yourself. You pass with 80% and a pass on the speaking part, and every
result is kept. Your data is backed up automatically once a day (the last 14
copies are kept), and Settings has **Back up now** and a button that opens the
backup folder.

W6 completes the course: all five levels now have their week-by-week calendar,
daily routine, grammar points, checkpoints and weekly checklist from the study
plan (24 weeks at Levels 1 to 3, 48 at Level 4, 72 at Level 5). New words are
spread over each course's teaching weeks, the plan's grammar words and idioms
arrive in the week they are taught, and the reading room has texts up to the
plan's Level 5 samples. The plan has no week calendar for Level 5 courses 7 and
8, so those weeks follow the plan's focus for each course and are the app's own
design. Change level in Settings when you pass a level's final self-test.

The server can also run in **cloud mode** as a free shared copy for the phone
companion app (Postgres on Neon, hosted on Render). See
[docs/cloud.md](docs/cloud.md) for what changes and the one-time setup.

## Install (the easy way)

1. On GitHub, open **Actions > Windows installer > Run workflow**. When it
   finishes (about 15 minutes), download the **LiangJie-installer** artifact
   from the run page and unzip it.
2. Run `LiangJie_x.y.z_x64-setup.exe`. It installs for your Windows user only,
   so no administrator rights are needed. Windows SmartScreen may warn that the
   app is unrecognised because it is not code-signed: click **More info > Run
   anyway**.
3. Start LiangJie from the Start menu. The server starts and stops with the app.

To build the installer on your own PC instead, do the one-time setup below and
run `powershell -ExecutionPolicy Bypass -File scripts\build-installer.ps1`. The
installer appears in `app\src-tauri\target\release\bundle\nsis\`.

## Restore a backup

Backups are in `%LOCALAPPDATA%\LiangJie\backups\`. Close LiangJie, copy the
backup you want over `%LOCALAPPDATA%\LiangJie\liangjie.db`, and start the app
again.

## One-time setup for developers (Windows 10 or 11)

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

Your data lives in `%LOCALAPPDATA%\LiangJie\`: `liangjie.db` holds your profile
and progress, and `signing.key` signs your sign-ins (delete it to sign out
everywhere).

## Course content

The bundled content lives in `server/liangjie_server/content/` and loads into the
database at start-up whenever it changes. Words a tutor has marked as reviewed
keep their checked wording. Sources and licences are in `content/SOURCES.md`.
To rebuild it (developers only):

```powershell
python scripts\build_content.py --hsk hsk30.csv --cedict cedict.json
python scripts\curriculum_source.py
```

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
