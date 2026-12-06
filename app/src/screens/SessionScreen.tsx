/**
 * The daily timed session: the level's routine blocks one after another, each
 * with a countdown and the right tool for the job. Blocks can be taken in any
 * order; time spent is saved as you go.
 */
import { useMemo, useState } from "react";
import { TutorSays, type AvatarMood } from "../components/Avatar";
import { DialoguePlayer, type DialogueLine } from "../components/DialoguePlayer";
import { useApi } from "../hooks/useApi";
import { useUser } from "../hooks/useSession";
import { useStudySession } from "../hooks/useStudySession";
import { getLevel, getWeek } from "../services/curriculumService";
import { formatClock } from "../services/studyService";
import { NewWords } from "./LearnScreen";
import { ReadScreen } from "./ReadScreen";
import { ReviewScreen } from "./ReviewScreen";
import { WriteScreen } from "./WriteScreen";

export function SessionScreen({ onExit }: { onExit: () => void }) {
  const user = useUser();
  const { session, error, active, elapsed, paused, setPaused, goTo, finishBlock } = useStudySession();
  const [speaking, setSpeaking] = useState(false);
  const level = session?.level ?? user.settings.current_level;
  const week = session?.week ?? 1;
  const detail = useApi(() => getLevel(level), [level]);
  const weekData = useApi(() => getWeek(level, week), [level, week]);

  const dialogue = useMemo(() => {
    if (detail.state !== "ready") return null;
    const opened = detail.data.dialogues.filter((d) => d.week <= week);
    return opened.length ? opened[opened.length - 1] : null;
  }, [detail, week]);

  const wordLines: DialogueLine[] = useMemo(
    () => (weekData.state === "ready" ? weekData.data.words.slice(0, 12).map((w) => ({ speaker: "", chinese: w.simplified, pinyin: w.pinyin, english: w.meaning })) : []),
    [weekData],
  );

  if (error && !session) return <p className="form-error" role="alert">{error}</p>;
  if (!session) return <p className="muted" role="status">Setting up today's session…</p>;

  const block = session.blocks[active];
  const remaining = block.minutes * 60 - elapsed;
  const allDone = session.blocks.every((b) => b.done);
  const totalSpent = session.blocks.reduce((sum, b, i) => sum + (i === active ? elapsed : b.seconds_spent), 0);
  const totalPlanned = session.minutes_planned * 60;
  const mood: AvatarMood = speaking ? "speaking" : allDone ? "happy" : remaining < 0 ? "happy" : "calm";

  return (
    <section className="session" aria-labelledby="session-title">
      <div className="session-bar">
        <div>
          <p className="eyebrow">Level {session.level} · Week {session.week} · {session.day}</p>
          <h1 className="page-title" id="session-title">Today's session</h1>
        </div>
        <div className="session-clock" data-over={remaining < 0} aria-live="off">
          <span className="clock-label">{block.title}</span>
          <span className="clock-time">{formatClock(remaining)}</span>
        </div>
        <div className="row-gap">
          <button type="button" className="secondary" onClick={() => setPaused(!paused)}>{paused ? "Resume" : "Pause"}</button>
          <button type="button" className="secondary" onClick={onExit}>Leave</button>
        </div>
      </div>

      <div className="blocks" role="tablist" aria-label="Session blocks">
        {session.blocks.map((b, i) => (
          <button key={b.kind} type="button" role="tab" aria-selected={i === active} className="block block-button"
            data-current={i === active} data-done={b.done} onClick={() => void goTo(i)}>
            <div className="block-name">{b.done ? "✓ " : ""}{b.title}</div>
            <div className="block-min">{b.minutes} min</div>
          </button>
        ))}
      </div>
      <div className="brush-bar" aria-hidden="true">
        <div className="brush-bar-fill" style={{ width: `${Math.min(100, (totalSpent / totalPlanned) * 100)}%` }} />
      </div>

      {allDone ? (
        <div className="panel">
          <TutorSays mood="happy" gesture="wave" size={user.settings.avatar_size}>
            今天的学习完成了！ Today's study is done: {Math.round(totalSpent / 60)} minutes. Come back tomorrow to keep your streak.
          </TutorSays>
          <div className="form-actions"><button type="button" className="start" onClick={onExit}>Back to Today</button></div>
        </div>
      ) : (
        <>
          <div className="session-guide">
            <TutorSays mood={mood} size="small">
              {remaining < 0 ? `Time's up for ${block.title.toLowerCase()}. Finish your thought, then move on.` : block.detail}
            </TutorSays>
            <button type="button" className="start" onClick={() => void finishBlock()}>Done with {block.title.toLowerCase()}</button>
          </div>

          <div className="session-body">
            {block.kind === "review" && <ReviewScreen onLearn={() => void finishBlock()} />}
            {block.kind === "new" && <NewWords onReview={() => void finishBlock()} />}
            {block.kind === "listening" && (
              dialogue ? <DialoguePlayer key="listen" title={`Dialogue ${dialogue.number}: ${dialogue.title}`} lines={dialogue.lines} mode="listen" onSpeaking={setSpeaking} />
                : <DialoguePlayer key="listen-words" title="This week's words" lines={wordLines} mode="listen" onSpeaking={setSpeaking} />
            )}
            {block.kind === "speaking" && (
              dialogue ? <DialoguePlayer key="speak" title={`Dialogue ${dialogue.number}: ${dialogue.title}`} lines={dialogue.lines} mode="speak" onSpeaking={setSpeaking} />
                : <DialoguePlayer key="speak-words" title="Say each word aloud, then use it in a sentence" lines={wordLines} mode="speak" onSpeaking={setSpeaking} />
            )}
            {block.kind === "writing" && <WriteScreen />}
            {block.kind === "reading" && <ReadScreen />}
            {!["review", "new", "listening", "speaking", "writing", "reading"].includes(block.kind) && (
              <div className="panel"><p>{block.detail}</p><p className="muted">This block's own tool arrives in a later milestone. Use the timer and tick it off when done.</p></div>
            )}
          </div>
        </>
      )}
      {error && <p className="form-error" role="alert">{error}</p>}
    </section>
  );
}
