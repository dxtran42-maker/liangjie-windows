import { describe, expect, it } from "vitest";
import { blobToBase64 } from "./chatService";

describe("blobToBase64", () => {
  it("encodes bytes", async () => {
    expect(await blobToBase64(new Blob([new Uint8Array([104, 105])]))).toBe("aGk=");
  });
  it("handles clips larger than one chunk", async () => {
    const bytes = new Uint8Array(100_000).fill(65);
    const encoded = await blobToBase64(new Blob([bytes]));
    expect(atob(encoded).length).toBe(100_000);
  });
});
