/**
 * Pitch tracking (YIN, de Cheveigné and Kawahara 2002) and a simple Mandarin
 * tone classifier for the tone lab. Works on raw samples, so it is testable
 * without a microphone.
 */

export interface PitchOptions {
  sampleRate: number;
  minHz?: number;
  maxHz?: number;
  threshold?: number;
}

/** Fundamental frequency of one frame in Hz, or null when the frame is unvoiced. */
export function yin(frame: Float32Array, { sampleRate, minHz = 70, maxHz = 500, threshold = 0.15 }: PitchOptions): number | null {
  const maxLag = Math.min(Math.floor(sampleRate / minHz), Math.floor(frame.length / 2));
  const minLag = Math.max(2, Math.floor(sampleRate / maxHz));
  if (maxLag <= minLag) return null;

  let energy = 0;
  for (let i = 0; i < frame.length; i++) energy += frame[i] * frame[i];
  if (energy / frame.length < 1e-5) return null; // silence

  const diff = new Float32Array(maxLag + 1);
  const width = frame.length - maxLag;
  for (let lag = 1; lag <= maxLag; lag++) {
    let sum = 0;
    for (let i = 0; i < width; i++) {
      const d = frame[i] - frame[i + lag];
      sum += d * d;
    }
    diff[lag] = sum;
  }
  // Cumulative mean normalised difference.
  const cmnd = new Float32Array(maxLag + 1);
  cmnd[0] = 1;
  let running = 0;
  for (let lag = 1; lag <= maxLag; lag++) {
    running += diff[lag];
    cmnd[lag] = running === 0 ? 1 : (diff[lag] * lag) / running;
  }
  let lag = -1;
  for (let t = minLag; t <= maxLag; t++) {
    if (cmnd[t] < threshold) {
      while (t + 1 <= maxLag && cmnd[t + 1] < cmnd[t]) t++;
      lag = t;
      break;
    }
  }
  if (lag === -1) return null;
  // Parabolic interpolation for sub-sample accuracy.
  const a = cmnd[lag - 1] ?? cmnd[lag];
  const b = cmnd[lag];
  const c = cmnd[lag + 1] ?? cmnd[lag];
  const shift = (a - c) / (2 * (a - 2 * b + c) || 1);
  return sampleRate / (lag + (Number.isFinite(shift) ? shift : 0));
}

/** Pitch every 10 ms over a recording. */
export function pitchContour(samples: Float32Array, sampleRate: number, frameMs = 40, hopMs = 10): (number | null)[] {
  const size = Math.round((sampleRate * frameMs) / 1000);
  const hop = Math.round((sampleRate * hopMs) / 1000);
  const out: (number | null)[] = [];
  for (let start = 0; start + size <= samples.length; start += hop) {
    out.push(yin(samples.subarray(start, start + size), { sampleRate }));
  }
  return out;
}

/** The voiced part of a contour in semitones around its mean, smoothed and resampled to `points` values. */
export function normalisedShape(contour: (number | null)[], points = 20): number[] | null {
  // Keep the longest voiced run (the syllable), ignoring short gaps.
  let best: number[] = [];
  let run: number[] = [];
  let gap = 0;
  for (const hz of contour) {
    if (hz !== null) {
      run.push(hz);
      gap = 0;
    } else if (run.length && ++gap > 3) {
      if (run.length > best.length) best = run;
      run = [];
      gap = 0;
    }
  }
  if (run.length > best.length) best = run;
  if (best.length < 8) return null;

  // Octave jumps are the usual tracking error: fold them back.
  const cleaned = [best[0]];
  for (let i = 1; i < best.length; i++) {
    let hz = best[i];
    const prev = cleaned[i - 1];
    if (hz > prev * 1.8) hz /= 2;
    else if (hz < prev / 1.8) hz *= 2;
    cleaned.push(hz);
  }
  const semis = cleaned.map((hz) => 12 * Math.log2(hz / 100));
  const smooth = semis.map((_, i) => median(semis.slice(Math.max(0, i - 2), i + 3)));
  const resampled = Array.from({ length: points }, (_, i) => smooth[Math.round((i * (smooth.length - 1)) / (points - 1))]);
  const mean = resampled.reduce((s, v) => s + v, 0) / resampled.length;
  return resampled.map((v) => v - mean);
}

function median(values: number[]): number {
  const sorted = [...values].sort((a, b) => a - b);
  return sorted[Math.floor(sorted.length / 2)];
}

/** Typical tone shapes in semitones (relative), 5 points across the syllable. */
export const TONE_TEMPLATES: Record<1 | 2 | 3 | 4, number[]> = {
  1: [0, 0, 0, 0, 0],
  2: [-2.5, -2, -0.5, 1.5, 3.5],
  3: [0.5, -1.5, -2.5, -1, 1.5],
  4: [3.5, 2.5, 0.5, -2, -4.5],
};

export interface ToneGuess {
  tone: 1 | 2 | 3 | 4;
  /** 0-100, how closely the voice matched the expected tone's shape. */
  score: number;
  shape: number[];
}

function distance(shape: number[], template: number[]): number {
  let sum = 0;
  for (let i = 0; i < template.length; i++) {
    const v = shape[Math.round((i * (shape.length - 1)) / (template.length - 1))];
    sum += (v - template[i]) ** 2;
  }
  return Math.sqrt(sum / template.length);
}

/** Which tone the contour looks like, and a score against the expected tone. */
export function classifyTone(contour: (number | null)[], expected: 1 | 2 | 3 | 4): ToneGuess | null {
  const shape = normalisedShape(contour);
  if (!shape) return null;
  const tones = [1, 2, 3, 4] as const;
  const errors = tones.map((t) => distance(shape, TONE_TEMPLATES[t]));
  const tone = tones[errors.indexOf(Math.min(...errors))];
  const score = Math.max(0, Math.min(100, Math.round(100 - errors[expected - 1] * 22)));
  return { tone, score, shape };
}
