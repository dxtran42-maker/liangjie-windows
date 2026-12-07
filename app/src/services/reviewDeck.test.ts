import { describe, expect, it } from "vitest";
import { setFetchImplementation } from "../api/client";
import { createReviewDeck, dueFromDeck, queuedReviews, type QueuedReview } from "./reviewDeck";
import type { Card } from "./cardsService";

function memoryStore() {
  const data = new Map<string, string>();
  return {
    getItem: (k: string) => data.get(k) ?? null,
    setItem: (k: string, v: string) => void data.set(k, v),
    removeItem: (k: string) => void data.delete(k),
  };
}

const word = (id: number, simplified: string) => ({
  id, simplified, traditional: simplified, pinyin: "x", tones: [1], meaning: "m", pos: "", hsk_level: "1", app_level: 1, intro_week: 1, reviewed: false,
});
const card = (id: number, simplified: string, due: string) => ({
  id, word: word(id, simplified), ease: 2.5, interval_days: 0, repetitions: 0, lapses: 0, due_at: due, is_new: true,
  next_intervals: { again: "10 min", hard: "1 d", good: "1 d", easy: "4 d" },
});

const NOW = new Date("2026-12-07T12:00:00Z");
const DECK = [card(1, "你好", "2026-12-07T08:00:00Z"), card(2, "爱", "2026-12-07T11:00:00Z"), card(3, "吧", "2026-12-08T09:00:00Z")];

type Handler = (url: string, init?: RequestInit) => Response;
function server(handler: Handler) {
  setFetchImplementation(async (url, init) => handler(String(url), init));
}
const offline: Handler = () => {
  throw new TypeError("Failed to fetch");
};

describe("the phone's offline review deck", () => {
  it("keeps three days of cards and serves the due ones while offline", async () => {
    const store = memoryStore();
    const deck = createReviewDeck(store, () => NOW);
    let asked = "";
    server((url) => {
      asked = url;
      return Response.json(DECK);
    });
    expect((await deck.getDueCards()).map((c) => c.id)).toEqual([1, 2]);
    expect(asked).toContain("ahead_hours=72");

    server(offline);
    const later = createReviewDeck(store, () => new Date("2026-12-08T10:00:00Z"));
    expect((await later.getDueCards()).map((c) => c.id)).toEqual([1, 2, 3]); // tomorrow's card is due by then
  });

  it("queues a review made offline with its time and a unique id, then sends it once", async () => {
    const store = memoryStore();
    const deck = createReviewDeck(store, () => NOW);
    server(() => Response.json(DECK));
    const [first] = await deck.getDueCards();

    server(offline);
    const result = await deck.reviewCard(first, 3, 1500.4);
    expect(result.id).toBe(1);
    const queue = queuedReviews(store);
    expect(queue).toHaveLength(1);
    expect(queue[0]).toMatchObject({ type: "review", word: "你好", rating: 3, duration_ms: 1500, reviewed_at: NOW.toISOString(), card_id: 1 });
    expect(queue[0].key).toMatch(/^[0-9a-f-]{36}$/);
    // Still offline: the reviewed card is gone from today's deck on the phone.
    expect((await deck.getDueCards()).map((c) => c.id)).toEqual([2]);

    const sent: unknown[] = [];
    server((url, init) => {
      if (url.endsWith("/sync")) {
        sent.push(JSON.parse(String(init?.body)));
        return Response.json({ cursor: 0, more: false, changes: [], applied: 1, server_time: NOW.toISOString() });
      }
      return Response.json(DECK.slice(1));
    });
    expect((await deck.getDueCards()).map((c) => c.id)).toEqual([2]);
    expect(sent).toEqual([{ cursor: 0, pull: false, changes: [{ type: "review", key: queue[0].key, word: "你好", rating: 3, duration_ms: 1500, reviewed_at: NOW.toISOString() }] }]);
    expect(queuedReviews(store)).toEqual([]);
  });

  it("sends straight away when online and nothing is waiting", async () => {
    const store = memoryStore();
    const deck = createReviewDeck(store, () => NOW);
    let posted = "";
    server((url) => {
      posted = url;
      return Response.json({ ...DECK[0], interval_days: 1, is_new: false });
    });
    const updated = await deck.reviewCard(DECK[0] as unknown as Card, 3, 900);
    expect(posted).toMatch(/\/cards\/1\/review$/);
    expect(updated.interval_days).toBe(1);
    expect(queuedReviews(store)).toEqual([]);
  });

  it("filters due cards and leaves out those reviewed offline", () => {
    const cards = DECK.map((c) => ({ ...c, due_at: new Date(c.due_at) })) as unknown as Card[];
    const queue = [{ card_id: 2 } as QueuedReview];
    expect(dueFromDeck(cards, queue, NOW, 10).map((c) => c.id)).toEqual([1]);
  });
});
