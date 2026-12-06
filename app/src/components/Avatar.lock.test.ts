/**
 * Spec rule 3 (locked baselines): the tutor avatar was approved by Viet on
 * 2026-12-06; motion (lip-sync, gestures) added 2026-12-06 pending Viet's OK on
 * the clip. This test fails if Avatar.tsx changes. Change the avatar only
 * when Viet asks, then put the new fingerprint here.
 */
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

const APPROVED = "64f9a7d0bf3c0b1d6a9c7d62ae5d6983bf54198742a1add08b67212ac7cb9f77";

describe("locked avatar", () => {
  it("matches the approved Lín lǎoshī", () => {
    // Line endings are normalised so a Windows checkout gives the same fingerprint.
    const source = readFileSync(join(import.meta.dirname, "Avatar.tsx"), "utf8").replace(/\r\n/g, "\n");
    expect(createHash("sha256").update(source).digest("hex")).toBe(APPROVED);
  });
});
