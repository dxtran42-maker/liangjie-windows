import { useEffect, useState, type FormEvent } from "react";
import { IS_WEB } from "../api/config";
import { friendlyMessage } from "../api/errors";
import { useSession, useUser } from "../hooks/useSession";
import { useApi } from "../hooks/useApi";
import { changePassword, type StudySettings } from "../services/authService";
import { createBackup, getBackups, revealInExplorer } from "../services/backupService";
import { connectCloud, disconnectCloud, downloadMyData, getCloudStatus, sinceText, syncNow, type CloudStatus } from "../services/cloudService";
import {
  checkAiKey, downloadProgress, getAiStatus, getFillState, getLocalStatus, openWebPage, pullLocalModel, removeAiKey, saveAiKey, setFill,
  type FillState, type LocalStatus,
} from "../services/aiService";

const LEVEL_NAMES = ["Beginner", "Advanced beginner", "Intermediate", "Advanced intermediate", "Advanced"];

export function SettingsScreen() {
  const user = useUser();
  const { update, signOut } = useSession();
  const [name, setName] = useState(user.display_name);
  const [settings, setSettings] = useState<StudySettings>(user.settings);
  const [saved, setSaved] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setName(user.display_name);
    setSettings(user.settings);
  }, [user]);

  const set = <K extends keyof StudySettings>(key: K, value: StudySettings[K]) =>
    setSettings((current) => ({ ...current, [key]: value }));

  async function save(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setSaved(null);
    try {
      await update({ display_name: name.trim(), settings });
      setSaved("Saved.");
    } catch (caught) {
      setError(friendlyMessage(caught));
    }
  }

  return (
    <section className="settings" aria-labelledby="settings-title">
      <h1 id="settings-title" className="page-title">Settings</h1>

      <form className="panel" onSubmit={save}>
        <h2>Profile and study plan</h2>
        <div className="form-grid">
          <label className="field">
            <span>Your name</span>
            <input value={name} onChange={(e) => setName(e.target.value)} maxLength={80} required />
          </label>
          <label className="field">
            <span>Current level</span>
            <select value={settings.current_level} onChange={(e) => set("current_level", Number(e.target.value))}>
              {LEVEL_NAMES.map((label, i) => (
                <option key={label} value={i + 1}>{`Level ${i + 1}: ${label}`}</option>
              ))}
            </select>
          </label>
          <label className="field">
            <span>Course start date</span>
            <input type="date" value={settings.start_date ?? ""} onChange={(e) => set("start_date", e.target.value || null)} />
            <small>Sets which week of the course you are in.</small>
          </label>
          <label className="field">
            <span>Minutes a day</span>
            <input type="number" min={10} max={240} step={5} value={settings.daily_minutes}
              onChange={(e) => set("daily_minutes", Number(e.target.value))} />
            <small>The plan suggests 45 at Level 1, 60 at Level 2, 75 at Level 3, 90 after.</small>
          </label>
          <fieldset className="field">
            <legend>Course pace</legend>
            <div className="segmented" role="group">
              {([24, 36] as const).map((weeks) => (
                <button key={weeks} type="button" aria-pressed={settings.pace_weeks === weeks} onClick={() => set("pace_weeks", weeks)}>
                  {weeks} weeks
                </button>
              ))}
            </div>
            <small>36 weeks stretches an intensive course from Level 3 on.</small>
          </fieldset>
          <fieldset className="field">
            <legend>Look</legend>
            <div className="segmented" role="group">
              {(["system", "light", "dark"] as const).map((theme) => (
                <button key={theme} type="button" aria-pressed={settings.theme === theme} onClick={() => set("theme", theme)}>
                  {theme === "system" ? "Windows" : theme === "light" ? "Paper" : "Night ink"}
                </button>
              ))}
            </div>
          </fieldset>
          <fieldset className="field">
            <legend>Tutor size</legend>
            <div className="segmented" role="group">
              {(["small", "medium", "large"] as const).map((size) => (
                <button key={size} type="button" aria-pressed={settings.avatar_size === size} onClick={() => set("avatar_size", size)}>
                  {size[0].toUpperCase() + size.slice(1)}
                </button>
              ))}
            </div>
          </fieldset>
          <label className="check">
            <input type="checkbox" checked={settings.show_traditional} onChange={(e) => set("show_traditional", e.target.checked)} />
            Show traditional characters beside simplified
          </label>
        </div>
        {error && <p className="form-error" role="alert">{error}</p>}
        <div className="form-actions">
          <button type="submit" className="start">Save</button>
          {saved && <span className="form-saved" role="status">{saved}</span>}
        </div>
      </form>

      <AiPanel />

      <CloudPanel />

      <PasswordPanel />

      {!IS_WEB && <BackupPanel />}

      <div className="panel">
        <h2>Account</h2>
        <p className="muted">Signed in as <strong>{user.username}</strong>.</p>
        <div className="form-actions">
          <button type="button" className="secondary" onClick={signOut}>Sign out</button>
          {IS_WEB && (
            <button type="button" className="link-button" onClick={() => void downloadMyData().catch((e: unknown) => setError(friendlyMessage(e)))}>
              Download my data
            </button>
          )}
        </div>
      </div>
    </section>
  );
}

