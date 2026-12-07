/**
 * Talk with Lín lǎoshī. With the free model on this PC (or a Gemini key) she holds a real conversation at your level,
 * typed or spoken, and gently corrects you. Without one (or offline) you role-play the
 * course dialogues with her instead.
 */
import { useEffect, useMemo, useRef, useState, type FormEvent } from "react";
import { Avatar, TutorSays, type AvatarMood } from "../components/Avatar";
import { ToneText } from "../components/ToneText";
import { useApi } from "../hooks/useApi";
import { useConversation } from "../hooks/useConversation";
import { useRecorder } from "../hooks/useRecorder";
import { useUser } from "../hooks/useSession";
import { speak, stopSpeaking } from "../services/audioService";
import { TOPICS, type ChatLine } from "../services/chatService";
import { currentWeek, getLevel } from "../services/curriculumService";

export function TalkScreen() {
  const [mode, setMode] = useState<"chat" | "roleplay">("chat");
  return (
    <section aria-labelledby="talk-title">
      <div className="title-row">
        <h1 className="page-title" id="talk-title">Talk with Lín lǎoshī</h1>
        <div className="segmented" role="group" aria-label="Kind of practice">
          <button type="button" aria-pressed={mode === "chat"} onClick={() => setMode("chat")}>Conversation</button>
          <button type="button" aria-pressed={mode === "roleplay"} onClick={() => setMode("roleplay")}>Role-play a dialogue</button>
        </div>
      </div>
      {mode === "chat" ? <Chat onRolePlay={() => setMode("roleplay")} /> : <RolePlay />}
    </section>
  );
}

function Chat({ onRolePlay }: { onRolePlay: () => void }) {
  const user = useUser();
  const talk = useConversation();
  const recorder = useRecorder(15);
  const [text, setText] = useState("");
  const [showPinyin, setShowPinyin] = useState(true);
  const [showEnglish, setShowEnglish] = useState(false);
  const end = useRef<HTMLDivElement>(null);

  useEffect(() => { end.current?.scrollIntoView({ block: "end", behavior: "smooth" }); }, [talk.conversation, talk.state]);

  const busy = talk.state === "starting" || talk.state === "waiting";
  const mood: AvatarMood = talk.speaking ? "speaking" : busy ? "thinking" : "calm";

  if (talk.state === "no-key") {
    return (
      <TutorSays mood="calm" size={user.settings.avatar_size}>
        To chat freely I need an AI to think with: in Settings under "AI tutor", download the free model for this PC (or add a Gemini key). {talk.error ? <><br /><span className="muted small">{talk.error}</span><br /></> : null}Meanwhile, we can role-play the course dialogues.{" "}
        <button type="button" className="link-button" onClick={onRolePlay}>Role-play a dialogue</button>
      </TutorSays>
    );
  }

  if (!talk.conversation) {
    return (
      <div className="panel talk-start">
        <TutorSays mood={busy ? "thinking" : "happy"} gesture={busy ? undefined : "wave"} size={user.settings.avatar_size}>
          {busy ? "等一下… Let me think of something to say." : "你好！ What shall we talk about? I'll keep to words you know and help when you slip."}
        </TutorSays>
        <div className="topic-chips">
          {TOPICS.map((t) => (
            <button key={t.label} type="button" className="secondary" disabled={busy} onClick={() => void talk.start(t.topic)}>{t.label}</button>
          ))}
        </div>
        {talk.error && <p className="form-error" role="alert">{talk.error}</p>}
      </div>
    );
  }

  // She points when your latest line has a correction, replaying the gesture for each new one.
  const lastLearner = [...talk.conversation.lines].reverse().find((l) => l.role === "learner");
  const gesture = lastLearner?.correction ? "point" : undefined;

  async function send(event: FormEvent) {
    event.preventDefault();
    if (!text.trim()) return;
    const said = text;
    setText("");
    await talk.say({ text: said });
  }

  async function speakAnswer() {
    if (recorder.state === "recording") {
      recorder.stop();
      return;
    }
    const clip = await recorder.record();
    if (clip) await talk.say({ clip: clip.blob });
  }

  return (
    <div className="talk">
      <div className="talk-tools row-gap">
        <label className="check"><input type="checkbox" checked={showPinyin} onChange={(e) => setShowPinyin(e.target.checked)} />Pinyin</label>
        <label className="check"><input type="checkbox" checked={showEnglish} onChange={(e) => setShowEnglish(e.target.checked)} />English</label>
        <label className="check"><input type="checkbox" checked={talk.autoSpeak} onChange={(e) => talk.setAutoSpeak(e.target.checked)} />Speak her replies</label>
        <button type="button" className="link-button" onClick={talk.reset}>New conversation</button>
      </div>
      <div className="talk-log" aria-live="polite">
        {talk.conversation.lines.map((line) => (
          <Bubble key={line.id} line={line} showPinyin={showPinyin} showEnglish={showEnglish} onPlay={() => void talk.voice(line.chinese)} />
        ))}
        {busy && <p className="muted small talk-wait" role="status">Lín lǎoshī is thinking…</p>}
        <div ref={end} />
      </div>
      <div className="talk-input">
        <Avatar key={lastLearner?.id ?? "start"} mood={mood} gesture={gesture} size="small" />
        <form className="search-row talk-form" onSubmit={(e) => void send(e)}>
          <input className="search-input" value={text} onChange={(e) => setText(e.target.value)} lang="zh-Hans" disabled={busy}
            placeholder="Type in Chinese (pinyin or English is fine too, she'll help)" aria-label="Your answer" />
          <button type="submit" className="start" disabled={busy || !text.trim()}>Send</button>
          <button type="button" className={recorder.state === "recording" ? "start recording" : "secondary"} disabled={busy || recorder.state === "processing"}
            onClick={() => void speakAnswer()}>
            {recorder.state === "recording" ? "● Stop and send" : "🎤 Say it"}
          </button>
        </form>
      </div>
      {(talk.error || recorder.error) && <p className="form-error" role="alert">{talk.error ?? recorder.error}</p>}
    </div>
  );
}

