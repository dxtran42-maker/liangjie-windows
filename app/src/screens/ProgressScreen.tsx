/** Progress: streak and time, a study calendar, words by level, and this week's review checklist. */
import { useEffect, useState } from "react";
import { friendlyMessage } from "../api/errors";
import { useApi } from "../hooks/useApi";
import { useUser } from "../hooks/useSession";
import { getCalendar, getProgressSummary, getWeeklyReview, localDay, saveWeeklyReview, type DayStats } from "../services/studyService";

const WEEKS_SHOWN = 26;

export function ProgressScreen() {
  const user = useUser();
  const summary = useApi(() => getProgressSummary(), []);
  const today = new Date();
  const start = new Date(today);
  start.setDate(start.getDate() - (WEEKS_SHOWN * 7 - 1));
  const calendar = useApi(() => getCalendar(localDay(start), localDay(today)), []);

  return (
    <section aria-labelledby="progress-title">
      <h1 className="page-title" id="progress-title">Progress</h1>
      {summary.state === "error" && <p className="form-error" role="alert">{summary.message}</p>}
      {summary.state === "ready" && (
        <>
          <div className="deck-row">
            <div className="deck-tile deck-tile-static"><strong>{summary.data.streak}</strong><span>day streak</span></div>
            <div className="deck-tile deck-tile-static"><strong>{summary.data.minutes_this_week}</strong><span>minutes this week (goal {user.settings.daily_minutes * 6})</span></div>
            <div className="deck-tile deck-tile-static"><strong>{summary.data.days_studied}</strong><span>study days in all</span></div>
            <div className="deck-tile deck-tile-static"><strong>{summary.data.reviews_total}</strong><span>flashcard reviews</span></div>
          </div>
          <p className="muted">
            Level {summary.data.level}, week {summary.data.week} of {summary.data.weeks_in_level}.
            {summary.data.next_checkpoint_week !== null && ` Next checkpoint: week ${summary.data.next_checkpoint_week}.`}
          </p>
        </>
      )}

      <div className="panel">
        <h2>Study calendar</h2>
        {calendar.state === "ready" ? <Heatmap days={calendar.data} start={start} weeks={WEEKS_SHOWN} /> : <p className="muted">Loading…</p>}
      </div>

      {summary.state === "ready" && (
        <div className="panel">
          <h2>Words</h2>
          <div className="level-bars">
            {summary.data.words.map((w) => (
              <div key={w.level} className="level-bar">
                <span className="level-bar-label">Level {w.level}</span>
                <span className="level-bar-track" aria-label={`${w.in_deck} of ${w.total} words started, ${w.learned} well known`}>
                  <span className="level-bar-deck" style={{ width: `${(w.in_deck / Math.max(w.total, 1)) * 100}%` }} />
                  <span className="level-bar-known" style={{ width: `${(w.learned / Math.max(w.total, 1)) * 100}%` }} />
                </span>
                <span className="level-bar-num">{w.in_deck} / {w.total.toLocaleString()}</span>
              </div>
            ))}
          </div>
          <p className="muted small">Dark: well known (reviewed at 3 weeks or more). Light: started.</p>
        </div>
      )}

      {summary.state === "ready" && <WeeklyReviewPanel level={summary.data.level} week={summary.data.week} />}
    </section>
  );
}

function Heatmap({ days, start, weeks }: { days: DayStats[]; start: Date; weeks: number }) {
  const byDay = new Map(days.map((d) => [d.day, d]));
  // Columns are weeks starting Monday.
  const first = new Date(start);
  first.setDate(first.getDate() - ((first.getDay() + 6) % 7));
  const todayKey = localDay();
  const cells = [];
  for (let w = 0; w < weeks + 1; w++) {
    for (let d = 0; d < 7; d++) {
      const date = new Date(first);
      date.setDate(first.getDate() + w * 7 + d);
      const key = localDay(date);
      if (key > todayKey) continue;
      const stats = byDay.get(key);
      const minutes = stats?.minutes ?? 0;
      const level = stats ? (minutes >= 40 ? 4 : minutes >= 20 ? 3 : minutes >= 5 || stats.reviews >= 20 ? 2 : stats.blocks_done || stats.reviews ? 1 : 0) : 0;
      cells.push(
        <span key={key} className="heat" data-level={level} style={{ gridColumn: w + 1, gridRow: d + 1 }}
          title={`${key}: ${minutes} min, ${stats?.reviews ?? 0} reviews`} />,
      );
    }
  }
  return (
    <div className="heatmap-wrap">
      <div className="heatmap-days" aria-hidden="true"><span>Mon</span><span /><span>Wed</span><span /><span>Fri</span><span /><span>Sun</span></div>
      <div className="heatmap" role="img" aria-label="Study days over the last six months">{cells}</div>
    </div>
  );
}

function WeeklyReviewPanel({ level, week }: { level: number; week: number }) {
  const data = useApi(() => getWeeklyReview(level, week), [level, week]);
  const [checked, setChecked] = useState<number[]>([]);
  const [note, setNote] = useState("");
  const [message, setMessage] = useState<string | null>(null);

  useEffect(() => {
    if (data.state === "ready") {
      setChecked(data.data.checked);
      setNote(data.data.note);
    }
  }, [data]);

  if (data.state !== "ready") return null;

  async function save(nextChecked = checked) {
    try {
      await saveWeeklyReview(level, week, nextChecked, note);
      setMessage("Saved.");
    } catch (e) {
      setMessage(friendlyMessage(e));
    }
  }

  function toggle(i: number) {
    const next = checked.includes(i) ? checked.filter((x) => x !== i) : [...checked, i];
    setChecked(next);
    void save(next);
  }

  return (
    <div className="panel">
      <h2>Week {week} review</h2>
      <p className="muted small">
        This week so far: {data.data.days_studied} study day{data.data.days_studied === 1 ? "" : "s"}, {data.data.minutes} minutes, {data.data.reviews} reviews, {data.data.new_cards} new words.
      </p>
      <ul className="checklist">
        {data.data.items.map((item, i) => (
          <li key={i}>
            <label className="check"><input type="checkbox" checked={checked.includes(i)} onChange={() => toggle(i)} />{item}</label>
          </li>
        ))}
      </ul>
      <label className="field">
        <span>Notes for your tutor</span>
        <textarea className="note" rows={3} value={note} onChange={(e) => setNote(e.target.value)} onBlur={() => void save()}
          placeholder="What felt hard this week? Tones, a pattern, a character…" />
      </label>
      {message && <p className="form-saved" role="status">{message}</p>}
    </div>
  );
}
