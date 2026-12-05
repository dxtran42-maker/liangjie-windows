import { z } from "zod";
import { apiRequest } from "../api/client";
import { isoDateTime } from "../api/schemas";

const blockSchema = z.object({
  kind: z.string(),
  title: z.string(),
  detail: z.string(),
  minutes: z.number().int(),
  seconds_spent: z.number().int(),
  done: z.boolean(),
});
const sessionSchema = z.object({
  id: z.number().int(),
  day: z.iso.date(),
  level: z.number().int(),
  week: z.number().int(),
  blocks: z.array(blockSchema),
  started_at: isoDateTime,
  finished_at: isoDateTime.nullable(),
  minutes_planned: z.number().int(),
  minutes_spent: z.number().int(),
});
const dayStatsSchema = z.object({
  day: z.iso.date(),
  minutes: z.number().int(),
  blocks_done: z.number().int(),
  blocks_total: z.number().int(),
  reviews: z.number().int(),
});
const summarySchema = z.object({
  level: z.number().int(),
  week: z.number().int(),
  weeks_in_level: z.number().int(),
  streak: z.number().int(),
  days_studied: z.number().int(),
  minutes_total: z.number().int(),
  minutes_this_week: z.number().int(),
  reviews_total: z.number().int(),
  words: z.array(z.object({ level: z.number().int(), in_deck: z.number().int(), learned: z.number().int(), total: z.number().int() })),
  next_checkpoint_week: z.number().int().nullable(),
});
const weekProgressSchema = z.object({ week: z.number().int(), words_total: z.number().int(), words_in_deck: z.number().int() });
const weeklySchema = z.object({
  level: z.number().int(),
  week: z.number().int(),
  items: z.array(z.string()),
  checked: z.array(z.number().int()),
  note: z.string(),
  days_studied: z.number().int(),
  minutes: z.number().int(),
  reviews: z.number().int(),
  new_cards: z.number().int(),
});

export type StudyBlock = z.output<typeof blockSchema>;
export type StudySession = z.output<typeof sessionSchema>;
export type DayStats = z.output<typeof dayStatsSchema>;
export type ProgressSummary = z.output<typeof summarySchema>;
export type WeekProgress = z.output<typeof weekProgressSchema>;
export type WeeklyReview = z.output<typeof weeklySchema>;

export const startToday = () => apiRequest("/sessions/today", { method: "POST", schema: sessionSchema });
export const updateBlock = (sessionId: number, index: number, patch: { seconds_spent?: number; done?: boolean }) =>
  apiRequest(`/sessions/${sessionId}/blocks/${index}`, { method: "PATCH", body: patch, schema: sessionSchema });
export const getCalendar = (start: string, end: string) =>
  apiRequest(`/progress/calendar?start=${start}&end=${end}`, { schema: z.array(dayStatsSchema) });
export const getProgressSummary = () => apiRequest("/progress/summary", { schema: summarySchema });
export const getLevelProgress = (level: number) => apiRequest(`/progress/levels/${level}`, { schema: z.array(weekProgressSchema) });
export const getWeeklyReview = (level: number, week: number) =>
  apiRequest(`/progress/weekly/${level}/${week}`, { schema: weeklySchema });
export const saveWeeklyReview = (level: number, week: number, checked: number[], note: string) =>
  apiRequest(`/progress/weekly/${level}/${week}`, { method: "PUT", body: { checked, note }, schema: weeklySchema });

/** Local date as YYYY-MM-DD (not UTC, so late-evening study counts for today). */
export function localDay(date = new Date()): string {
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
}

/** First block not yet done, or the last block when all are done. */
export function firstOpenBlock(blocks: StudyBlock[]): number {
  const open = blocks.findIndex((b) => !b.done);
  return open === -1 ? Math.max(0, blocks.length - 1) : open;
}

/** "9:05" style countdown; negative time shows as overtime "+1:10". */
export function formatClock(seconds: number): string {
  const sign = seconds < 0 ? "+" : "";
  const s = Math.abs(Math.round(seconds));
  return `${sign}${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
}
