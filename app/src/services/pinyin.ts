/** Small pinyin helpers: tone of a syllable and splitting words into syllables. */

const MARKS: Record<string, number> = {};
for (const [tone, letters] of [
  [1, "āēīōūǖ"],
  [2, "áéíóúǘ"],
  [3, "ǎěǐǒǔǚ"],
  [4, "àèìòùǜ"],
] as const) {
  for (const letter of letters) {
    MARKS[letter] = tone;
    MARKS[letter.toUpperCase()] = tone;
  }
}

/** 1–4 from the tone mark, 5 (neutral) when there is none. */
export function toneOfSyllable(syllable: string): number {
  for (const ch of syllable.normalize("NFC")) {
    if (MARKS[ch]) return MARKS[ch];
  }
  return 5;
}

const INITIALS = ["zh", "ch", "sh", "b", "p", "m", "f", "d", "t", "n", "l", "g", "k", "h", "j", "q", "x", "r", "z", "c", "s", "y", "w"];
const VOWEL = /[aeiouüāáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜ]/i;

/**
 * Splits pinyin into syllables, keeping spaces and punctuation as separate
 * parts: "xièxie" -> xiè, xie. Handles the common cases; apostrophes and
 * spaces always split.
 */
export function splitPinyin(text: string): { text: string; syllable: boolean }[] {
  const parts: { text: string; syllable: boolean }[] = [];
  for (const chunk of text.normalize("NFC").split(/([^A-Za-züÜāáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜĀÁǍÀĒÉĚÈĪÍǏÌŌÓǑÒŪÚǓÙ]+)/)) {
    if (!chunk) continue;
    if (!VOWEL.test(chunk)) {
      parts.push({ text: chunk, syllable: false });
      continue;
    }
    for (const syllable of splitWord(chunk)) parts.push({ text: syllable, syllable: true });
  }
  return parts;
}

function splitWord(word: string): string[] {
  const out: string[] = [];
  let rest = word;
  while (rest) {
    const next = nextBoundary(rest);
    out.push(rest.slice(0, next));
    rest = rest.slice(next);
  }
  return out;
}

/** Length of the first syllable: initial, vowels, then an n / ng / r ending if no vowel follows it. */
function nextBoundary(word: string): number {
  const lower = word.toLowerCase();
  let i = 0;
  const initial = INITIALS.find((ini) => lower.startsWith(ini) && VOWEL.test(lower[ini.length] ?? ""));
  if (initial) i = initial.length;
  while (i < lower.length && VOWEL.test(lower[i])) i += 1;
  // Endings: ng, n, r, when the next letter is not a vowel (else it starts the next syllable).
  if (lower.startsWith("ng", i) && !VOWEL.test(lower[i + 2] ?? "")) return i + 2;
  if (lower[i] === "n" && !VOWEL.test(lower[i + 1] ?? "")) return i + 1;
  if (lower[i] === "r" && !VOWEL.test(lower[i + 1] ?? "") && i > 0) return i + 1;
  return Math.max(i, 1);
}
