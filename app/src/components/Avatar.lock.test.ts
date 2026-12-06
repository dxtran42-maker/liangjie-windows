/**
 * Spec rule 3 (locked baselines): the tutor avatar was approved by Viet on
 * 2026-12-06. This test fails if Avatar.tsx changes. Change the avatar only
 * when Viet asks, then put the new fingerprint here.
 */
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

const APPROVED = "f4f81ff72f838ad55701ea6ce2904ccf06574aeb7b917f9c5c945b11c0d6ecd3";

describe("locked avatar", () => {
  it("matches the approved Lín lǎoshī", () => {
    // Line endings are normalised so a Windows checkout gives the same fingerprint.
    const source = readFileSync(join(import.meta.dirname, "Avatar.tsx"), "utf8").replace(/\r\n/g, "\n");
    expect(createHash("sha256").update(source).digest("hex")).toBe(APPROVED);
  });
});