function Bubble({ line, showPinyin, showEnglish, onPlay }: { line: ChatLine; showPinyin: boolean; showEnglish: boolean; onPlay: () => void }) {
  return (
    <div className="bubble-row" data-role={line.role}>
      <div className="bubble">
        <p className="bubble-zh" lang="zh-Hans">
          {line.chinese}
          {line.role === "tutor" && <button type="button" className="link-button small" onClick={onPlay} aria-label="Hear it again">▶</button>}
        </p>
        {showPinyin && line.pinyin && <p className="bubble-py">{line.pinyin}</p>}
        {showEnglish && line.english && <p className="bubble-en">{line.english}</p>}
      </div>
      {line.correction && (
        <div className="correction"><strong>A better way:</strong> <span lang="zh-Hans">{line.correction}</span></div>
      )}
    </div>
  );
}

/** Offline practice: Lín lǎoshī reads one part of a course dialogue, you read the other. */
function RolePlay() {
  const user = useUser();
  const level = user.settings.current_level;
  const detail = useApi(() => getLevel(level), [level]);
  const week = currentWeek(user.settings.start_date, detail.state === "ready" ? Math.max(detail.data.weeks.length, 1) : 24);
  const dialogues = useMemo(() => {
    if (detail.state !== "ready") return [];
    const reached = detail.data.dialogues.filter((d) => d.week <= week);
    return reached.length ? reached : detail.data.dialogues.slice(0, 1);
  }, [detail, week]);
  const [pick, setPick] = useState(0);
  const [step, setStep] = useState(0);
  const [speaking, setSpeaking] = useState(false);
  const dialogue = dialogues[Math.min(pick, dialogues.length - 1)];
  const tutorSpeaker = dialogue?.lines[0]?.speaker;

  useEffect(() => () => stopSpeaking(), []);
  useEffect(() => {
    const line = dialogue?.lines[step];
    if (!line || line.speaker !== tutorSpeaker) return;
    let live = true;
    setSpeaking(true);
    void speak(line.chinese).then(() => live && setSpeaking(false));
    return () => { live = false; };
  }, [dialogue, step, tutorSpeaker]);

  if (detail.state === "loading") return <p className="muted" role="status">Loading the dialogues…</p>;
  if (detail.state === "error") return <p className="form-error" role="alert">{detail.message}</p>;
  if (!dialogue) {
    return <TutorSays mood="calm" size={user.settings.avatar_size}>Your level has no course dialogue yet. Try a conversation instead.</TutorSays>;
  }

  const line = dialogue.lines[step];
  const done = step >= dialogue.lines.length;
  const yourTurn = line && line.speaker !== tutorSpeaker;

  return (
    <div className="panel roleplay">
      <div className="row-gap">
        <label className="field-inline">
          Dialogue{" "}
          <select value={pick} onChange={(e) => { setPick(Number(e.target.value)); setStep(0); }}>
            {dialogues.map((d, i) => <option key={d.number} value={i}>{`${d.number}. ${d.title}`}</option>)}
          </select>
        </label>
        <span className="muted small">Lín lǎoshī is {tutorSpeaker}; you are the other part.</span>
      </div>
      <ol className="roleplay-lines">
        {dialogue.lines.slice(0, step + 1).map((l, i) => (
          <li key={i} data-role={l.speaker === tutorSpeaker ? "tutor" : "learner"} data-current={i === step}>
            <span className="muted small">{l.speaker}</span>
            <span lang="zh-Hans" className="bubble-zh">{l.chinese}</span>
            <ToneText pinyin={l.pinyin} />
            <span className="bubble-en">{l.english}</span>
          </li>
        ))}
      </ol>
      <TutorSays mood={speaking ? "speaking" : done ? "happy" : "calm"} size="small">
        {done ? "很好！ Now play it again and change one detail: a name, a food, a place." : yourTurn ? "Your line: read it aloud, then press Next." : "Listen to my line."}
      </TutorSays>
      <div className="form-actions">
        {done ? (
          <button type="button" className="start" onClick={() => setStep(0)}>Again</button>
        ) : (
          <>
            {line && <button type="button" className="secondary" onClick={() => void speak(line.chinese)}>Hear this line</button>}
            <button type="button" className="start" onClick={() => setStep(step + 1)}>Next</button>
          </>
        )}
      </div>
    </div>
  );
}
