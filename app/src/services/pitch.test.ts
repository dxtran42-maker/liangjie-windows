import { describe, expect, it } from "vitest";
import { classifyTone, pitchContour, yin } from "./pitch";

const RATE = 16000;

/** A voice-like tone whose pitch follows `hzAt(t)` (t from 0 to 1). */
function glide(hzAt: (t: number) => number, seconds = 0.5): Float32Array {
  const n = Math.round(RATE * seconds);
  const out = new Float32Array(n);
  let phase = 0;
  for (let i = 0; i < n; i++) {
    const hz = hzAt(i / n);
    phase += (2 * Math.PI * hz) / RATE;
    out[i] = 0.6 * Math.sin(phase) + 0.25 * Math.sin(2 * phase) + 0.1 * Math.sin(3 * phase);
  }
  return out;
}

describe("yin", () => {
  it("finds the pitch of a steady voice", () => {
    const hz = yin(glide(() => 220, 0.05), { sampleRate: RATE });
    expect(hz).not.toBeNull();
    expect(Math.abs((hz ?? 0) - 220)).toBeLessThan(3);
  });

  it("returns null for silence", () => {
    expect(yin(new Float32Array(800), { sampleRate: RATE })).toBeNull();
  });
});

describe("classifyTone", () => {
  const cases: [1 | 2 | 3 | 4, (t: number) => number][] = [
    [1, () => 240],
    [2, (t) => 170 + 110 * t * t],
    [3, (t) => 190 - 160 * t + 170 * t * t],
    [4, (t) => 280 - 150 * t],
  ];
  for (const [tone, hzAt] of cases) {
    it(`recognises tone ${tone}`, () => {
      const guess = classifyTone(pitchContour(glide(hzAt), RATE), tone);
      expect(guess?.tone).toBe(tone);
      expect(guess?.score).toBeGreaterThan(50);
    });
  }

  it("scores a wrong tone low", () => {
    const falling = classifyTone(pitchContour(glide((t) => 280 - 150 * t), RATE), 2);
    expect(falling?.tone).toBe(4);
    expect(falling?.score).toBeLessThan(30);
  });

  it("gives up on too little voice", () => {
    expect(classifyTone([null, 200, 201, null], 1)).toBeNull();
  });
});
