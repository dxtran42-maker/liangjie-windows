import { z } from "zod";
import { apiRequest } from "../api/client";

export const dictionaryEntrySchema = z.object({
  simplified: z.string(),
  traditional: z.string(),
  pinyin: z.string(),
  pinyin_numbered: z.string(),
  tones: z.array(z.number().int()),
  meanings: z.array(z.string()),
  word_id: z.number().int().nullable(),
  app_level: z.number().int().nullable(),
  in_deck: z.boolean(),
});
const tokenSchema = z.object({ text: z.string(), is_word: z.boolean(), entries: z.array(dictionaryEntrySchema) });
const strokeSchema = z.object({
  character: z.string(),
  strokes: z.array(z.string()),
  medians: z.array(z.array(z.array(z.number()))),
  radStrokes: z.array(z.number()).nullable().optional(),
});
const readingSummarySchema = z.object({
  id: z.string(),
  source: z.enum(["course", "ai"]).default("course"),
  level: z.number().int(),
  week: z.number().int(),
  title: z.string(),
  english_title: z.string(),
  characters: z.number().int(),
  unlocked: z.boolean(),
});
const readingSchema = readingSummarySchema.extend({ text: z.string(), english: z.string() });

export type DictionaryEntry = z.output<typeof dictionaryEntrySchema>;
export type TextToken = z.output<typeof tokenSchema>;
export type StrokeData = z.output<typeof strokeSchema>;
export type ReadingSummary = z.output<typeof readingSummarySchema>;
export type Reading = z.output<typeof readingSchema>;

export const searchDictionary = (q: string, limit = 30) =>
  apiRequest(`/dictionary?q=${encodeURIComponent(q)}&limit=${limit}`, { schema: z.array(dictionaryEntrySchema) });
export const segmentText = (text: string) =>
  apiRequest("/text/segment", { method: "POST", body: { text }, schema: z.array(tokenSchema) });
export const getReadings = () => apiRequest("/readings", { schema: z.array(readingSummarySchema) });
export const getReading = (id: string) => apiRequest(`/readings/${encodeURIComponent(id)}`, { schema: readingSchema });

const strokeCache = new Map<string, Promise<StrokeData>>();
/** Stroke data rarely changes, so each character is fetched once per run. */
export function getStrokes(character: string): Promise<StrokeData> {
  let pending = strokeCache.get(character);
  if (!pending) {
    pending = apiRequest(`/strokes/${encodeURIComponent(character)}`, { schema: strokeSchema });
    pending.catch(() => strokeCache.delete(character));
    strokeCache.set(character, pending);
  }
  return pending;
}

/** The AI tutor writes a new graded story for the learner's level and week (local model or Gemini). */
export const generateStory = (topic: string) =>
  apiRequest("/readings/generate", { method: "POST", body: { topic }, schema: readingSchema, timeoutMs: 300_000 });
export const deleteStory = (id: string) => apiRequest(`/readings/${encodeURIComponent(id)}`, { method: "DELETE", schema: z.null() });
