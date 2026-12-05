/**
 * Speaks Chinese text. First choice is the server's natural online voice
 * (edge-tts, cached on disk); if that fails, the Windows voice on this PC
 * speaks instead (spec rule: local fallbacks). Windows needs the Chinese
 * (Simplified) speech pack for the fallback; Settings > Time & language >
 * Speech adds it.
 */
import { apiRequestBinary } from "../api/client";

export type Speed = "normal" | "slow";
export type VoiceSource = "online" | "windows" | "none";

const urlCache = new Map<string, string>();
let current: HTMLAudioElement | null = null;

export interface SpeakDeps {
  fetchAudio: (text: string, speed: Speed) => Promise<Blob>;
  playUrl: (url: string) => Promise<void>;
  speakLocally: (text: string, speed: Speed) => Promise<boolean>;
  makeUrl: (blob: Blob) => string;
}

const browserDeps: SpeakDeps = {
  fetchAudio: (text, speed) =>
    apiRequestBinary(`/tts?text=${encodeURIComponent(text)}&speed=${speed}`, { expectType: "audio/mpeg", timeoutMs: 20_000 }),
  /** Resolves when the clip has finished playing. */
  playUrl: (url) =>
    new Promise<void>((resolve, reject) => {
      current?.pause();
      const audio = new Audio(url);
      current = audio;
      audio.onended = () => resolve();
      audio.onpause = () => resolve();
      audio.onerror = () => reject(new Error("audio could not play"));
      audio.play().catch(reject);
    }),
  makeUrl: (blob) => URL.createObjectURL(blob),
  speakLocally: (text, speed) =>
    new Promise((resolve) => {
      const synth = globalThis.speechSynthesis;
      if (!synth) return resolve(false);
      const voice = synth.getVoices().find((v) => v.lang.toLowerCase().startsWith("zh"));
      const utterance = new SpeechSynthesisUtterance(text);
      utterance.lang = "zh-CN";
      if (voice) utterance.voice = voice;
      utterance.rate = speed === "slow" ? 0.6 : 0.9;
      utterance.onend = () => resolve(true);
      utterance.onerror = () => resolve(false);
      synth.cancel();
      synth.speak(utterance);
    }),
};

let deps = browserDeps;
/** Tests swap these out. */
export function setAudioDeps(next: Partial<SpeakDeps>): void {
  deps = { ...browserDeps, ...next };
}

/** Stops whatever is playing. */
export function stopSpeaking(): void {
  current?.pause();
  globalThis.speechSynthesis?.cancel();
}

/** Speaks and resolves once the speech has finished. */
export async function speak(text: string, speed: Speed = "normal"): Promise<VoiceSource> {
  const key = `${speed}|${text}`;
  try {
    let url = urlCache.get(key);
    if (!url) {
      url = deps.makeUrl(await deps.fetchAudio(text, speed));
      urlCache.set(key, url);
    }
    await deps.playUrl(url);
    return "online";
  } catch {
    return (await deps.speakLocally(text, speed)) ? "windows" : "none";
  }
}
