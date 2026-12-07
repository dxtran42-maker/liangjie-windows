/**
 * The signed-in learner, shared with every screen (the LiangJie spec's
 * session ViewModel). It restores a saved sign-in at start-up, refreshes the
 * token when it nears expiry, and signs out when the server says the token is
 * no longer valid.
 */
import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { setTokenProvider } from "../api/client";
import { IS_WEB } from "../api/config";
import { HttpStatusError } from "../api/errors";
import * as auth from "../services/authService";
import { browserTokenStore, type TokenStore } from "../services/tokenStore";

export type SessionState =
  | { status: "restoring" }
  | { status: "signedOut"; hasUsers: boolean | null }
  | { status: "signedIn"; user: auth.User };

interface SessionValue {
  state: SessionState;
  signIn(username: string, password: string, remember: boolean): Promise<void>;
  register(username: string, password: string, displayName: string, remember: boolean): Promise<void>;
  signOut(): void;
  update(patch: auth.UserPatch): Promise<auth.User>;
}

const SessionContext = createContext<SessionValue | null>(null);

let defaultStore: TokenStore = browserTokenStore();

/** main.tsx sets the Credential Manager store before the app renders. */
export function setDefaultTokenStore(store: TokenStore): void {
  defaultStore = store;
}
let token: string | null = null;
setTokenProvider(() => token);

export function SessionProvider({ children, store = defaultStore }: { children: ReactNode; store?: TokenStore }) {
  const [state, setState] = useState<SessionState>({ status: "restoring" });

  const signedOut = useCallback(async (forget = false) => {
    if (IS_WEB && forget) await auth.logout().catch(() => undefined);
    token = null;
    store.clear();
    setState({ status: "signedOut", hasUsers: null });
    try {
      const { has_users } = await auth.getAuthStatus();
      setState({ status: "signedOut", hasUsers: has_users });
    } catch {
      // Server offline: the banner says so; the form still shows.
    }
  }, [store]);

  const accept = useCallback(
    (result: auth.SignIn, remember: boolean) => {
      token = result.access_token;
      store.write(result.access_token, remember);
      setState({ status: "signedIn", user: result.user });
    },
    [store],
  );

  useEffect(() => {
    let cancelled = false;
    const saved = store.read();
    if (!saved) {
      void signedOut();
      return;
    }
    token = saved.token;
    (async () => {
      try {
        const expiry = auth.tokenExpiry(saved.token);
        if (expiry && auth.shouldRefresh(expiry)) {
          const refreshed = await auth.refreshToken();
          if (!cancelled) accept(refreshed, saved.remember);
          return;
        }
        const user = await auth.getMe();
        if (!cancelled) setState({ status: "signedIn", user });
      } catch (error) {
        if (cancelled) return;
        if (error instanceof HttpStatusError && error.status === 401) void signedOut();
        else setState({ status: "signedOut", hasUsers: true });
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [store, accept, signedOut]);

  const value = useMemo<SessionValue>(
    () => ({
      state,
      async signIn(username, password, remember) {
        accept(await auth.login(username, password), remember);
      },
      async register(username, password, displayName, remember) {
        accept(await auth.register(username, password, displayName), remember);
      },
      signOut() {
        void signedOut(true);
      },
      async update(patch) {
        const user = await auth.updateMe(patch);
        setState({ status: "signedIn", user });
        return user;
      },
    }),
    [state, accept, signedOut],
  );

  return <SessionContext.Provider value={value}>{children}</SessionContext.Provider>;
}

export function useSession(): SessionValue {
  const value = useContext(SessionContext);
  if (!value) throw new Error("useSession must be used inside <SessionProvider>");
  return value;
}

/** The signed-in user; only for screens shown after sign-in. */
export function useUser(): auth.User {
  const { state } = useSession();
  if (state.status !== "signedIn") throw new Error("useUser needs a signed-in session");
  return state.user;
}
