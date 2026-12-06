import { describe, expect, it } from "vitest";
import { browserTokenStore, credentialTokenStore } from "./tokenStore";

function memoryStorage() {
  const map = new Map<string, string>();
  return {
    getItem: (k: string) => map.get(k) ?? null,
    setItem: (k: string, v: string) => void map.set(k, v),
    removeItem: (k: string) => void map.delete(k),
    map,
  };
}

describe("browserTokenStore", () => {
  it("keeps a remembered token across restarts and a temporary one only for the session", () => {
    const persistent = memoryStorage();
    const session = memoryStorage();
    const store = browserTokenStore(persistent, session);

    store.write("kept", true);
    expect(store.read()).toEqual({ token: "kept", remember: true });

    store.write("temporary", false);
    expect(persistent.map.size).toBe(0);
    expect(store.read()).toEqual({ token: "temporary", remember: false });

    store.clear();
    expect(store.read()).toBeNull();
  });

  it("copes with storage that throws (private mode, blocked storage)", () => {
    const broken = {
      getItem: () => { throw new Error("blocked"); },
      setItem: () => { throw new Error("blocked"); },
      removeItem: () => { throw new Error("blocked"); },
    };
    const store = browserTokenStore(broken, broken);
    expect(() => store.write("t", true)).not.toThrow();
    expect(store.read()).toBeNull();
  });
});

describe("credentialTokenStore", () => {
  function vault(initial: string | null = null) {
    const state = { value: initial, sets: 0 };
    return {
      state,
      get: async () => state.value,
      set: async (t: string) => { state.value = t; state.sets++; },
      remove: async () => { state.value = null; },
    };
  }

  it("keeps a remembered token in the vault, not in web storage", async () => {
    const v = vault();
    const session = memoryStorage();
    const legacy = memoryStorage();
    const store = credentialTokenStore(v, session, legacy);
    await store.prepare();
    expect(store.read()).toBeNull();
    store.write("kept", true);
    await Promise.resolve();
    expect(v.state.value).toBe("kept");
    expect(legacy.map.size).toBe(0);
    expect(store.read()).toEqual({ token: "kept", remember: true });

    const restarted = credentialTokenStore(v, memoryStorage(), legacy);
    await restarted.prepare();
    expect(restarted.read()).toEqual({ token: "kept", remember: true });

    restarted.write("temporary", false);
    await Promise.resolve();
    expect(v.state.value).toBeNull();
    expect(restarted.read()).toEqual({ token: "temporary", remember: false });
    restarted.clear();
    expect(restarted.read()).toBeNull();
  });

  it("moves a token left in web storage by the older version into the vault", async () => {
    const v = vault();
    const legacy = memoryStorage();
    legacy.setItem("liangjie.token", "old");
    const store = credentialTokenStore(v, memoryStorage(), legacy);
    await store.prepare();
    expect(store.read()).toEqual({ token: "old", remember: true });
    expect(v.state.value).toBe("old");
    expect(legacy.map.size).toBe(0);
  });

  it("still works when the vault fails", async () => {
    const store = credentialTokenStore({ get: async () => { throw new Error("locked"); }, set: async () => { throw new Error("no"); }, remove: async () => undefined },
      memoryStorage(), memoryStorage());
    await store.prepare();
    store.write("t", true);
    expect(store.read()).toEqual({ token: "t", remember: true });
  });
});
