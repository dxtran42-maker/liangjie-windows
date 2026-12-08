/**
 * Review session logic (the Review screen's view model): loads due cards,
 * reveals answers, sends ratings, and brings "Again" cards back at the end of
 * the queue so they are seen once more before the session ends.
 */
import { useCallback, useEffect, useRef, useState } from "react";
import { friendlyMessage } from "../api/errors";
import type { Card, Rating } from "../services/cardsService";
import { getDueCards, reviewCard } from "../services/reviewDeck";

export interface ReviewState {
  status: "loading" | "reviewing" | "done" | "error";
  queue: Card[];
  current: Card | null;
  revealed: boolean;
  reviewed: number;
  again: number;
  total: number;
  error: string | null;
  lastRating: Rating | null;
}

export function nextQueue(queue: Card[], rated: Card, rating: Rating, updated: Card): Card[] {
  const rest = queue.filter((c) => c.id !== rated.id);
  return rating === 1 ? [...rest, updated] : rest;
}

export function useReviewSession() {
  const [state, setState] = useState<ReviewState>({
    status: "loading", queue: [], current: null, revealed: false, reviewed: 0, again: 0, total: 0, error: null, lastRating: null,
  });
  const shownAt = useRef(performance.now());
  const busy = useRef(false);

  const load = useCallback(async () => {
    setState((s) => ({ ...s, status: "loading", error: null }));
    try {
      const cards = await getDueCards(200);
      shownAt.current = performance.now();
      setState({
        status: cards.length ? "reviewing" : "done", queue: cards, current: cards[0] ?? null, revealed: false,
        reviewed: 0, again: 0, total: cards.length, error: null, lastRating: null,
      });
    } catch (error) {
      setState((s) => ({ ...s, status: "error", error: friendlyMessage(error) }));
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const reveal = useCallback(() => setState((s) => (s.current ? { ...s, revealed: true } : s)), []);

  const rate = useCallback(async (rating: Rating) => {
    const card = state.current;
    if (!card || !state.revealed || busy.current) return;
    busy.current = true;
    try {
      const updated = await reviewCard(card, rating, performance.now() - shownAt.current);
      const queue = nextQueue(state.queue, card, rating, updated);
      shownAt.current = performance.now();
      setState((s) => ({
        ...s,
        queue,
        current: queue[0] ?? null,
        revealed: false,
        reviewed: s.reviewed + 1,
        again: s.again + (rating === 1 ? 1 : 0),
        status: queue.length ? "reviewing" : "done",
        lastRating: rating,
      }));
    } catch (error) {
      setState((s) => ({ ...s, error: friendlyMessage(error) }));
    } finally {
      busy.current = false;
    }
  }, [state]);

  return { state, reveal, rate, reload: load };
}
