import { splitPinyin, toneOfSyllable } from "../services/pinyin";

/**
 * Pinyin with each syllable in its tone colour. Tone marks stay visible, so
 * colour is never the only signal.
 */
export function ToneText({ pinyin, tones }: { pinyin: string; tones?: number[] }) {
  const parts = splitPinyin(pinyin);
  let index = 0;
  return (
    <span className="tone-text">
      {parts.map((part, i) => {
        if (!part.syllable) return <span key={i}>{part.text}</span>;
        const tone = tones?.[index] ?? toneOfSyllable(part.text);
        index += 1;
        return (
          <span key={i} className={`tone-${tone}`}>
            {part.text}
          </span>
        );
      })}
    </span>
  );
}
