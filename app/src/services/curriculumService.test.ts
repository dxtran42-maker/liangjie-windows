import { describe, expect, it } from "vitest";
import { setFetchImplementation } from "../api/client";
import { currentWeek, searchWords } from "./curriculumService";

describe("currentWeek", () => {
  it("counts whole weeks from the start date", () => {
    expect(currentWeek(null, 24)).toBe(1);
    expect(currentWeek("2026-12-07", 24, new Date(2026, 11, 7))).toBe(1);
    expect(currentWeek("2026-12-07", 24, new Date(2026, 11, 13))).toBe(1);
    expect(currentWeek("2026-12-07", 24, new Date(2026, 11, 14))).toBe(2);
    expect(currentWeek("2026-12-07", 24, new Date(2027, 1, 1))).toBe(9);
  });

  it("stays inside the course", () => {
    expect(currentWeek("2027-01-01", 24, new Date(2026, 11, 7))).toBe(1);
    expect(currentWeek("2020-01-01", 24, new Date(2026, 11, 7))).toBe(24);
  });
});

describe("searchWords", () => {
  it("builds the query string", async () => {
    let called = "";
    setFetchImplementation(async (url) => {
      called = String(url);
      return Response.json({ total: 0, items: [] });
    });
    await searchWords({ level: 1, weekTo: 7, q: "chá", limit: 20 });
    expect(called).toMatch(/\/vocabulary\?level=1&week_to=7&q=ch%C3%A1&limit=20$/);
  });
});
