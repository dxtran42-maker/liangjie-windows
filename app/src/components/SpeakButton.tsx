import { useState } from "react";
import { speak, type Speed, type VoiceSource } from "../services/audioService";

/** "Hear it" button. Says which voice played, or why nothing did. */
export function SpeakButton({ text, label = "Hear it", speed = "normal", onSpeaking }: {
  text: string;
  label?: string;
  speed?: Speed;
  onSpeaking?: (speaking: boolean) => void;
}) {
  const [source, setSource] = useState<VoiceSource | null>(null);
  const [busy, setBusy] = useState(false);

  async function play() {
    setBusy(true);
    onSpeaking?.(true);
    const result = await speak(text, speed);
    setSource(result);
    setBusy(false);
    window.setTimeout(() => onSpeaking?.(false), 900);
  }

  return (
    <span className="speak">
      <button type="button" className="speak-button" onClick={() => void play()} disabled={busy} aria-label={`${label}: ${text}`}>
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
          <path d="M11 5 6 9H3v6h3l5 4V5z" />
          <path d="M15.5 8.5a5 5 0 0 1 0 7" />
          <path d="M18.5 5.5a9 9 0 0 1 0 13" />
        </svg>
        {label}
      </button>
      {source === "windows" && <span className="speak-note">Windows voice</span>}
      {source === "none" && <span className="speak-note">No Chinese voice found. Add the Chinese speech pack in Windows settings.</span>}
    </span>
  );
}