/** Cloud sync: shares progress with the phone app through the free cloud server (docs/cloud.md). */
function CloudPanel() {
  const [status, setStatus] = useState<CloudStatus | null>(null);
  const [url, setUrl] = useState("");
  const [password, setPassword] = useState("");
  const [setupCode, setSetupCode] = useState("");
  const [busy, setBusy] = useState<string | null>(null);
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null);

  useEffect(() => {
    let alive = true;
    const load = () => getCloudStatus().then((s) => alive && setStatus(s)).catch(() => undefined);
    load();
    const timer = window.setInterval(load, 30_000);
    return () => {
      alive = false;
      window.clearInterval(timer);
    };
  }, []);

  async function run(label: string, action: () => Promise<CloudStatus | null>, done: (s: CloudStatus | null) => string) {
    setBusy(label);
    setMessage(null);
    try {
      const next = await action();
      if (next) setStatus(next);
      setMessage(next?.last_error ? { ok: false, text: next.last_error } : { ok: true, text: done(next) });
    } catch (caught) {
      setMessage({ ok: false, text: friendlyMessage(caught) });
    } finally {
      setBusy(null);
    }
  }

  function connect(event: FormEvent) {
    event.preventDefault();
    void run("connect", () => connectCloud(url, password, setupCode), () => "Connected. Your progress is in the cloud now.").then(() => {
      setPassword("");
      setSetupCode("");
    });
  }

  if (status === null || !status.available) return null;
  return (
    <div className="panel" aria-labelledby="cloud-title">
      <h2 id="cloud-title">Cloud sync</h2>
      <p className="muted small">
        Shares your progress with LiangJie on your phone through your own free cloud server. This PC keeps working
        offline and catches up when it is back online. Setting up the server is described in <code>docs/cloud.md</code>.
      </p>
      {status.connected ? (
        <>
          <p className="small">
            Connected to <strong>{status.url.replace(/^https?:\/\//, "")}</strong>. Last sync {sinceText(status.last_sync_at)}.
            {status.waiting > 0 && <> {status.waiting} change{status.waiting === 1 ? "" : "s"} waiting to go up.</>}
          </p>
          {status.last_error && !message && <p className="form-error" role="status">{status.last_error}</p>}
          {message && <p className={message.ok ? "form-saved" : "form-error"} role="status">{message.text}</p>}
          <div className="form-actions">
            <button type="button" className="secondary" disabled={busy !== null} onClick={() => void run("sync", syncNow, () => "Up to date.")}>
              {busy === "sync" ? "Syncing… (the server may take a minute to wake)" : "Sync now"}
            </button>
            <button type="button" className="link-button" disabled={busy !== null}
              onClick={() => void run("off", async () => { await disconnectCloud(); return getCloudStatus(); }, () => "Cloud sync is off. Your progress stays on this PC.")}>
              Turn off
            </button>
          </div>
        </>
      ) : (
        <form onSubmit={connect}>
          <div className="form-grid">
            <label className="field">
              <span>Cloud server address</span>
              <input value={url} onChange={(e) => setUrl(e.target.value)} placeholder="liangjie-xxxx.onrender.com" required autoComplete="url" />
            </label>
            <label className="field">
              <span>This PC's password</span>
              <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" required />
            </label>
            <label className="field">
              <span>Setup code (first time only)</span>
              <input type="password" value={setupCode} onChange={(e) => setSetupCode(e.target.value)} autoComplete="off" />
            </label>
          </div>
          <p className="muted small">The cloud account uses the same username and password as this PC.</p>
          {message && <p className={message.ok ? "form-saved" : "form-error"} role="status">{message.text}</p>}
          <div className="form-actions">
            <button type="submit" className="start" disabled={busy !== null}>
              {busy === "connect" ? "Connecting… (the server may take a minute to wake)" : "Connect"}
            </button>
          </div>
        </form>
      )}
    </div>
  );
}

function PasswordPanel() {
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null);

  async function submit(event: FormEvent) {
    event.preventDefault();
    try {
      await changePassword(current, next);
      setCurrent("");
      setNext("");
      setMessage({ ok: true, text: "Password changed." });
    } catch (caught) {
      setMessage({ ok: false, text: friendlyMessage(caught) });
    }
  }

  return (
    <form className="panel" onSubmit={submit}>
      <h2>Password</h2>
      <div className="form-grid">
        <label className="field">
          <span>Current password</span>
          <input type="password" value={current} onChange={(e) => setCurrent(e.target.value)} autoComplete="current-password" required />
        </label>
        <label className="field">
          <span>New password</span>
          <input type="password" value={next} onChange={(e) => setNext(e.target.value)} autoComplete="new-password" minLength={8} required />
        </label>
      </div>
      {message && <p className={message.ok ? "form-saved" : "form-error"} role="status">{message.text}</p>}
      <div className="form-actions">
        <button type="submit" className="secondary">Change password</button>
      </div>
    </form>
  );
}

