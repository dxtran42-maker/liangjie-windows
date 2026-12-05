import { describe, expect, it } from "vitest";
import { browserTokenStore } from "./tokenStore";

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
