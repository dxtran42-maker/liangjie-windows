import { describe, expect, it } from "vitest";
import { nextSection, type Paper } from "./testsService";

const paper = (sentences: number): Paper => ({
  level: 1, week: 4, seed: 1, task: "", pass_mark: "",
  words: [{ simplified: "你", pinyin: "nǐ", options: ["you", "a", "b", "c"] }],
  tones: [{ character: "妈", pinyin: "mā", meaning: "mother" }],
  sentences: Array.from({ length: sentences }, () => ({ english: "x", shuffled: ["a", "b"] })),
});

describe("nextSection", () => {
  it("walks words, tones, sentences, task and skips empty parts", () => {
    expect(nextSection(paper(1), null)).toBe("words");
    expect(nextSection(paper(1), "tones")).toBe("sentences");
    expect(nextSection(paper(0), "tones")).toBe("task");
    expect(nextSection(paper(0), "task")).toBe("task");
  });
});
