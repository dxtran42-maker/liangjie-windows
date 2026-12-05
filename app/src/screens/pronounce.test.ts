import { describe, expect, it } from "vitest";
import { weakestTone } from "./PronounceScreen";

describe("weakestTone", () => {
  it("finds the most common mix-up", () => {
    const confusion = { "1": { "1": 5, "2": 0, "3": 0, "4": 0 }, "2": { "1": 0, "2": 3, "3": 4, "4": 0 }, "3": { "1": 0, "2": 2, "3": 6, "4": 0 }, "4": { "1": 0, "2": 0, "3": 0, "4": 7 } };
    expect(weakestTone(confusion)).toEqual({ tone: 2, as: 3 });
    expect(weakestTone({ "1": { "1": 3 } })).toBeNull();
  });
});
