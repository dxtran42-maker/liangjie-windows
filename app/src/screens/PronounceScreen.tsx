/** Pronounce: hear the tones (listening quiz), say it (pitch lab with your microphone), and dialogues to shadow. */
import { useMemo, useState } from "react";
import { TutorSays, type AvatarMood } from "../components/Avatar";
import { ContourPlot } from "../components/ContourPlot";
import { DialoguePlayer } from "../components/DialoguePlayer";
import { SpeakButton } from "../components/SpeakButton";
import { ToneText } from "../components/ToneText";
import { useApi } from "../hooks/useApi";
import { useRecorder } from "../hooks/useRecorder";
import { useUser } from "../hooks/useSession";
import { speak } from "../services/audioService";
import { currentWeek, getLevel } from "../services/curriculumService";
import { classifyTone, pitchContour, type ToneGuess } from "../services/pitch";
import { getToneItems, getToneStats, recordAttempt, type ToneItem } from "../services/practiceService";

type Tab = "hear" | "say" | "dialogues";
const TONE_NAMES = { 1: "1st · high and flat", 2: "2nd · rising", 3: "3rd · dips then rises", 4: "4th · sharp fall" } as const;
const TONE_MARK = { 1: "ā", 2: "á", 3: "ǎ", 4: "à" } as const;

export function PronounceScreen() {
  const [tab, setTab] = useState<Tab>("hear");
  return (
    <section aria-labelledby="pron-title">
      <div className="title-row">
        <h1 className="page-title" id="pron-title">Pronounce</h1>
        <div className="segmented" role="group" aria-label="Pronunciation practice">
          <button type="button" aria-pressed={tab === "hear"} onClick={() => setTab("hear")}>Hear the tones</button>
          <button type="button" aria-pressed={tab === "say"} onClick={() => setTab("say")}>Say it</button>
          <button type="button" aria-pressed={tab === "dialogues"} onClick={() => setTab("dialogues")}>Dialogues</button>
        </div>
      </div>
      {tab === "hear" && <ToneQuiz />}
      {tab === "say" && <ToneLab />}
      {tab === "dialogues" && <Dialogues />}
    </section>
  );
}

