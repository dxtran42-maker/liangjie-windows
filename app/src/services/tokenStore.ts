/**
 * Where the sign-in token lives between app starts.
 *
 * In the desktop app, "Keep me signed in" stores it in Windows Credential
 * Manager (the Windows counterpart of the iOS Keychain the spec names), through
 * the shell's token_* commands. Without it the token lasts until the window
 * closes. In a plain browser (development) it falls back to web storage.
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

/** The shell's Credential Manager commands, or a fake in tests. */
export interface Vault {
  get(): Promise<string | null>;
  set(token: string): Promise<void>;
  remove(): Promise<void>;
}

export type PreparedTokenStore = TokenStore & { prepare(): Promise<void> };

/**
 * Remembered tokens live in the vault; read() stays synchronous by keeping the
 * remembered token in memory once prepare() has loaded it. A token left in web
 * storage by an older version is moved into the vault.
 */
export function credentialTokenStore(
  vault: Vault,
  session: Pick<Storage, "getItem" | "setItem" | "removeItem"> | undefined = globalThis.sessionStorage,
  legacy: Pick<Storage, "getItem" | "setItem" | "removeItem"> | undefined = globalThis.localStorage,
): PreparedTokenStore {
  let remembered: string | null = null;
  const quietly = (work: Promise<unknown>) => void work.catch(() => undefined);
  return {
    async prepare() {
      try {
        remembered = await vault.get();
      } catch {
        remembered = null;
      }
      const old = safe(() => legacy?.getItem(KEY) ?? null, null);
      if (old) {
        if (!remembered) {
          remembered = old;
          quietly(vault.set(old));
        }
        safe(() => legacy?.removeItem(KEY), undefined);
      }
    },
    read() {
      if (remembered) return { token: remembered, remember: true };
      const temporary = safe(() => session?.getItem(KEY) ?? null, null);
      return temporary ? { token: temporary, remember: false } : null;
    },
    write(token, remember) {
      if (remember) {
        remembered = token;
        quietly(vault.set(token));
        safe(() => session?.removeItem(KEY), undefined);
      } else {
        remembered = null;
        quietly(vault.remove());
        safe(() => session?.setItem(KEY, token), undefined);
      }
    },
    clear() {
      remembered = null;
      quietly(vault.remove());
      safe(() => session?.removeItem(KEY), undefined);
    },
  };
}

/** Credential Manager in the desktop app; web storage in a plain browser. */
export async function createTokenStore(): Promise<TokenStore> {
  if (!("__TAURI_INTERNALS__" in globalThis)) return browserTokenStore();
  const { invoke } = await import("@tauri-apps/api/core");
  const store = credentialTokenStore({
    get: () => invoke<string | null>("token_get"),
    set: (token) => invoke<void>("token_set", { token }),
    remove: () => invoke<void>("token_delete"),
  });
  await store.prepare();
  return store;
}