function BackupPanel() {
  const [round, setRound] = useState(0);
  const list = useApi(() => getBackups(), [round]);
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null);
  const [busy, setBusy] = useState(false);

  async function backUpNow() {
    setBusy(true);
    try {
      const made = await createBackup();
      setMessage({ ok: true, text: `Saved ${made.name}.` });
      setRound((r) => r + 1);
    } catch (caught) {
      setMessage({ ok: false, text: friendlyMessage(caught) });
    } finally {
      setBusy(false);
    }
  }

  const latest = list.state === "ready" ? list.data.backups[0] : undefined;
  return (
    <div className="panel">
      <h2>Backups</h2>
      <p className="muted small">
        LiangJie copies your progress once a day when it starts and keeps the last 14 copies.
        To restore one, close LiangJie, copy the backup over <code>liangjie.db</code> in your LiangJie folder, and start it again.
      </p>
      {list.state === "ready" && (
        <p className="small">
          {latest ? `Latest: ${latest.created_at.toLocaleString()} (${Math.max(1, Math.round(latest.size_bytes / 1024))} KB), ${list.data.backups.length} kept.` : "No backups yet."}
          <br /><span className="muted">{list.data.folder}</span>
        </p>
      )}
      {message && <p className={message.ok ? "form-saved" : "form-error"} role="status">{message.text}</p>}
      <div className="form-actions">
        <button type="button" className="secondary" disabled={busy} onClick={() => void backUpNow()}>{busy ? "Backing up…" : "Back up now"}</button>
        {list.state === "ready" && latest && (
          <button type="button" className="link-button" onClick={() => void revealInExplorer(`${list.data.folder}\\${latest.name}`)}>Show in Explorer</button>
        )}
      </div>
    </div>
  );
}