function ToneQuiz() {
  const user = useUser();
  const [round, setRound] = useState(0);
  const items = useApi(() => getToneItems(12), [round]);
  const stats = useApi(() => getToneStats(), [round]);
  const [index, setIndex] = useState(0);
  const [answer, setAnswer] = useState<number | null>(null);
  const [score, setScore] = useState(0);
  const [speaking, setSpeaking] = useState(false);

  if (items.state !== "ready") return <p className="muted">{items.state === "error" ? items.message : "Loading…"}</p>;
  const list = items.data;
  const item: ToneItem | undefined = list[index];

  async function play() {
    if (!item) return;
    setSpeaking(true);
    await speak(item.character);
    setSpeaking(false);
  }

  async function choose(tone: number) {
    if (!item || answer !== null) return;
    setAnswer(tone);
    const correct = tone === item.tone;
    if (correct) setScore((s) => s + 1);
    void recordAttempt({ kind: "tone", item: item.character, mode: "listen", expected: item.tone, value: tone, correct }).catch(() => undefined);
  }

  function next() {
    setAnswer(null);
    setIndex((i) => i + 1);
  }

  if (!item) {
    const weakest = stats.state === "ready" ? weakestTone(stats.data.confusion) : null;
    return (
      <div className="panel">
        <TutorSays mood={score >= 9 ? "happy" : "calm"} size={user.settings.avatar_size}>
          {score} of {list.length} right. {weakest ? `Across all your practice, tone ${weakest.tone} is most often heard as tone ${weakest.as}. Listen for that pair.` : ""}
        </TutorSays>
        <div className="form-actions">
          <button type="button" className="start" onClick={() => { setIndex(0); setScore(0); setRound((r) => r + 1); }}>Another 12</button>
        </div>
      </div>
    );
  }

  const correct = answer !== null && answer === item.tone;
  const mood: AvatarMood = speaking ? "speaking" : answer === null ? "calm" : correct ? "happy" : "thinking";
  return (
    <div className="tone-quiz">
      <p className="muted">Listen and pick the tone. {index + 1} of {list.length} · {score} right so far.</p>
      <div className="panel tone-card">
        <TutorSays mood={mood} size="small">
          {answer === null ? "Press play, as many times as you like." : correct ? "对！ That's it." : `That one is tone ${item.tone}: ${TONE_NAMES[item.tone as 1 | 2 | 3 | 4].split(" · ")[1]}.`}
        </TutorSays>
        <button type="button" className="play-big" onClick={() => void play()} aria-label="Play the syllable">
          <svg width="40" height="40" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M8 5v14l11-7z" /></svg>
        </button>
        {answer !== null && (
          <p className="tone-reveal"><span lang="zh-Hans" className="chip-hanzi">{item.character}</span> <ToneText pinyin={item.pinyin} /> <span className="muted">{item.meaning}</span></p>
        )}
        <div className="tone-options">
          {([1, 2, 3, 4] as const).map((t) => (
            <button key={t} type="button" className="tone-option" data-tone={t}
              data-result={answer === null ? undefined : t === item.tone ? "right" : t === answer ? "wrong" : undefined}
              onClick={() => void choose(t)} disabled={answer !== null}>
              <span className={`tone-mark tone-${t}`}>{TONE_MARK[t]}</span>
              <span>{TONE_NAMES[t]}</span>
            </button>
          ))}
        </div>
        {answer !== null && <div className="form-actions"><button type="button" className="start" onClick={next}>Next</button></div>}
      </div>
    </div>
  );
}

export function weakestTone(confusion: Record<string, Record<string, number>>): { tone: number; as: number } | null {
  let best: { tone: number; as: number; n: number } | null = null;
  for (const [expected, row] of Object.entries(confusion)) {
    for (const [answered, n] of Object.entries(row)) {
      if (expected !== answered && n > 0 && (!best || n > best.n)) best = { tone: Number(expected), as: Number(answered), n };
    }
  }
  return best ? { tone: best.tone, as: best.as } : null;
}

const LAB_ITEMS: { text: string; pinyin: string; tone: 1 | 2 | 3 | 4; meaning: string }[] = [
  { text: "妈", pinyin: "mā", tone: 1, meaning: "mother" },
  { text: "麻", pinyin: "má", tone: 2, meaning: "hemp" },
  { text: "马", pinyin: "mǎ", tone: 3, meaning: "horse" },
  { text: "骂", pinyin: "mà", tone: 4, meaning: "to scold" },
  { text: "书", pinyin: "shū", tone: 1, meaning: "book" },
  { text: "十", pinyin: "shí", tone: 2, meaning: "ten" },
  { text: "我", pinyin: "wǒ", tone: 3, meaning: "I, me" },
  { text: "是", pinyin: "shì", tone: 4, meaning: "to be" },
  { text: "买", pinyin: "mǎi", tone: 3, meaning: "buy" },
  { text: "卖", pinyin: "mài", tone: 4, meaning: "sell" },
  { text: "茶", pinyin: "chá", tone: 2, meaning: "tea" },
  { text: "喝", pinyin: "hē", tone: 1, meaning: "drink" },
];

