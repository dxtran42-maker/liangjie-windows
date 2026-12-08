import { describe, expect, it } from "vitest";
import { normaliseCloudUrl, sinceText } from "./cloudService";

describe("cloud service", () => {
  it("normalises the cloud address", () => {
    expect(normaliseCloudUrl(" liangjie.onrender.com/ ")).toBe("https://liangjie.onrender.com");
    expect(normaliseCloudUrl("https://liangjie.onrender.com")).toBe("https://liangjie.onrender.com");
    expect(normaliseCloudUrl("http://localhost:10000/")).toBe("http://localhost:10000");
  });

  it("says when the last sync was", () => {
    const now = new Date("2026-12-07T12:00:00Z");
    expect(sinceText(null, now)).toBe("never");
    expect(sinceText(new Date("2026-12-07T11:59:50Z"), now)).toBe("just now");
    expect(sinceText(new Date("2026-12-07T11:58:00Z"), now)).toBe("2 minutes ago");
    expect(sinceText(new Date("2026-12-07T09:00:00Z"), now)).toBe("3 hours ago");
  });
});
