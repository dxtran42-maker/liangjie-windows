# The LiangJie cloud server

The phone app and the Windows app share one account through a small cloud
server. It runs the same code as the server on your PC, in **cloud mode**:

| | PC server | Cloud server |
| --- | --- | --- |
| Database | SQLite in `%LOCALAPPDATA%\LiangJie` | Postgres on Neon (free) |
| Sign-in key | `signing.key` in the data folder | `LIANGJIE_JWT_SECRET`, made by Render |
| Gemini key | Windows Credential Manager, set in Settings | `LIANGJIE_GEMINI_API_KEY` in Render, read-only |
| New accounts | Any time | Once, with your setup code |
| Wrong passwords | Sign-in pauses 15 minutes after 5 in a row | The same |
| Daily AI requests | Your limit in Settings | Your limit, never above 150 |
| Backups | Daily copy in the data folder | Your PC's synced copy (and its daily backups); **Download my data** on the phone |

It costs nothing. Neither Render nor Neon has a card on file, so reaching a
free limit pauses the service until next month; it never charges you. The
free server sleeps after 15 minutes without use and takes about a minute to
wake; the phone app opens from its own cache meanwhile.

## One-time setup (about 20 minutes)

You enter every secret yourself in the Render and Neon dashboards. Never paste
them into a chat.

### 1. Database on Neon

1. Go to [neon.com](https://neon.com) and choose **Sign up > Continue with
   GitHub**. Stay on the **Free** plan; do not add a card.
2. Create a project named `liangjie`, Postgres 16 or newer. For the region
   pick **AWS Asia Pacific 1 (Singapore)**, the closest to Adelaide; it
   matches Render's `singapore` region in `render.yaml`, so the server and
   database sit side by side.
3. On the project dashboard choose **Connect**, turn **Connection pooling
   off**, and copy the connection string. It starts with `postgresql://` and
   ends with `?sslmode=require`. Keep the tab open for step 2.

### 2. Server on Render

1. Go to [render.com](https://render.com) and sign up with **GitHub**. Do not
   add a card.
2. Allow Render to see the `liangjie-windows` repository when GitHub asks.
3. Choose **New > Blueprint**, pick the repository, and Render reads
   `render.yaml`, which puts the server in **Singapore**. (A Render region
   cannot be changed later; to use another one, change `region:` in that
   file first and pick the matching Neon region.)
4. Render asks for three values:
   - `LIANGJIE_DATABASE_URL`: the Neon connection string from step 1.
   - `LIANGJIE_SETUP_CODE`: a passphrase you make up, at least four words.
     You type it once in the Windows app when you turn on Cloud sync.
   - `LIANGJIE_GEMINI_API_KEY`: your Gemini key from Google AI Studio.
5. Choose **Apply**. The first build takes a few minutes. When it is live,
   open `https://<your-service>.onrender.com/v1/health`; it should show
   `"mode":"cloud"` and `"database":"ok"`.

Render redeploys by itself after each change to `main` once the tests pass.

### 3. Connect the PC

In the Windows app open **Settings > Cloud sync**, enter the Render address
(for example `liangjie-xxxx.onrender.com`), this PC's password, and the setup
code. The first time, this creates your account on the cloud server with the
same username and password, then uploads your progress. After that the PC
syncs by itself about 20 seconds after each change, every 5 minutes while
LiangJie is open, and when you press **Sync now**.

### 4. Put LiangJie on your iPhone

1. Open **Safari** (not a Private tab) and go to your Render address, for
   example `https://liangjie-xxxx.onrender.com`. If the server was asleep,
   the first load takes about a minute.
2. Tap the **Share** button (the square with an arrow), scroll down and tap
   **Add to Home Screen**. Leave **Open as Web App** switched on, keep the
   name **LiangJie** and tap **Add**.
3. Open LiangJie from its **Home Screen icon** and sign in there with your
   usual username and password. The Home Screen app keeps its own sign-in,
   separate from Safari, so signing in inside Safari does not carry over.
4. The first time you use the tone lab or Talk with Lín lǎoshī, tap
   **Allow** when iPhone asks for the microphone. If you tapped Don't Allow,
   remove the app and add it again.

Always open LiangJie from the Home Screen icon: iPhone keeps an installed
app's offline copy, but may clear a plain Safari tab's after a week without
use. To sign out or remove it, use **More > Settings > Sign out**, or press
and hold the icon and tap **Remove App**.

(On Android, use Chrome: menu > **Install app**.)

The app keeps the next three days of flashcards on the phone. Reviews you do
with no signal are kept on the phone and sent as soon as it is back online;
the screens you opened recently also work offline. Talk with Lín lǎoshī, AI
stories and the dictionary search need a connection.

The sign-in on the phone lives in a secure cookie that page scripts cannot
read, and the server only accepts it from the app's own pages.

## How sync merges two devices

Each device keeps a full copy and works offline. When they sync:

- Reviews, practice, test results, chats and AI stories from both devices are
  kept; each has a unique id, so nothing is counted twice.
- A card's schedule is worked out again from all its reviews in time order, so
  every device ends up with the same due dates.
- Deleting a card removes it everywhere; adding it again later brings it back.
- Settings: the newest change wins, field by field. Weekly checklist and
  note: the newest change wins. A day's session keeps the furthest progress
  from either device.

The server tests check this with two simulated devices making random changes
and syncing in random order; every run must end with identical data.

## If the cloud copy is lost

Your PC holds a full copy of everything, including what you did on the phone,
and backs it up daily. To rebuild the cloud copy, create a new empty Neon
database, put its address in Render (`LIANGJIE_DATABASE_URL`), and connect
the PC again in **Settings > Cloud sync** with your setup code: the PC sends
everything it has. Neon also keeps 6 hours of history for quick undo.

(There is no backup to GitHub on purpose: this repository is public, so even
an encrypted copy of your progress would be downloadable by anyone.)

## Changing a secret later

Render dashboard > the `liangjie` service > **Environment**. Changing
`LIANGJIE_JWT_SECRET` signs every device out. The setup code only matters
until your account exists on the cloud server.

## Running cloud mode locally (developers)

```
docker build -f server/Dockerfile -t liangjie-cloud .
docker run -p 10000:10000 -e LIANGJIE_DATABASE_URL=postgres://... \
  -e LIANGJIE_JWT_SECRET=$(python -c "import secrets; print(secrets.token_urlsafe(40))") \
  -e LIANGJIE_SETUP_CODE=dev liangjie-cloud
```

To run the server tests on Postgres as well as SQLite, set
`LIANGJIE_TEST_POSTGRES=postgresql://user:pass@localhost/postgres` before
`pytest`.
