import { describe, expect, it } from "vitest";
import { padSize } from "./useViewportWidth";

describe("writing square size", () => {
  it("is 400 on the PC and fits a phone", () => {
    expect(padSize(1280)).toBe(400);
    expect(padSize(390)).toBe(350);
    expect(padSize(200)).toBe(240);
  });
});
