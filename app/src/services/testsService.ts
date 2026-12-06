import { z } from "zod";
import { apiRequest } from "../api/client";
import { isoDateTime } from "../api/schemas";

const statusSchema = z.object({
  level: z.number().int(),
  week: z.number().int(),
  task: z.string(),
  pass_mark: z.string(),
  available: z.boolean(),
  attempts: z.number().int(),
  best_score: z.number().int().nullable(),
  passed: z.boolean(),
  last_at: isoDateTime.nullable(),
});
const paperSchema = z.object({
  level: z.number().int(),
  week: z.number().int(),
  seed: z.number().int(),
  task: z.string(),
  pass_mark: z.string(),
  words: z.array(z.object({ simplified: z.string(), pinyin: z.string(), options: z.array(z.string()) })),
  tones: z.array(z.object({ character: z.string(), pinyin: z.string(), meaning: z.string() })),
  sentences: z.array(z.object({ english: z.string(), shuffled: z.array(z.string()) })),
});
const resultSchema = z.object({
  id: z.number().int(),
  level: z.number().int(),
  week: z.number().int(),
  score: z.number().int(),
  words_right: z.number().int(),
  words_total: z.number().int(),
  tones_right: z.number().int(),
  tones_total: z.number().int(),
  sentences_right: z.number().int(),
  sentences_total: z.number().int(),
  self_passed: z.boolean(),
  passed: z.boolean(),
  missed_words: z.array(z.string()),
  at: isoDateTime,
});

export type CheckpointStatus = z.output<typeof statusSchema>;
export type Paper = z.output<typeof paperSchema>;
export type TestResult = z.output<typeof resultSchema>;
export interface TestAnswers {
  seed: number;
  words: number[];
  tones: number[];
  sentences: string[][];
  self_passed: boolean;
}

export const getCheckpoints = () => apiRequest("/tests", { schema: z.array(statusSchema) });
export const getPaper = (level: number, week: number) => apiRequest(`/tests/${level}/${week}/paper`, { schema: paperSchema });
export const submitTest = (level: number, week: number, answers: TestAnswers) =>
  apiRequest(`/tests/${level}/${week}/submit`, { method: "POST", body: answers, schema: resultSchema });

export const PASS_PERCENT = 80;

/** Test sections in order; the spoken task comes last. */
export type Section = "words" | "tones" | "sentences" | "task";
export function nextSection(paper: Paper, current: Section | null): Section {
  const order: Section[] = ["words", "tones", "sentences", "task"];
  const start = current ? order.indexOf(current) + 1 : 0;
  for (const s of order.slice(start)) {
    if (s === "task" || paper[s].length > 0) return s;
  }
  return "task";
}
