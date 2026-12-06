import { describe, expect, it } from "vitest";
import { splitPinyin, toneOfSyllable } from "./pinyin";

const syllables = (text: string) => splitPinyin(text).filter((p) => p.syllable).map((p) => p.text);

describe("pinyin", () => {
  it("reads the tone from the mark", () => {
    expect(toneOfSyllable("mā")).toBe(1);
    expect(toneOfSyllable("tiáo")).toBe(2);
    expect(toneOfSyllable("wǒ")).toBe(3);
    expect(toneOfSyllable("xiè")).toBe(4);
    expect(toneOfSyllable("ma")).toBe(5);
  });

  it("splits words into syllables", () => {
    expect(syllables("xièxie")).toEqual(["xiè", "xie"]);
    expect(syllables("miàntiáo")).toEqual(["miàn", "tiáo"]);
    expect(syllables("Zhōngguó")).toEqual(["Zhōng", "guó"]);
    expect(syllables("péngyou")).toEqual(["péng", "you"]);
    expect(syllables("xīngqī")).toEqual(["xīng", "qī"]);
    expect(syllables("duōshao qián")).toEqual(["duō", "shao", "qián"]);
    expect(syllables("shāngdiàn")).toEqual(["shāng", "diàn"]);
  });

  it("keeps spaces and punctuation", () => {
    expect(splitPinyin("nǐ hǎo!").map((p) => p.text).join("")).toBe("nǐ hǎo!");
  });
});
