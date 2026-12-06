import { useEffect, useState, type FormEvent } from "react";
import { friendlyMessage } from "../api/errors";
import { useSession, useUser } from "../hooks/useSession";
import { useApi } from "../hooks/useApi";
import { changePassword, type StudySettings } from "../services/authService";
import { createBackup, getBackups, revealInExplorer } from "../services/backupService";
import { checkAiKey, getAiStatus, openWebPage, removeAiKey, saveAiKey } from "../services/aiService";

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

      <PasswordPanel />

      <BackupPanel />

      <div className="panel">
        <h2>Account</h2>
        <p className="muted">Signed in as <strong>{user.username}</strong>.</p>
        <button type="button" className="secondary" onClick={signOut}>Sign out</button>
      </div>
    </section>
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
  const chosenModel = model ?? s.model;
  const chosenLimit = limit ?? s.daily_limit;

  return (
    <div className="panel">
      <h2>AI tutor (Google Gemini)</h2>
      <p className="muted small">
        Conversation with Lín lǎoshī, AI-written stories and example sentences for rarer words use Gemini with your own key.
        The key is kept in Windows Credential Manager on this PC only, and is sent only to Google.
      </p>
      {s.has_key ? (
        <p className="small">Key ending <strong>…{s.key_hint}</strong> is saved. Used today: {s.used_today} of {s.daily_limit} requests.</p>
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
          <span>Daily limit (requests)</span>
          <input type="number" min={0} max={2000} value={chosenLimit} onChange={(e) => setLimit(Number(e.target.value))} />
          <small>A guard against surprise bills. 0 turns AI off.</small>
        </label>
      </div>
      <p className="muted small">
        Also set a spending cap for your key in Google AI Studio, so Google stops charging at a limit you choose.{" "}
        <button type="button" className="link-button" onClick={() => void openWebPage("https://aistudio.google.com/")}>Open AI Studio</button>
      </p>
      {message && <p className={message.ok ? "form-saved" : "form-error"} role="status">{message.text}</p>}
      <div className="form-actions">
        {(model !== null || limit !== null) && (
          <button type="button" className="start" disabled={busy}
            onClick={() => void run(async () => { await update({ settings: { ai_model: chosenModel, ai_daily_limit: chosenLimit } }); setModel(null); setLimit(null); return "Saved."; })}>
            Save AI settings
          </button>
        )}
        {s.has_key && (
          <>
            <button type="button" className="secondary" disabled={busy} onClick={() => void run(async () => `Gemini answered: ${(await checkAiKey()).reply}`)}>
              {busy ? "Working…" : "Test"}
            </button>
            <button type="button" className="link-button" disabled={busy} onClick={() => void run(async () => { await removeAiKey(); return "Key removed from this PC."; })}>Remove key</button>
          </>
        )}
      </div>
    </div>
  );
}
