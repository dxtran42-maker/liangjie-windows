import { z } from "zod";
import { apiRequest } from "../api/client";
import { isoDateTime } from "../api/schemas";

export type PracticeKind = "writing" | "grammar" | "tone" | "speech";

const attemptSchema = z.object({
  id: z.number().int(),
  kind: z.string(),
  item: z.string(),
  mode: z.string(),
  correct: z.boolean(),
  value: z.number().int(),
  expected: z.number().int(),
  at: isoDateTime,
});
const writingSummarySchema = z.object({
  characters_practised: z.number().int(),
  characters_from_memory: z.number().int(),
  target: z.number().int(),
  characters: z.array(z.object({
    character: z.string(), attempts: z.number().int(), best_mistakes: z.number().int(), from_memory: z.boolean(),
    best_score: z.number().int().nullable().default(null),
  })),
});
const drillSchema = z.object({
  id: z.string(),
  pattern_number: z.number().int().nullable(),
  pattern: z.string(),
  chinese: z.string(),
  pinyin: z.string(),
  english: z.string(),
  pieces: z.array(z.string()),
  shuffled: z.array(z.string()),
});
const patternScoreSchema = z.object({ item: z.string(), attempts: z.number().int(), correct: z.number().int() });
const toneItemSchema = z.object({ character: z.string(), pinyin: z.string(), tone: z.number().int().min(1).max(4), meaning: z.string() });
const toneStatsSchema = z.object({
  attempts: z.number().int(),
  correct: z.number().int(),
  confusion: z.record(z.string(), z.record(z.string(), z.number().int())),
});

export type WritingSummary = z.output<typeof writingSummarySchema>;
export type Drill = z.output<typeof drillSchema>;
export type ToneItem = z.output<typeof toneItemSchema>;
export type ToneStats = z.output<typeof toneStatsSchema>;

export const recordAttempt = (attempt: { kind: PracticeKind; item: string; mode?: string; correct?: boolean; value?: number; expected?: number }) =>
  apiRequest("/practice/attempts", { method: "POST", body: attempt, schema: attemptSchema });
export const getWritingSummary = () => apiRequest("/practice/writing/summary", { schema: writingSummarySchema });
export const getGrammarDrills = (allWeeks = false) =>
  apiRequest(`/practice/grammar/drills${allWeeks ? "?all_weeks=true" : ""}`, { schema: z.array(drillSchema) });
export const getGrammarSummary = () => apiRequest("/practice/grammar/summary", { schema: z.array(patternScoreSchema) });
export const getToneItems = (count = 12) => apiRequest(`/practice/tones/items?count=${count}`, { schema: z.array(toneItemSchema) });
export const getToneStats = () => apiRequest("/practice/tones/summary", { schema: toneStatsSchema });

/** True when the learner's order matches the sentence (pieces may repeat, so compare text). */
export function isCorrectOrder(answer: string[], pieces: string[]): boolean {
  return answer.join("") === pieces.join("");
}

const writingScoreSchema = z.object({
  attempt_id: z.number().int(),
  score: z.number().int(),
  strokes: z.array(z.object({ stroke: z.number().int(), distance: z.number().nullable(), score: z.number().int() })),
  from_memory: z.boolean(),
});
export type WritingScore = z.output<typeof writingScoreSchema>;

/** The server scores the drawn strokes against the character's stroke skeletons and records the attempt. */
export const scoreWriting = (character: string, mode: "trace" | "memory", mistakes: number, strokes: [number, number][][]) =>
  apiRequest("/practice/writing/score", { method: "POST", body: { character, mode, mistakes, strokes }, schema: writingScoreSchema });