function AiPanel() {
  const { update } = useSession();
  const [round, setRound] = useState(0);
  const status = useApi(() => getAiStatus(), [round]);
  const [key, setKey] = useState("");
  const [model, setModel] = useState<string | null>(null);
  const [limit, setLimit] = useState<number | null>(null);
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null);
  const [busy, setBusy] = useState(false);

  async function run(action: () => Promise<string>) {
    setBusy(true);
    setMessage(null);
    try {
      setMessage({ ok: true, text: await action() });
      setRound((r) => r + 1);
    } catch (caught) {
      setMessage({ ok: false, text: friendlyMessage(caught) });
    } finally {
      setBusy(false);
    }
  }

  if (status.state !== "ready") return null;
  const s = status.data;
  if (IS_WEB) {
    // The phone uses Gemini through the cloud server, with the key kept in the host's settings.
    return (
      <div className="panel">
        <h2>AI tutor</h2>
        <p className="muted small">
          On your phone, Lín lǎoshī and the AI stories use Gemini through your cloud server. The key stays in the
          server's settings and never comes to this phone. The free model on your PC answers when you study there.
        </p>
        <p className="small">
          {s.has_key ? <>Used today: {s.used_today} of {s.daily_limit} Gemini requests.</> : <>No Gemini key is set on the cloud server yet (Render dashboard, Environment).</>}
        </p>
        {message && <p className={message.ok ? "form-saved" : "form-error"} role="status">{message.text}</p>}
        {s.has_key && (
          <div className="form-actions">
            <button type="button" className="secondary" disabled={busy}
              onClick={() => void run(async () => `Gemini answered: ${(await checkAiKey()).reply}`)}>
              {busy ? "Working…" : "Test"}
            </button>
          </div>
        )}
      </div>
    );
  }
  const chosenModel = model ?? s.model;
  const chosenLimit = limit ?? s.daily_limit;
  const PROVIDERS = [
    ["auto", "This PC first, Gemini as backup"],
    ["local", "This PC only (free, private)"],
    ["gemini", "Gemini only"],
  ] as const;

  return (
    <div className="panel">
      <h2>AI tutor</h2>
      <p className="muted small">
        Conversation with Lín lǎoshī, AI-written stories and example sentences for rarer words need an AI. The free one runs on
        this PC with no key, no internet and no cost; Gemini (your own key) is quicker and a little more polished, and is the
        one that can hear spoken answers.
      </p>
      <fieldset className="field">
        <legend>Which AI answers</legend>
        <div className="segmented" role="group">
          {PROVIDERS.map(([value, label]) => (
            <button key={value} type="button" aria-pressed={s.provider === value} disabled={busy}
              onClick={() => void run(async () => { await update({ settings: { ai_provider: value } }); return "Saved."; })}>
              {label}
            </button>
          ))}
        </div>
      </fieldset>

      {s.provider !== "gemini" && <LocalAiPanel onChange={() => setRound((r) => r + 1)} />}

      {s.provider !== "local" && (
        <>
          <h3>Google Gemini {s.provider === "auto" ? "(optional backup)" : ""}</h3>
          <p className="muted small">The key is kept in Windows Credential Manager on this PC only, and is sent only to Google.</p>
          {s.has_key ? (
            <p className="small">Key ending <strong>…{s.key_hint}</strong> is saved. Used today: {s.used_today} of {s.daily_limit} Gemini requests.</p>
          ) : (
            <form className="search-row" onSubmit={(e) => { e.preventDefault(); void run(async () => { await saveAiKey(key.trim()); setKey(""); return "Key saved. Press Test to check it."; }); }}>
              <input className="search-input" type="password" autoComplete="off" value={key} onChange={(e) => setKey(e.target.value)}
                placeholder="Paste your Gemini API key" aria-label="Gemini API key" />
              <button type="submit" className="start" disabled={busy || key.trim().length < 20}>Save key</button>
            </form>
          )}
          <div className="form-grid">
            <label className="field">
              <span>Model</span>
              <select value={chosenModel} onChange={(e) => setModel(e.target.value)}>
                {[...new Set([s.model, ...s.models])].map((m) => <option key={m} value={m}>{m}</option>)}
              </select>
              <small>Flash is quick and cheap; Flash-Lite is cheaper still.</small>
            </label>
            <label className="field">
              <span>Daily limit (Gemini requests)</span>
              <input type="number" min={0} max={2000} value={chosenLimit} onChange={(e) => setLimit(Number(e.target.value))} />
              <small>A guard against surprise bills. 0 turns Gemini off. The model on this PC has no limit.</small>
            </label>
          </div>
          <p className="muted small">
            Also set a spending cap for your key in Google AI Studio, so Google stops charging at a limit you choose.{" "}
            <button type="button" className="link-button" onClick={() => void openWebPage("https://aistudio.google.com/")}>Open AI Studio</button>
          </p>
        </>
      )}
      {message && <p className={message.ok ? "form-saved" : "form-error"} role="status">{message.text}</p>}
      <div className="form-actions">
        {(model !== null || limit !== null) && (
          <button type="button" className="start" disabled={busy}
            onClick={() => void run(async () => { await update({ settings: { ai_model: chosenModel, ai_daily_limit: chosenLimit } }); setModel(null); setLimit(null); return "Saved."; })}>
            Save Gemini settings
          </button>
        )}
        <button type="button" className="secondary" disabled={busy}
          onClick={() => void run(async () => { const r = await checkAiKey(); return `${r.provider === "local" ? "The model on this PC" : "Gemini"} answered: ${r.reply}`; })}>
          {busy ? "Working…" : "Test"}
        </button>
        {s.has_key && s.provider !== "local" && (
          <button type="button" className="link-button" disabled={busy} onClick={() => void run(async () => { await removeAiKey(); return "Key removed from this PC."; })}>Remove key</button>
        )}
      </div>
    </div>
  );
}

