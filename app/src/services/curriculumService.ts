import { z } from "zod";
import { apiRequest } from "../api/client";

export const levelSchema = z.object({
  number: z.number().int(),
  name: z.string(),
  hsk: z.string(),
  cefr: z.string(),
  words: z.number().int(),
  recognise: z.number().int(),
  handwrite: z.number().int(),
  weeks: z.number().int(),
  daily_minutes: z.number().int(),
  finish_line: z.string(),
});

const routineBlockSchema = z.object({ kind: z.string(), minutes: z.number().int(), title: z.string(), detail: z.string() });
const weekSchema = z.object({
  level: z.number().int(),
  week: z.number().int(),
  theme: z.string(),
  grammar: z.string(),
  produce: z.string(),
  checkpoint: z.boolean(),
});
const grammarSchema = z.object({
  number: z.number().int(),
  pattern: z.string(),
  example: z.string(),
  pinyin: z.string(),
  meaning: z.string(),
  week: z.number().int(),
});
const dialogueSchema = z.object({
  number: z.number().int(),
  title: z.string(),
  week: z.number().int(),
  lines: z.array(z.object({ speaker: z.string(), chinese: z.string(), pinyin: z.string(), english: z.string() })),
});
const checkpointSchema = z.object({ week: z.number().int(), task: z.string(), pass_mark: z.string() });
export const wordSchema = z.object({
  id: z.number().int(),
  simplified: z.string(),
  traditional: z.string(),
  pinyin: z.string(),
  tones: z.array(z.number().int().min(1).max(5)),
  meaning: z.string(),
  pos: z.string(),
  hsk_level: z.string(),
  app_level: z.number().int(),
  intro_week: z.number().int(),
  reviewed: z.boolean(),
});

const levelDetailSchema = z.object({
  level: levelSchema,
  routine: z.array(routineBlockSchema),
  weeks: z.array(weekSchema),
  grammar: z.array(grammarSchema),
  dialogues: z.array(dialogueSchema),
  checkpoints: z.array(checkpointSchema),
  weekly_checklist: z.array(z.string()),
});
const weekDetailSchema = z.object({
  week: weekSchema,
  words: z.array(wordSchema),
  grammar: z.array(grammarSchema),
  dialogues: z.array(dialogueSchema),
  checkpoint: checkpointSchema.nullable(),
});
const wordPageSchema = z.object({ total: z.number().int(), items: z.array(wordSchema) });

export type Level = z.output<typeof levelSchema>;
export type LevelDetail = z.output<typeof levelDetailSchema>;
export type WeekDetail = z.output<typeof weekDetailSchema>;
export type Word = z.output<typeof wordSchema>;
export type WordPage = z.output<typeof wordPageSchema>;

export const getLevels = () => apiRequest("/curriculum/levels", { schema: z.array(levelSchema) });
export const getLevel = (level: number) => apiRequest(`/curriculum/levels/${level}`, { schema: levelDetailSchema });
export const getWeek = (level: number, week: number) =>
  apiRequest(`/curriculum/levels/${level}/weeks/${week}`, { schema: weekDetailSchema });

export interface WordQuery {
  level?: number;
  weekFrom?: number;
  weekTo?: number;
  q?: string;
  limit?: number;
  offset?: number;
}

export function searchWords(query: WordQuery): Promise<WordPage> {
  const params = new URLSearchParams();
  if (query.level !== undefined) params.set("level", String(query.level));
  if (query.weekFrom !== undefined) params.set("week_from", String(query.weekFrom));
  if (query.weekTo !== undefined) params.set("week_to", String(query.weekTo));
  if (query.q) params.set("q", query.q);
  if (query.limit !== undefined) params.set("limit", String(query.limit));
  if (query.offset !== undefined) params.set("offset", String(query.offset));
  return apiRequest(`/vocabulary?${params.toString()}`, { schema: wordPageSchema });
}

/**
 * Which course week a learner is in, counting whole weeks from their start
 * date (week 1 is the first seven days). Clamped to the level's length.
 */
export function currentWeek(startDate: string | null, totalWeeks: number, today = new Date()): number {
  if (!startDate) return 1;
  const [y, m, d] = startDate.split("-").map(Number);
  const start = Date.UTC(y, m - 1, d);
  const now = Date.UTC(today.getFullYear(), today.getMonth(), today.getDate());
  const week = Math.floor((now - start) / (7 * 24 * 3600 * 1000)) + 1;
  return Math.min(Math.max(week, 1), totalWeeks);
}
