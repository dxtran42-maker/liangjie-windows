import { afterEach, describe, expect, it, vi } from "vitest";
import { currentVoiceLevel, loudness, onVoiceLevel, pulseVoice, setVoiceLevel } from "./voiceLevel";

afterEach(() => {
  vi.useRealTimers();
  setVoiceLevel(0);
});

describe("voice level", () => {
  it("is silent for a flat signal and loud for a strong one", () => {
    expect(loudness(new Uint8Array(256).fill(128))).toBe(0);
    const wave = Uint8Array.from({ length: 256 }, (_, i) => 128 + Math.round(80 * Math.sin(i / 4)));
    expect(loudness(wave)).toBeGreaterThan(0.9);
    expect(loudness([])).toBe(0);
  });

  it("tells listeners and clamps to 0..1", () => {
    const seen: number[] = [];
    const stop = onVoiceLevel((l) => seen.push(l));
    setVoiceLevel(2);
    setVoiceLevel(-1);
    stop();
    setVoiceLevel(0.5);
    expect(seen).toEqual([0, 1, 0]);
  });

  it("a word pulse opens the mouth and lets it close", () => {
    vi.useFakeTimers();
    pulseVoice();
    expect(currentVoiceLevel()).toBeCloseTo(0.85);
    vi.advanceTimersByTime(1000);
    expect(currentVoiceLevel()).toBe(0);
  });
});
