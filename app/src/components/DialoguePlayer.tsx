/**
 * Plays a dialogue line by line in the tutor's voice. Used by the Listening
 * block (play it three times) and the Speaking block (read each line aloud,
 * then change one detail).
 */
import { useEffect, useRef, useState } from "react";
import { speak, stopSpeaking } from "../services/audioService";
import { ToneText } from "./ToneText";

export interface DialogueLine {
  speaker: string;
  chinese: string;
  pinyin: string;
  english: string;
}

export function DialoguePlayer({ title, lines, target = 3, mode = "listen", onSpeaking }: {
  title: string;
  lines: DialogueLine[];
  target?: number;
  mode?: "listen" | "speak";
  onSpeaking?: (speaking: boolean) => void;
}) {
  const [plays, setPlays] = useState(0);
  const [playing, setPlaying] = useState<number | null>(null);
  const [showPinyin, setShowPinyin] = useState(mode === "speak");
  const [showEnglish, setShowEnglish] = useState(false);
  const [slow, setSlow] = useState(false);
  const stop = useRef(false);

  useEffect(() => () => { stop.current = true; stopSpeaking(); }, []);

  async function playAll() {
    stop.current = false;
    onSpeaking?.(true);
    for (let i = 0; i < lines.length && !stop.current; i++) {
      setPlaying(i);
      await speak(lines[i].chinese, slow ? "slow" : "normal");
      await new Promise((r) => setTimeout(r, 350));
    }
    setPlaying(null);
    onSpeaking?.(false);
    if (!stop.current) setPlays((p) => p + 1);
  }

  async function playLine(i: number) {
    stop.current = false;
    setPlaying(i);
    onSpeaking?.(true);
    await speak(lines[i].chinese, slow ? "slow" : "normal");
    onSpeaking?.(false);
    setPlaying(null);
  }

  function halt() {
    stop.current = true;
    stopSpeaking();
    setPlaying(null);
    onSpeaking?.(false);
  }

  return (
    <div className="dialogue">
      <div className="dialogue-head">
        <h3>{title}</h3>
        <div className="row-gap">
          <label className="check"><input type="checkbox" checked={showPinyin} onChange={(e) => setShowPinyin(e.target.checked)} />Pinyin</label>
          <label className="check"><input type="checkbox" checked={showEnglish} onChange={(e) => setShowEnglish(e.target.checked)} />English</label>
          <label className="check"><input type="checkbox" checked={slow} onChange={(e) => setSlow(e.target.checked)} />Slow</label>
        </div>
      </div>
      <ol className="dialogue-lines">
        {lines.map((line, i) => (
          <li key={i} data-playing={playing === i}>
            <span className="dialogue-speaker">{line.speaker}</span>
            <div>
              <p className="dialogue-zh" lang="zh-Hans">{line.chinese}</p>
              {showPinyin && <p className="dialogue-py"><ToneText pinyin={line.pinyin} /></p>}
              {showEnglish && <p className="dialogue-en">{line.english}</p>}
            </div>
            <button type="button" className="speak-button icon-only" aria-label={`Play line ${i + 1}`} onClick={() => void playLine(i)} disabled={playing !== null}>
              <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M8 5v14l11-7z" /></svg>
            </button>
          </li>
        ))}
      </ol>
      <div className="row-gap">
        {playing === null ? (
          <button type="button" className="start" onClick={() => void playAll()}>
            {mode === "listen" ? `Play the dialogue (${Math.min(plays, target)} of ${target})` : "Hear it once more"}
          </button>
        ) : (
          <button type="button" className="secondary" onClick={halt}>Stop</button>
        )}
        {mode === "listen" && plays >= target && <span className="form-saved">Three times: well done. Now cover the English and translate back.</span>}
        {mode === "speak" && <span className="muted small">Read each line aloud, then say it again with your own name, food or number.</span>}
      </div>
    </div>
  );
}
