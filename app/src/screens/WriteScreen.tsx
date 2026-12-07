import { useMemo, useState } from "react";
import { HanziCanvas, type StrokeEvent, type WriteMode } from "../components/HanziCanvas";
import { TutorSays } from "../components/Avatar";
import { SpeakButton } from "../components/SpeakButton";
import { ToneText } from "../components/ToneText";
import { useApi } from "../hooks/useApi";
import { useUser } from "../hooks/useSession";
import { padSize, useViewportWidth } from "../hooks/useViewportWidth";
import { currentWeek, getLevel, getWeek } from "../services/curriculumService";
import { getWritingSummary, recordAttempt, scoreWriting, type WritingScore } from "../services/practiceService";

const MODES: { id: WriteMode; label: string }[] = [
  { id: "watch", label: "Watch" },
  { id: "trace", label: "Trace" },
  { id: "memory", label: "From memory" },
];

export function WriteScreen() {
  const pad = padSize(useViewportWidth());
  const user = useUser();
  const level = user.settings.current_level;
  const detail = useApi(() => getLevel(level), [level]);
  const weeksInLevel = detail.state === "ready" ? Math.max(detail.data.weeks.length, 1) : 24;
  const week = currentWeek(user.settings.start_date, weeksInLevel);
  // Review weeks teach no new words, so practise the characters of the last teaching week.
  const weekData = useApi(async () => {
    let data = await getWeek(level, week);
    for (let w = week - 1; data.words.length === 0 && w >= Math.max(1, week - 4); w--) data = await getWeek(level, w);
    return data;
  }, [level, week]);
  const [mode, setMode] = useState<WriteMode>("watch");
  const [picked, setPicked] = useState<string | null>(null);
  const [stroke, setStroke] = useState<StrokeEvent | null>(null);
  const [finished, setFinished] = useState<number | null>(null);
  const [resetKey, setResetKey] = useState(0);
  const [saved, setSaved] = useState(0);
  const [shape, setShape] = useState<WritingScore | null>(null);
  const summary = useApi(() => getWritingSummary(), [saved]);

  const characters = useMemo(() => {
    if (weekData.state !== "ready") return [];
    const seen = new Map<string, { word: string; pinyin: string; meaning: string; tones: number[] }>();
    for (const w of weekData.data.words) {
      for (const ch of w.simplified) {
        if (!seen.has(ch)) seen.set(ch, { word: w.simplified, pinyin: w.pinyin, meaning: w.meaning, tones: w.tones });
      }
    }
    return [...seen.entries()];
  }, [weekData]);

  if (weekData.state === "loading") return <p className="muted" role="status">Loading this week's characters…</p>;
  if (weekData.state === "error") return <p className="form-error" role="alert">{weekData.message}</p>;

  const character = picked ?? characters[0]?.[0] ?? "你";
  const info = characters.find(([ch]) => ch === character)?.[1];

  function choose(next: string) {
    setPicked(next);
    restart();
  }
  function restart() {
    setStroke(null);
    setFinished(null);
    setShape(null);
    setResetKey((k) => k + 1);
  }

  const total = stroke?.totalStrokes ?? 0;
  const doneStrokes = stroke ? stroke.strokeNum + (stroke.correct ? 1 : 0) : 0;
  const message =
    finished !== null
      ? finished === 0 ? "完美！ Perfect: every stroke in order." : `Done, with ${finished} slip${finished === 1 ? "" : "s"}. Try it once more from memory.`
      : mode === "watch"
        ? "Watch the order a few times, then switch to Trace."
        : stroke
          ? stroke.correct ? `Stroke ${stroke.strokeNum + 1} of ${total}: good.` : `Stroke ${stroke.strokeNum + 1}: not quite. Check the direction and try again.`
          : "Hold the mouse button for each stroke and draw slowly.";

  return (
    <section aria-labelledby="write-title">
      <div className="title-row">
        <h1 className="page-title" id="write-title">
          Write <span className="hanzi-inline" lang="zh-Hans">{character}</span>
          {info && <span className="page-title-sub"> <ToneText pinyin={info.pinyin} tones={info.tones} /> · {info.word !== character ? `in ${info.word}, ` : ""}{info.meaning.split(";")[0]}</span>}
        </h1>
        <div className="segmented" role="group" aria-label="Practice mode">
          {MODES.map((m) => (
            <button key={m.id} type="button" aria-pressed={mode === m.id} onClick={() => { setMode(m.id); restart(); }}>{m.label}</button>
          ))}
        </div>
      </div>

      <div className="write-layout">
        <div className="write-pad">
          <HanziCanvas character={character} mode={mode} size={pad} resetKey={resetKey}
            onStroke={setStroke} onComplete={(mistakes, strokes) => {
              setFinished(mistakes);
              setShape(null);
              const saving = mode === "watch"
                ? recordAttempt({ kind: "writing", item: character, mode, value: mistakes, correct: mistakes <= 2 })
                : scoreWriting(character, mode, mistakes, strokes).then((result) => setShape(result));
              saving.then(() => setSaved((n) => n + 1), () => undefined);
            }} />
          {shape && (
            <p className="shape-score" role="status">
              Shape score <strong>{shape.score}</strong>/100
              {shape.strokes.some((s) => s.score < 70) && ` · neater next time: stroke ${shape.strokes.filter((s) => s.score < 70).map((s) => s.stroke).join(", ")}`}
            </p>
          )}
          <div className="row-gap">
            <button type="button" className="secondary" onClick={restart}>Start again</button>
            <SpeakButton text={info?.word ?? character} />
          </div>
        </div>
        <aside className="write-side">
          <TutorSays mood={finished === 0 ? "happy" : stroke && !stroke.correct ? "thinking" : "calm"} size="small">{message}</TutorSays>
          {total > 0 && (
            <div className="panel">
              <h2>Strokes</h2>
              <div className="stroke-boxes">
                {Array.from({ length: total }, (_, i) => (
                  <span key={i} data-state={i < doneStrokes ? "done" : i === doneStrokes ? "current" : "todo"}>{i + 1}</span>
                ))}
              </div>
            </div>
          )}
          <div className="panel">
            <h2>This week's characters</h2>
            <div className="char-picker">
              {characters.map(([ch]) => (
                <button key={ch} type="button" lang="zh-Hans" aria-pressed={ch === character} onClick={() => choose(ch)}>{ch}</button>
              ))}
            </div>
          </div>
          {summary.state === "ready" && (
            <div className="panel">
              <h2>Handwriting goal</h2>
              <div className="level-bar">
                <span className="level-bar-label">From memory</span>
                <span className="level-bar-track"><span className="level-bar-known" style={{ width: `${Math.min(100, (summary.data.characters_from_memory / summary.data.target) * 100)}%` }} /></span>
                <span className="level-bar-num">{summary.data.characters_from_memory} / {summary.data.target}</span>
              </div>
              <p className="muted small">A character counts once you write it from memory with no more than 2 slips. {summary.data.characters_practised} practised so far.</p>
            </div>
          )}
          <p className="muted small">
            With a mouse, order and direction count more than a perfect shape. A pen tablet works here too.
            Week {week < 5 ? `${week}: trace for now; handwriting from memory starts in week 5.` : `${week}.`}
          </p>
        </aside>
      </div>
    </section>
  );
}