function ToneLab() {
  const user = useUser();
  const [index, setIndex] = useState(0);
  const item = LAB_ITEMS[index];
  const recorder = useRecorder(2);
  const [guess, setGuess] = useState<ToneGuess | null | undefined>(undefined);
  const [myClip, setMyClip] = useState<string | null>(null);
  const [speaking, setSpeaking] = useState(false);

  async function record() {
    setGuess(undefined);
    const clip = await recorder.record();
    if (!clip) return;
    setMyClip(clip.url);
    const result = classifyTone(pitchContour(clip.samples, clip.sampleRate), item.tone);
    setGuess(result);
    if (result) void recordAttempt({ kind: "speech", item: item.text, mode: "record", expected: item.tone, value: result.score, correct: result.tone === item.tone }).catch(() => undefined);
  }

  function pick(i: number) {
    setIndex(i);
    setGuess(undefined);
    setMyClip(null);
  }

  const message =
    recorder.state === "recording" ? "I'm listening… say it now." :
    recorder.error ? recorder.error :
    guess === null ? "I couldn't hear a clear syllable. Speak a little louder and closer." :
    guess ? (guess.tone === item.tone ? `That sounded like tone ${item.tone}. Score ${guess.score}.` : `That sounded more like tone ${guess.tone}. Aim for: ${TONE_NAMES[item.tone].split(" · ")[1]}.`) :
    "Hear it, then press Record and say it once.";

  return (
    <div className="tone-lab">
      <div className="char-picker lab-picker">
        {LAB_ITEMS.map((it, i) => (
          <button key={it.text} type="button" lang="zh-Hans" aria-pressed={i === index} onClick={() => pick(i)} title={`${it.pinyin} ${it.meaning}`}>{it.text}</button>
        ))}
      </div>
      <div className="panel lab-card">
        <div className="lab-word">
          <p className="flashcard-hanzi" lang="zh-Hans">{item.text}</p>
          <p className="flashcard-pinyin"><ToneText pinyin={item.pinyin} /></p>
          <p className="muted">{item.meaning} · {TONE_NAMES[item.tone]}</p>
          <div className="row-gap">
            <SpeakButton text={item.text} onSpeaking={setSpeaking} />
            <button type="button" className="start" onClick={() => void record()} disabled={recorder.state === "recording" || recorder.state === "processing"}>
              {recorder.state === "recording" ? "Recording…" : "Record"}
            </button>
            {myClip && <button type="button" className="secondary" onClick={() => void new Audio(myClip).play()}>Play mine</button>}
          </div>
        </div>
        <div className="lab-plot">
          <ContourPlot shape={guess ? guess.shape : null} expected={item.tone} />
          <TutorSays mood={speaking ? "speaking" : guess && guess.tone === item.tone ? "happy" : guess ? "thinking" : "calm"} size="small">{message}</TutorSays>
        </div>
      </div>
      <p className="muted small">
        The pale band is the tone's usual shape; the dark line is your voice. It is a guide, not a judge: a tutor's ear is still the best check.
        {user.settings.current_level === 1 ? " The plan suggests recording 10 tone pairs in week 2." : ""}
      </p>
    </div>
  );
}

function Dialogues() {
  const user = useUser();
  const level = user.settings.current_level;
  const detail = useApi(() => getLevel(level), [level]);
  const week = currentWeek(user.settings.start_date, detail.state === "ready" ? Math.max(detail.data.weeks.length, 1) : 24);
  const [speaking, setSpeaking] = useState(false);
  const dialogues = useMemo(() => (detail.state === "ready" ? detail.data.dialogues : []), [detail]);
  if (detail.state === "error") return <p className="form-error">{detail.message}</p>;
  if (detail.state === "loading") return <p className="muted">Loading…</p>;
  return (
    <div className="dialogue-list">
      <TutorSays mood={speaking ? "speaking" : "calm"} size="small">Shadow each line: play it, then say it straight after, matching the melody.</TutorSays>
      {dialogues.map((d) => (
        <div key={d.number} data-locked={d.week > week}>
          {d.week > week ? (
            <p className="muted panel">Dialogue {d.number}: {d.title} opens in week {d.week}.</p>
          ) : (
            <DialoguePlayer title={`Dialogue ${d.number}: ${d.title} (week ${d.week})`} lines={d.lines} mode="speak" onSpeaking={setSpeaking} />
          )}
        </div>
      ))}
    </div>
  );
}
