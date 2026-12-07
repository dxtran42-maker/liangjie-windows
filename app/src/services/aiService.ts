/** Which AI the tutor uses (the free model on this PC through Ollama, or Gemini), and example sentences. */
import { z } from "zod";
import { apiRequest } from "../api/client";
import { HttpStatusError } from "../api/errors";

const statusSchema = z.object({
  has_key: z.boolean(),
  key_hint: z.string().nullable(),
  model: z.string(),
  models: z.array(z.string()),
  daily_limit: z.number().int(),
  used_today: z.number().int(),
  provider: z.enum(["auto", "local", "gemini"]),
  local_model: z.string(),
});
const pullSchema = z.object({
  model: z.string(), running: z.boolean(), status: z.string(), done: z.number(), total: z.number(), error: z.string().nullable(),
});
const localSchema = z.object({
  running: z.boolean(),
  download_page: z.string(),
  ram_gb: z.number(),
  gpu: z.string().nullable(),
  vram_gb: z.number(),
  recommended: z.string(),
  chosen: z.string(),
  chosen_installed: z.boolean(),
  installed: z.array(z.string()),
  choices: z.array(z.object({ tag: z.string(), label: z.string(), download: z.string(), needs: z.string(), installed: z.boolean() })),
  pull: pullSchema.nullable(),
});
const fillSchema = z.object({ running: z.boolean(), added: z.number().int(), remaining: z.number().int(), error: z.string().nullable() });
const exampleSchema = z.object({
  id: z.number().int(),
  chinese: z.string(),
  pinyin: z.string(),
  english: z.string(),
  source: z.string(),
  reviewed: z.boolean(),
  highlight: z.tuple([z.number().int(), z.number().int()]).nullable(),
});
const examplesSchema = z.object({ examples: z.record(z.string(), z.array(exampleSchema)), note: z.string().nullable() });

export type AiStatus = z.output<typeof statusSchema>;
export type Example = z.output<typeof exampleSchema>;
export type LocalStatus = z.output<typeof localSchema>;
export type FillState = z.output<typeof fillSchema>;
export type ExamplesResult = z.output<typeof examplesSchema>;

export const getAiStatus = () => apiRequest("/ai/status", { schema: statusSchema });
export const saveAiKey = (key: string) => apiRequest("/ai/key", { method: "PUT", body: { key }, schema: statusSchema });
export const removeAiKey = () => apiRequest("/ai/key", { method: "DELETE", schema: z.null() });
export const checkAiKey = () =>
  apiRequest("/ai/check", { method: "POST", schema: z.object({ reply: z.string(), provider: z.string() }), timeoutMs: 240_000 });

/** Ollama on this PC: running or not, what the PC can manage, downloaded models and download progress. */
export const getLocalStatus = () => apiRequest("/ai/local", { schema: localSchema, timeoutMs: 20_000 });
export const pullLocalModel = (model: string) => apiRequest("/ai/local/pull", { method: "POST", body: { model }, schema: pullSchema });
/** Filling in example sentences for words without any, with the model on this PC, in the background. */
export const getFillState = () => apiRequest("/examples/fill", { schema: fillSchema });
export const setFill = (run: boolean) => apiRequest("/examples/fill", { method: "POST", body: { run }, schema: fillSchema });

/** "1.2 of 3.4 GB" for a download in progress. */
export function downloadProgress(done: number, total: number): string {
  const gb = (bytes: number) => (bytes / 1024 ** 3).toFixed(1);
  return total > 0 ? `${gb(done)} of ${gb(total)} GB` : "starting…";
}

/** Sentences for up to 30 words; with generate, the AI tutor writes them for words that have none (one request). */
export const getExamples = (words: string[], generate = false) =>
  apiRequest("/examples", { method: "POST", body: { words, generate }, schema: examplesSchema, timeoutMs: generate ? 240_000 : 15_000 });

/** True when the server says AI features need a key first (the app then offers its offline alternative). */
export const needsKey = (error: unknown) => error instanceof HttpStatusError && error.status === 409;

/** Splits a sentence around the highlighted word, for display. */
export function splitHighlight(example: Pick<Example, "chinese" | "highlight">): [string, string, string] {
  if (!example.highlight) return [example.chinese, "", ""];
  const [start, end] = example.highlight;
  const chars = [...example.chinese];
  // Offsets are counted in characters (Python string indexes), so slice by code points.
  return [chars.slice(0, start).join(""), chars.slice(start, end).join(""), chars.slice(end).join("")];
}

/** Opens a web page in the default browser (desktop app); falls back to a new tab in a plain browser. */
export async function openWebPage(url: string): Promise<void> {
  try {
    const { openUrl } = await import("@tauri-apps/plugin-opener");
    await openUrl(url);
  } catch {
    window.open(url, "_blank", "noopener");
  }
}
