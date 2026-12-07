/**
 * Example sentences for a word: Chinese with the word highlighted, pinyin, English and audio.
 * Sentences come from Tatoeba or, when there are none, the AI tutor (the model on this PC or Gemini) writes
 * them once and the server keeps them.
 */
import { useEffect, useState } from "react";
import { friendlyMessage } from "../api/errors";
import { getExamples, splitHighlight, type Example } from "../services/aiService";
import { SpeakButton } from "./SpeakButton";

export function WordExamples({ word, compact = false }: { word: string; compact?: boolean }) {
  const [examples, setExamples] = useState<Example[] | null>(null);
  const [note, setNote] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let live = true;
    setExamples(null);
    setNote(null);
    setBusy(true);
    getExamples([word], true)
      .then((result) => {
        if (!live) return;
        setExamples(result.examples[word] ?? []);
        setNote(result.note);
      })
      .catch((caught) => live && setNote(friendlyMessage(caught)))
      .finally(() => live && setBusy(false));
    return () => {
      live = false;
    };
  }, [word]);

  return (
    <div className="examples" data-compact={compact}>
      <h3 className="examples-title">In a sentence</h3>
      {busy && <p className="muted small" role="status">Finding example sentences…</p>}
      {examples?.map((e) => {
        const [before, hit, after] = splitHighlight(e);
        return (
          <div key={e.id} className="example">
            <p className="example-zh" lang="zh-Hans">
              {before}<mark>{hit}</mark>{after}
              <SpeakButton text={e.chinese} label="Hear" />
            </p>
            <p className="example-py">{e.pinyin}</p>
            <p className="example-en">{e.english}</p>
            {!compact && (
              <p className="example-src">{e.source === "gemini" ? "Written by AI" : "From Tatoeba"}{e.reviewed ? " · checked by tutor" : " · not yet checked by a tutor"}</p>
            )}
          </div>
        );
      })}
      {examples && examples.length === 0 && !busy && (
        <p className="muted small">No example sentence for this word yet.{note ? ` ${note}` : ""}</p>
      )}
    </div>
  );
}
