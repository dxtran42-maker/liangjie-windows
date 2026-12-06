/** Sentence-building drills: put the pieces in order, then hear the sentence. */
import { useState } from "react";
import { useApi } from "../hooks/useApi";
import { speak } from "../services/audioService";
import { getGrammarDrills, isCorrectOrder, recordAttempt } from "../services/practiceService";
import { TutorSays, type AvatarMood } from "./Avatar";
import { ToneText } from "./ToneText";

export function GrammarDrills() {
  const [allWeeks, setAllWeeks] = useState(false);
  const drills = useApi(() => getGrammarDrills(allWeeks), [allWeeks]);
  const [index, setIndex] = useState(0);
  const [answer, setAnswer] = useState<number[]>([]); // indexes into shuffled
  const [checked, setChecked] = useState<boolean | null>(null);
  const [right, setRight] = useState(0);
  const [speaking, setSpeaking] = useState(false);

  if (drills.state !== "ready") return <p className="muted">{drills.state === "error" ? drills.message : "Loading…"}</p>;
  const list = drills.data;
  if (list.length === 0) {
    return <TutorSays size="small">Grammar drills start in week 3, with the first sentence patterns. Until then, focus on sounds and tones.</TutorSays>;
  }
  const drill = list[index % list.length];
  const built = answer.map((i) => drill.shuffled[i]);

  function reset(next = index) {
    setIndex(next);
    setAnswer([]);
    setChecked(null);
  }

  async function check() {
    const ok = isCorrectOrder(built, drill.pieces);
    setChecked(ok);
    if (ok) setRight((r) => r + 1);
    void recordAttempt({ kind: "grammar", item: drill.id, mode: "order", correct: ok }).catch(() => undefined);
    setSpeaking(true);
    await speak(drill.chinese);
    setSpeaking(false);
  }

  const mood: AvatarMood = speaking ? "speaking" : checked === null ? "calm" : checked ? "happy" : "thinking";
  return (
    <div className="grammar">
      <div className="row-gap grammar-top">
        <span className="muted">Drill {(index % list.length) + 1} of {list.length} · {right} right</span>
        <label className="check"><input type="checkbox" checked={allWeeks} onChange={(e) => { setAllWeeks(e.target.checked); reset(0); }} />Include patterns from later weeks</label>
      </div>
      <div className="panel">
        <p className="eyebrow">{drill.pattern_number ? `Pattern ${drill.pattern_number}: ${drill.pattern}` : drill.pattern}</p>
        <p className="grammar-english">“{drill.english}”</p>

        <div className="answer-line" aria-label="Your sentence" data-result={checked === null ? undefined : checked ? "right" : "wrong"}>
          {built.length === 0 && <span className="muted">Click the pieces below in order.</span>}
          {answer.map((pieceIndex, i) => (
            <button key={`${pieceIndex}-${i}`} type="button" className="piece placed" lang="zh-Hans" disabled={checked !== null}
              onClick={() => setAnswer(answer.filter((_, j) => j !== i))}>{drill.shuffled[pieceIndex]}</button>
          ))}
        </div>
        <div className="pieces" aria-label="Pieces">
          {drill.shuffled.map((piece, i) => (
            <button key={i} type="button" className="piece" lang="zh-Hans" disabled={answer.includes(i) || checked !== null}
              onClick={() => setAnswer([...answer, i])}>{piece}</button>
          ))}
        </div>

        {checked !== null && (
          <div className="grammar-result">
            <p lang="zh-Hans" className="dialogue-zh">{drill.chinese}</p>
            <p><ToneText pinyin={drill.pinyin} /></p>
          </div>
        )}
        <div className="form-actions grammar-actions">
          <TutorSays mood={mood} size="small">
            {checked === null ? "Remember: time and place come before the verb." : checked ? "对了！ Say it aloud once." : "Not quite. Compare with the sentence above, then try the next one."}
          </TutorSays>
          {checked === null ? (
            <button type="button" className="start" disabled={answer.length !== drill.shuffled.length} onClick={() => void check()}>Check</button>
          ) : (
            <button type="button" className="start" onClick={() => reset(index + 1)}>Next</button>
          )}
        </div>
      </div>
    </div>
  );
}
