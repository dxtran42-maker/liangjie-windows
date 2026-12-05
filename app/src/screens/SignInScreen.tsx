import { useState, type FormEvent } from "react";
import { friendlyMessage } from "../api/errors";
import { useSession } from "../hooks/useSession";

/** First run: create your profile. After that: sign in. */
export function SignInScreen({ hasUsers }: { hasUsers: boolean | null }) {
  const { signIn, register } = useSession();
  const [mode, setMode] = useState<"signIn" | "create">(hasUsers === false ? "create" : "signIn");
  const [username, setUsername] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [remember, setRemember] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const creating = mode === "create";

  async function submit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    if (creating && password !== confirm) {
      setError("The two passwords are different.");
      return;
    }
    if (creating && password.length < 8) {
      setError("Use at least 8 characters for the password.");
      return;
    }
    setBusy(true);
    try {
      if (creating) await register(username.trim(), password, displayName.trim() || username.trim(), remember);
      else await signIn(username.trim(), password, remember);
    } catch (caught) {
      setError(friendlyMessage(caught));
      setBusy(false);
    }
  }

  return (
    <div className="signin">
      <form className="signin-card" onSubmit={submit} aria-labelledby="signin-title">
        <span className="signin-seal" aria-hidden="true">良</span>
        <h1 id="signin-title">{creating ? "Create your profile" : "Welcome back"}</h1>
        <p className="signin-sub">
          {creating
            ? "Your progress is saved on this PC under this profile."
            : "Sign in to carry on with today's study."}
        </p>

        <label className="field">
          <span>Username</span>
          <input value={username} onChange={(e) => setUsername(e.target.value)} autoComplete="username" required
            pattern="[A-Za-z0-9_.\-]{2,40}" title="2 to 40 letters, numbers, dots, dashes or underscores" autoFocus />
        </label>
        {creating && (
          <label className="field">
            <span>Your name</span>
            <input value={displayName} onChange={(e) => setDisplayName(e.target.value)} placeholder="What the tutor calls you" maxLength={80} />
          </label>
        )}
        <label className="field">
          <span>Password</span>
          <input type="password" value={password} onChange={(e) => setPassword(e.target.value)}
            autoComplete={creating ? "new-password" : "current-password"} required />
        </label>
        {creating && (
          <label className="field">
            <span>Password again</span>
            <input type="password" value={confirm} onChange={(e) => setConfirm(e.target.value)} autoComplete="new-password" required />
          </label>
        )}
        <label className="check">
          <input type="checkbox" checked={remember} onChange={(e) => setRemember(e.target.checked)} />
          Keep me signed in on this PC
        </label>

        {error && <p className="form-error" role="alert">{error}</p>}

        <button type="submit" className="start" disabled={busy}>
          {busy ? "One moment…" : creating ? "Create profile" : "Sign in"}
        </button>
        <button type="button" className="link-button" onClick={() => { setMode(creating ? "signIn" : "create"); setError(null); }}>
          {creating ? "I already have a profile" : "Create a new profile"}
        </button>
      </form>
    </div>
  );
}
