/** Gemini key, AI usage, and example sentences (server endpoints /ai and /examples). */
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
});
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
export type ExamplesResult = z.output<typeof examplesSchema>;

export const getAiStatus = () => apiRequest("/ai/status", { schema: statusSchema });
export const saveAiKey = (key: string) => apiRequest("/ai/key", { method: "PUT", body: { key }, schema: statusSchema });
export const removeAiKey = () => apiRequest("/ai/key", { method: "DELETE", schema: z.null() });
export const checkAiKey = () => apiRequest("/ai/check", { method: "POST", schema: z.object({ reply: z.string() }), timeoutMs: 60_000 });

/** Sentences for up to 30 words; with generate, Gemini writes them for words that have none (one request). */
export const getExamples = (words: string[], generate = false) =>
  apiRequest("/examples", { method: "POST", body: { words, generate }, schema: examplesSchema, timeoutMs: generate ? 90_000 : 15_000 });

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
