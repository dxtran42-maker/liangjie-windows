/**
 * Spec rule 2: all HTTP goes through src/api/client.ts. This test fails if
 * any other source file calls fetch, XMLHttpRequest or axios directly.
 */
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join, relative, sep } from "node:path";
import { describe, expect, it } from "vitest";

const SRC = join(import.meta.dirname, "..");
const ALLOWED = new Set([join("api", "client.ts")]);

function sourceFiles(dir: string): string[] {
  return readdirSync(dir).flatMap((name) => {
    const path = join(dir, name);
    if (statSync(path).isDirectory()) return sourceFiles(path);
    return /\.(ts|tsx)$/.test(name) && !/\.test\.tsx?$/.test(name) ? [path] : [];
  });
}

describe("centralised networking", () => {
  it("only api/client.ts makes network calls", () => {
    const offenders = sourceFiles(SRC)
      .map((path) => relative(SRC, path).split(sep).join(sep))
      .filter((rel) => !ALLOWED.has(rel))
      .filter((rel) => /\bfetch\s*\(|XMLHttpRequest|\baxios\b/.test(readFileSync(join(SRC, rel), "utf8")));
    expect(offenders).toEqual([]);
  });
});
