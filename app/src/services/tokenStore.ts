/**
 * Where the sign-in token lives between app starts.
 *
 * "Keep me signed in" stores it in the app's WebView2 storage, which sits in
 * your Windows profile and is readable only by your account. Without it the
 * token lasts until the window closes. The interface lets a Windows Credential
 * Manager store replace this later without touching the callers.
 */
export interface TokenStore {
  read(): { token: string; remember: boolean } | null;
  write(token: string, remember: boolean): void;
  clear(): void;
}

const KEY = "liangjie.token";

function safe<T>(action: () => T, fallback: T): T {
  try {
    return action();
  } catch {
    return fallback;
  }
}

export function browserTokenStore(
  persistent: Pick<Storage, "getItem" | "setItem" | "removeItem"> | undefined = globalThis.localStorage,
  session: Pick<Storage, "getItem" | "setItem" | "removeItem"> | undefined = globalThis.sessionStorage,
): TokenStore {
  return {
    read: () =>
      safe(() => {
        const kept = persistent?.getItem(KEY);
        if (kept) return { token: kept, remember: true };
        const temporary = session?.getItem(KEY);
        return temporary ? { token: temporary, remember: false } : null;
      }, null),
    write: (token, remember) =>
      safe(() => {
        (remember ? session : persistent)?.removeItem(KEY);
        (remember ? persistent : session)?.setItem(KEY, token);
      }, undefined),
    clear: () =>
      safe(() => {
        persistent?.removeItem(KEY);
        session?.removeItem(KEY);
      }, undefined),
  };
}
