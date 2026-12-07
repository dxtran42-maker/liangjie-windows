import { describe, expect, it } from "vitest";
import { splitHighlight } from "./aiService";

describe("splitHighlight", () => {
  it("splits around the word", () => {
    expect(splitHighlight({ chinese: "我想吃面条。", highlight: [2, 3] })).toEqual(["我想", "吃", "面条。"]);
  });
  it("counts characters, not UTF-16 units", () => {
    expect(splitHighlight({ chinese: "𠮷吃饭", highlight: [1, 2] })).toEqual(["𠮷", "吃", "饭"]);
  });
  it("leaves the sentence whole without a highlight", () => {
    expect(splitHighlight({ chinese: "你好。", highlight: null })).toEqual(["你好。", "", ""]);
  });
});

describe("download progress", () => {
  it("reads in gigabytes", async () => {
    const { downloadProgress } = await import("./aiService");
    expect(downloadProgress(1.5 * 1024 ** 3, 3.4 * 1024 ** 3)).toBe("1.5 of 3.4 GB");
    expect(downloadProgress(0, 0)).toBe("starting…");
  });
});
