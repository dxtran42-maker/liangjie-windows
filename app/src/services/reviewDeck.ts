/**
 * Flashcards that keep working with no signal (the phone app).
 *
 * When online the phone keeps a copy of every card due in the next three days.
 * A review that can't be sent is queued with its time and a unique id, the card
 * leaves today's deck on the phone, and the queue goes up with the next
 * connection. The server merges it like any other device's reviews, so a
 * review is never lost or counted twice. The desktop app talks to the server
 * on the PC directly and never needs this.
 */
import { z } from "zod";
import { apiRequest } from "../api/client";
import { IS_WEB } from "../api/config";
import { NetworkError } from "../api/errors";
import { cardSchema, getDueCards as fetchDue, reviewCard as sendReview, type Card, type Rating } from "./cardsService";

const DECK_KEY = "liangjie.deck";
const QUEUE_KEY = "liangjie.reviewQueue";
const AHEAD_HOURS = 72;

export interface QueuedReview {
  type: "review";
  key: string; // unique id, so a resend is never counted twice
  word: string;
  rating: Rating;
  duration_ms: number;
  reviewed_at: string;
  card_id: number;
}

type Store = Pick<Storage, "getItem" | "setItem" | "removeItem">;

const deckSchema = z.object({ saved_at: z.string(), cards: z.array(z.unknown()) });

function read<T>(store: Store | undefined, key: string, fallback: T): T {
  try {
    const raw = store?.getItem(key);
    return raw ? (JSON.parse(raw) as T) : fallback;
  } catch {
    return fallback;
  }
}

function write(store: Store | undefined, key: string, value: unknown): void {
  try {
    store?.setItem(key, JSON.stringify(value));
  } catch {
    // Storage full or blocked: the phone simply keeps less offline.
  }
}

export function queuedReviews(store: Store | undefined = globalThis.localStorage): QueuedReview[] {
  return read<QueuedReview[]>(store, QUEUE_KEY, []);
}

/** Cards due by `now` from a saved deck, leaving out any already reviewed offline. */
export function dueFromDeck(cards: Card[], queue: QueuedReview[], now: Date, limit: number): Card[] {
  const done = new Set(queue.map((q) => q.card_id));
  return cards.filter((c) => c.due_at.getTime() <= now.getTime() && !done.has(c.id)).slice(0, limit);
}

export function newUid(): string {
  if (globalThis.crypto && "randomUUID" in globalThis.crypto) return globalThis.crypto.randomUUID();
  return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, (ch) => {
    const r = (Math.random() * 16) | 0;
    return (ch === "x" ? r : (r & 0x3) | 0x8).toString(16);
  });
}

/** Sends queued reviews; keeps them if the server can't be reached. Returns how many went up. */
export async function flushQueue(store: Store | undefined = globalThis.localStorage): Promise<number> {
  const queue = queuedReviews(store);
  if (queue.length === 0) return 0;
  const changes = queue.map(({ card_id: _card, ...change }) => change);
  await apiRequest("/sync", {
    method: "POST",
    body: { cursor: 0, changes, pull: false },
    schema: z.object({ applied: z.number().int() }).passthrough(),
    timeoutMs: 90_000,
  });
  // Only drop what was sent: a review queued meanwhile stays.
  const sent = new Set(queue.map((q) => q.key));
  write(store, QUEUE_KEY, queuedReviews(store).filter((q) => !sent.has(q.key)));
  return queue.length;
}

export function createReviewDeck(store: Store | undefined = globalThis.localStorage, now: () => Date = () => new Date()) {
  return {
    async getDueCards(limit = 100): Promise<Card[]> {
      try {
        await flushQueue(store).catch((error: unknown) => {
          if (!(error instanceof NetworkError)) throw error;
        });
        const cards = await fetchDue(500, AHEAD_HOURS);
        write(store, DECK_KEY, { saved_at: now().toISOString(), cards: cards.map((c) => ({ ...c, due_at: c.due_at.toISOString() })) });
        return dueFromDeck(cards, queuedReviews(store), now(), limit);
      } catch (error) {
        if (!(error instanceof NetworkError)) throw error;
        const saved = deckSchema.safeParse(read(store, DECK_KEY, null));
        if (!saved.success) throw error;
        const cards = saved.data.cards.flatMap((c) => {
          const parsed = cardSchema.safeParse(c);
          return parsed.success ? [parsed.data] : [];
        });
        return dueFromDeck(cards, queuedReviews(store), now(), limit);
      }
    },

    async reviewCard(card: Card, rating: Rating, durationMs: number): Promise<Card> {
      if (queuedReviews(store).length === 0) {
        try {
          return await sendReview(card.id, rating, durationMs);
        } catch (error) {
          if (!(error instanceof NetworkError)) throw error;
        }
      }
      // Offline (or older reviews still waiting, which must go first): queue this one.
      const queued: QueuedReview = {
        type: "review", key: newUid(), word: card.word.simplified, rating, duration_ms: Math.round(durationMs),
        reviewed_at: now().toISOString(), card_id: card.id,
      };
      write(store, QUEUE_KEY, [...queuedReviews(store), queued]);
      void flushQueue(store).catch(() => undefined);
      return { ...card, is_new: false };
    },
  };
}

const deck = createReviewDeck();

/** Due cards: straight from the server on the PC; with the offline copy on the phone. */
export const getDueCards = (limit = 100): Promise<Card[]> => (IS_WEB ? deck.getDueCards(limit) : fetchDue(limit));

/** Send a rating: straight to the server on the PC; queued when offline on the phone. */
export const reviewCard = (card: Card, rating: Rating, durationMs: number): Promise<Card> =>
  IS_WEB ? deck.reviewCard(card, rating, durationMs) : sendReview(card.id, rating, durationMs);

if (IS_WEB && typeof window !== "undefined") {
  window.addEventListener("online", () => void flushQueue().catch(() => undefined));
}
