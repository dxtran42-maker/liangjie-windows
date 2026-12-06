import { useEffect, useState } from "react";
import { TutorSays, type AvatarMood } from "../components/Avatar";
import { SpeakButton } from "../components/SpeakButton";
import { WordExamples } from "../components/WordExamples";
import { ToneText } from "../components/ToneText";
import { useReviewSession } from "../hooks/useReviewSession";
import { useUser } from "../hooks/useSession";
import { RATINGS } from "../services/cardsService";

const PRAISE = ["很好！ Nicely done.", "对！ That's right.", "不错！ Not bad at all.", "太好了！ Great."];

export function ReviewScreen({ onLearn }: { onLearn: () => void }) {
  const user = useUser();
  const { state, reveal, rate, reload } = useReviewSession();
  const [speaking, setSpeaking] = useState(false);
  const card = state.current;

  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      if (event.target instanceof HTMLInputElement || event.target instanceof HTMLTextAreaElement) return;
      if (event.code === "Space" || event.key === "Enter") {
        event.preventDefault();
        reveal();
      } else if (["1", "2", "3", "4"].includes(event.key)) {
        void rate(Number(event.key) as 1 | 2 | 3 | 4);
      }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [reveal, rate]);

  if (state.status === "loading") return <p className="muted" role="status">Fetching today's cards…</p>;
  if (state.status === "error") {
    return (
      <div className="panel">
        <p className="form-error" role="alert">{state.error}</p>
        <button type="button" className="secondary" onClick={() => void reload()}>Try again</button>
      </div>
    );
  }

  if (state.status === "done" || !card) {
    return (
      <section className="review-done" aria-labelledby="review-title">
        <h1 className="page-title" id="review-title">Review</h1>
        <TutorSays mood="happy" size={user.settings.avatar_size}>
          {state.reviewed > 0
            ? `All done: ${state.reviewed} reviews${state.again ? `, ${state.again} to practise again soon` : ""}. 明天见！ See you tomorrow.`
            : "Nothing is due right now. Add this week's new words in Learn and they'll appear here."}
        </TutorSays>
        <div className="form-actions">
          <button type="button" className="start" onClick={onLearn}>Learn new words</button>
          <button type="button" className="secondary" onClick={() => void reload()}>Check again</button>
        </div>
      </section>
    );
  }

  const done = state.reviewed;
  const progress = state.total ? Math.min(100, (done / (done + state.queue.length)) * 100) : 0;
  const mood: AvatarMood = speaking ? "speaking" : state.lastRating && state.lastRating >= 3 ? "happy" : state.revealed ? "calm" : "thinking";
  const word = card.word;

  return (
    <section className="review" aria-labelledby="review-title">
      <div className="review-head">
        <div className="review-meta">
          <span id="review-title">Review · {state.queue.length} left</span>
          <span>{done} done</span>
        </div>
        <div className="brush-bar" aria-hidden="true">
          <div className="brush-bar-fill" style={{ width: `${progress}%` }} />
        </div>
      </div>

      <div className="review-layout">
        <article className="flashcard" aria-label="Flashcard">
          {card.is_new && <span className="badge">New</span>}
          <p className="flashcard-hanzi" lang="zh-Hans">{word.simplified}</p>
          {user.settings.show_traditional && word.traditional !== word.simplified && (
            <p className="flashcard-trad" lang="zh-Hant">{word.traditional}</p>
          )}
          {state.revealed ? (
            <>
              <p className="flashcard-pinyin"><ToneText pinyin={word.pinyin} tones={word.tones} /></p>
              <p className="flashcard-meaning">{word.meaning}</p>
              <SpeakButton text={word.simplified} onSpeaking={setSpeaking} />
              <WordExamples key={word.simplified} word={word.simplified} compact />
            </>
          ) : (
            <button type="button" className="secondary reveal" onClick={reveal}>Show answer <kbd>Space</kbd></button>
          )}
        </article>
        <aside className="review-tutor">
          <TutorSays mood={mood} size={user.settings.avatar_size}>
            {state.revealed
              ? "How well did you know it? Be honest: that's what makes the timing work."
              : state.lastRating && state.lastRating >= 3
                ? PRAISE[done % PRAISE.length]
                : "Say it aloud first, then check."}
          </TutorSays>
        </aside>
      </div>

      <div className="ratings" aria-label="Rate your answer">
        {RATINGS.map((r) => (
          <button key={r.value} type="button" className="rating" data-rating={r.key} disabled={!state.revealed}
            onClick={() => void rate(r.value)}>
            <strong>{r.label}</strong>
            <span>{card.next_intervals[r.key]} · key {r.value}</span>
          </button>
        ))}
      </div>
      {state.error && <p className="form-error" role="alert">{state.error}</p>}
      <p className="muted small">Space shows the answer. Each rating sets when the card comes back.</p>
    </section>
  );
}
