import { z } from "zod";
import { apiRequest } from "../api/client";
import { isoDateTime } from "../api/schemas";
import { wordSchema } from "./curriculumService";

const intervalsSchema = z.object({ again: z.string(), hard: z.string(), good: z.string(), easy: z.string() });

export const cardSchema = z.object({
  id: z.number().int(),
  word: wordSchema,
  ease: z.number(),
  interval_days: z.number().int(),
  repetitions: z.number().int(),
  lapses: z.number().int(),
  due_at: isoDateTime,
  is_new: z.boolean(),
  next_intervals: intervalsSchema,
});

const summarySchema = z.object({
  due_now: z.number().int(),
  due_today: z.number().int(),
  new_available: z.number().int(),
  total_cards: z.number().int(),
  reviewed_today: z.number().int(),
  level: z.number().int(),
  week: z.number().int(),
});

export type Card = z.output<typeof cardSchema>;
export type DeckSummary = z.output<typeof summarySchema>;
export type Rating = 1 | 2 | 3 | 4;
export const RATINGS: { value: Rating; key: "again" | "hard" | "good" | "easy"; label: string }[] = [
  { value: 1, key: "again", label: "Again" },
  { value: 2, key: "hard", label: "Hard" },
  { value: 3, key: "good", label: "Good" },
  { value: 4, key: "easy", label: "Easy" },
];

export const getDeckSummary = () => apiRequest("/cards/summary", { schema: summarySchema });
export const getNewWords = (limit = 4) => apiRequest(`/cards/new?limit=${limit}`, { schema: z.array(wordSchema) });
export const addCards = (wordIds: number[]) =>
  apiRequest("/cards", { method: "POST", body: { word_ids: wordIds }, schema: z.array(cardSchema) });
export const getDueCards = (limit = 100, aheadHours = 0) =>
  apiRequest(`/cards/due?limit=${limit}${aheadHours ? `&ahead_hours=${aheadHours}` : ""}`, { schema: z.array(cardSchema) });
export const reviewCard = (cardId: number, rating: Rating, durationMs: number) =>
  apiRequest(`/cards/${cardId}/review`, {
    method: "POST",
    body: { rating, duration_ms: Math.round(durationMs) },
    schema: cardSchema,
  });
export const removeCard = (cardId: number) => apiRequest(`/cards/${cardId}`, { method: "DELETE", schema: z.null() });