/** Guided setup of the free model on this PC: install Ollama, download a model that suits the PC, fill in sentences. */
function LocalAiPanel({ onChange }: { onChange: () => void }) {
  const { update } = useSession();
  const [local, setLocal] = useState<LocalStatus | null>(null);
  const [fill, setFillState] = useState<FillState | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [checking, setChecking] = useState(false);

  async function refresh() {
    setChecking(true);
    try {
      const [l, f] = await Promise.all([getLocalStatus(), getFillState()]);
      setLocal(l);
      setFillState(f);
      setError(null);
    } catch (caught) {
      setError(friendlyMessage(caught));
    } finally {
      setChecking(false);
    }
  }

  useEffect(() => { void refresh(); }, []);

  // While a download or the sentence fill runs, check on it every few seconds.
  const active = Boolean(local?.pull?.running || fill?.running);
  useEffect(() => {
    if (!active) return;
    const timer = setInterval(() => void refresh(), 2000);
    return () => clearInterval(timer);
  }, [active]);

  async function act(action: () => Promise<unknown>) {
    setError(null);
    try {
      await action();
      await refresh();
      onChange();
    } catch (caught) {
      setError(friendlyMessage(caught));
    }
  }

  if (!local) return error ? <p className="form-error" role="alert">{error}</p> : <p className="muted small" role="status">Looking at this PC…</p>;

  const pc = `This PC: ${Math.round(local.ram_gb)} GB memory${local.gpu ? `, ${local.gpu}${local.vram_gb ? ` (${local.vram_gb} GB)` : ""}` : ""}.`;
  const pull = local.pull;
  const choice = local.choices.find((c) => c.tag === local.chosen);

  return (
    <div className="local-ai">
      <h3>Free AI on this PC</h3>
      {!local.running ? (
        <ol className="setup-steps small">
          <li>
            Install Ollama, the free program that runs the AI (about 1 GB).{" "}
            <button type="button" className="link-button" onClick={() => void openWebPage(local.download_page)}>Open the Ollama download page</button>
          </li>
          <li>Run the installer, then start Ollama (it sits by the clock).</li>
          <li>
            <button type="button" className="secondary small" disabled={checking} onClick={() => void refresh()}>{checking ? "Checking…" : "Check again"}</button>
          </li>
        </ol>
      ) : (
        <>
          <p className="small">Ollama is running. {pc}</p>
          <label className="field">
            <span>Model (Qwen, made for Chinese)</span>
            <select value={local.chosen}
              onChange={(e) => void act(() => update({ settings: { ai_local_model: e.target.value === local.recommended ? "" : e.target.value } }))}>
              {local.choices.map((c) => (
                <option key={c.tag} value={c.tag}>
                  {c.label}{c.tag === local.recommended ? " · best for this PC" : ""}{c.installed ? " · downloaded" : ` · ${c.download}`}
                </option>
              ))}
            </select>
            {choice && <small>Needs {choice.needs}. Download {choice.download}, once.</small>}
          </label>
          {pull?.running ? (
            <div className="small" role="status">
              Downloading {pull.model}: {downloadProgress(pull.done, pull.total)}
              <progress max={pull.total || 1} value={pull.done} style={{ display: "block", width: "100%" }} />
            </div>
          ) : local.chosen_installed ? (
            <p className="form-saved small">{local.chosen} is ready. Press Test below to hear from it.</p>
          ) : (
            <div className="form-actions">
              <button type="button" className="start" onClick={() => void act(() => pullLocalModel(local.chosen))}>Download {local.chosen}</button>
              {pull?.error && <span className="form-error small">{pull.error}</span>}
            </div>
          )}
          {local.chosen_installed && fill && (fill.remaining > 0 || fill.running) && (
            <div className="small">
              <p>
                {fill.remaining.toLocaleString()} course words have no example sentence yet.
                {fill.running ? ` Writing them now (${fill.added} sentences so far); you can keep studying.` : " The model on this PC can write them in the background, free. It takes some hours."}
              </p>
              <button type="button" className="secondary small" onClick={() => void act(() => setFill(!fill.running))}>
                {fill.running ? "Pause" : "Write them in the background"}
              </button>
              {fill.error && <p className="form-error">{fill.error}</p>}
            </div>
          )}
        </>
      )}
      {error && <p className="form-error small" role="alert">{error}</p>}
    </div>
  );
}
