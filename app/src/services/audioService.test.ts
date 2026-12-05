import { describe, expect, it } from "vitest";
import { setAudioDeps, speak } from "./audioService";

describe("speak", () => {
  it("plays the online voice and caches it", async () => {
    let fetched = 0;
    const played: string[] = [];
    setAudioDeps({
      fetchAudio: async () => { fetched += 1; return new Blob(["mp3"]); },
      makeUrl: () => "blob:1",
      playUrl: async (url) => { played.push(url); },
      speakLocally: async () => true,
    });
    expect(await speak("你好")).toBe("online");
    expect(await speak("你好")).toBe("online");
    expect(fetched).toBe(1);
    expect(played).toEqual(["blob:1", "blob:1"]);
  });

  it("falls back to the Windows voice, then reports none", async () => {
    setAudioDeps({
      fetchAudio: async () => { throw new Error("503"); },
      speakLocally: async () => true,
    });
    expect(await speak("再见", "slow")).toBe("windows");
    setAudioDeps({
      fetchAudio: async () => { throw new Error("503"); },
      speakLocally: async () => false,
    });
    expect(await speak("谢谢", "slow")).toBe("none");
  });
});
