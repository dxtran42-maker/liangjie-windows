import { describe, expect, it } from "vitest";
import { firstOpenBlock, formatClock, localDay, type StudyBlock } from "./studyService";

const block = (done: boolean): StudyBlock => ({ kind: "x", title: "x", detail: "", minutes: 10, seconds_spent: 0, done });

describe("study helpers", () => {
  it("finds the first open block", () => {
    expect(firstOpenBlock([block(true), block(false), block(false)])).toBe(1);
    expect(firstOpenBlock([block(true), block(true)])).toBe(1);
    expect(firstOpenBlock([])).toBe(0);
  });

  it("formats the countdown and overtime", () => {
    expect(formatClock(605)).toBe("10:05");
    expect(formatClock(0)).toBe("0:00");
    expect(formatClock(-70)).toBe("+1:10");
  });

  it("uses the local date", () => {
    expect(localDay(new Date(2026, 0, 5, 23, 30))).toBe("2026-01-05");
  });
});
