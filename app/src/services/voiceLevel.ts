/**
 * How loud Lín lǎoshī's voice is right now, from 0 (silent) to 1, so her
 * mouth can follow the real audio. The online voice is measured with a Web
 * Audio analyser; the Windows voice gives no audio to measure, so each word
 * boundary it reports sends a short pulse instead.
 */
type Listener = (level: number) => void;

const listeners = new Set<Listener>();
let level = 0;

export function onVoiceLevel(listener: Listener): () => void {
  listeners.add(listener);
  listener(level);
  return () => listeners.delete(listener);
}

export function setVoiceLevel(next: number): void {
  const clamped = Math.max(0, Math.min(1, next));
  if (Math.abs(clamped - level) < 0.01 && clamped !== 0) return;
  level = clamped;
  for (const listener of listeners) listener(level);
}

export function currentVoiceLevel(): number {
  return level;
}

/** Root-mean-square loudness of a time-domain buffer (0..255, 128 = silence), scaled so speech fills 0..1. */
export function loudness(samples: ArrayLike<number>): number {
  if (samples.length === 0) return 0;
  let sum = 0;
  for (let i = 0; i < samples.length; i++) {
    const v = (samples[i] - 128) / 128;
    sum += v * v;
  }
  const rms = Math.sqrt(sum / samples.length);
  // Speech peaks near 0.3 RMS; a small floor hides background hiss.
  return Math.max(0, Math.min(1, (rms - 0.02) / 0.25));
}

let pulseTimer: ReturnType<typeof setInterval> | null = null;

/** A word boundary from the Windows voice: open the mouth, then let it fall. */
export function pulseVoice(): void {
  setVoiceLevel(0.85);
  if (pulseTimer) clearInterval(pulseTimer);
  pulseTimer = setInterval(() => {
    const next = currentVoiceLevel() * 0.72;
    setVoiceLevel(next < 0.05 ? 0 : next);
    if (next < 0.05 && pulseTimer) {
      clearInterval(pulseTimer);
      pulseTimer = null;
    }
  }, 50);
}
