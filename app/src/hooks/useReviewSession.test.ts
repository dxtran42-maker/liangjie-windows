import { describe, expect, it } from "vitest";
import type { Card } from "../services/cardsService";
import { nextQueue } from "./useReviewSession";

const card = (id: number) => ({ id }) as Card;

describe("nextQueue", () => {
  it("drops a card rated Good and requeues one rated Again at the end", () => {
    const queue = [card(1), card(2), card(3)];
    expect(nextQueue(queue, card(1), 3, card(1)).map((c) => c.id)).toEqual([2, 3]);
    expect(nextQueue(queue, card(1), 1, card(1)).map((c) => c.id)).toEqual([2, 3, 1]);
  });
});
