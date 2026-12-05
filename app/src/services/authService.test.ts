import { afterEach, describe, expect, it } from "vitest";
import { setFetchImplementation, setTokenProvider } from "../api/client";
import { HttpStatusError } from "../api/errors";
import { changePassword, login, shouldRefresh, tokenExpiry, updateMe } from "./authService";

const user = {
  id: 1,
  username: "viet",
  display_name: "Viet",
  settings: {
    current_level: 1, daily_minutes: 45, pace_weeks: 24, start_date: "2026-12-07",
    theme: "system", avatar_size: "medium", show_traditional: false,
  },
  created_at: "2026-12-05T02:50:41.389066Z",
};

function fakeServer(handler: (url: string, init?: RequestInit) => Response) {
  setFetchImplementation(async (url, init) => handler(String(url), init));
}

afterEach(() => setTokenProvider(() => null));

describe("authService", () => {
  it("signs in and decodes the user", async () => {
    let sent: unknown;
    fakeServer((url, init) => {
      expect(url).toMatch(/\/auth\/login$/);
      sent = JSON.parse(String(init?.body));
      return Response.json({ access_token: "a.b.c", token_type: "bearer", expires_at: "2027-01-04T00:00:00Z", user });
    });
    const result = await login("viet", "correct horse");
    expect(sent).toEqual({ username: "viet", password: "correct horse" });
    expect(result.user.settings.start_date).toBe("2026-12-07");
    expect(result.expires_at).toBeInstanceOf(Date);
  });

  it("passes the server's wording for a wrong password", async () => {
    fakeServer(() => Response.json({ detail: "Wrong username or password." }, { status: 401 }));
    const error = await login("viet", "nope").catch((e) => e);
    expect(error).toBeInstanceOf(HttpStatusError);
    expect(error.detail).toBe("Wrong username or password.");
  });

  it("sends only the changed settings and the bearer token", async () => {
    let auth: string | null = null;
    let body: unknown;
    setTokenProvider(() => "token-123");
    fakeServer((_url, init) => {
      auth = new Headers(init?.headers).get("Authorization");
      body = JSON.parse(String(init?.body));
      return Response.json({ ...user, settings: { ...user.settings, theme: "dark" } });
    });
    const updated = await updateMe({ settings: { theme: "dark" } });
    expect(auth).toBe("Bearer token-123");
    expect(body).toEqual({ settings: { theme: "dark" } });
    expect(updated.settings.theme).toBe("dark");
  });

  it("accepts the empty 204 answer to a password change", async () => {
    fakeServer(() => new Response(null, { status: 204 }));
    await expect(changePassword("old password", "new password")).resolves.toBeNull();
  });

  it("reads a JWT's expiry and decides when to refresh", () => {
    const payload = btoa(JSON.stringify({ sub: "1", exp: 1_800_000_000 })).replace(/=+$/, "");
    const expiry = tokenExpiry(`x.${payload}.y`);
    expect(expiry?.getTime()).toBe(1_800_000_000_000);
    expect(tokenExpiry("garbage")).toBeNull();
    const now = new Date("2026-12-05T00:00:00Z");
    expect(shouldRefresh(new Date("2026-12-08T00:00:00Z"), now)).toBe(true);
    expect(shouldRefresh(new Date("2027-01-04T00:00:00Z"), now)).toBe(false);
  });
});
