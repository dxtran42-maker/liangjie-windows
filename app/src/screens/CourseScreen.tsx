/** The level map: five levels as a path, and the chosen level's weeks with themes, checkpoints and progress. */
import { useState } from "react";
import { ToneText } from "../components/ToneText";
import { useApi } from "../hooks/useApi";
import { useUser } from "../hooks/useSession";
import { currentWeek, getLevel, getLevels, getWeek } from "../services/curriculumService";
import { getLevelProgress } from "../services/studyService";

export function CourseScreen() {
  const user = useUser();
  const myLevel = user.settings.current_level;
  const [level, setLevel] = useState(myLevel);
  const levels = useApi(() => getLevels(), []);
  const detail = useApi(() => getLevel(level), [level]);
  const progress = useApi(() => getLevelProgress(level), [level]);
  const weeksInLevel = detail.state === "ready" ? Math.max(detail.data.weeks.length, 1) : 24;
  const myWeek = currentWeek(user.settings.start_date, weeksInLevel);
  const [openWeek, setOpenWeek] = useState<number | null>(null);

  return (
    <section aria-labelledby="course-title">
      <h1 className="page-title" id="course-title">Course</h1>
      {levels.state === "ready" && (
        <ol className="level-path" aria-label="Levels">
          {levels.data.map((l) => (
            <li key={l.number} data-state={l.number < myLevel ? "done" : l.number === myLevel ? "current" : "todo"}>
              <button type="button" aria-pressed={l.number === level} onClick={() => { setLevel(l.number); setOpenWeek(null); }}>
                <span className="level-num">{l.number}</span>
                <span className="level-name">{l.name}</span>
                <span className="level-meta">HSK {l.hsk} · {l.words.toLocaleString()} words</span>
              </button>
            </li>
          ))}
        </ol>
      )}

      {detail.state === "error" && <p className="form-error" role="alert">{detail.message}</p>}
      {detail.state === "ready" && (
        <>
          <p className="muted">
            {detail.data.level.finish_line}. {detail.data.level.weeks} weeks at {detail.data.level.daily_minutes} minutes a day.
          </p>
          {detail.data.weeks.length === 0 ? (
            <div className="panel"><p>The week-by-week calendar for Level {level} arrives with milestone W6.</p></div>
          ) : (
            <div className="week-grid">
              {detail.data.weeks.map((w) => {
                const p = progress.state === "ready" ? progress.data.find((x) => x.week === w.week) : undefined;
                const state = level < myLevel || (level === myLevel && w.week < myWeek) ? "past" : level === myLevel && w.week === myWeek ? "current" : "future";
                return (
                  <button key={w.week} type="button" className="week-card" data-state={state} data-checkpoint={w.checkpoint}
                    aria-pressed={openWeek === w.week} onClick={() => setOpenWeek(openWeek === w.week ? null : w.week)}>
                    <span className="week-num">Week {w.week}{w.checkpoint && <span className="badge">Checkpoint</span>}</span>
                    <span className="week-theme">{w.theme}</span>
                    {p && p.words_total > 0 && (
                      <span className="week-bar" aria-label={`${p.words_in_deck} of ${p.words_total} words in your deck`}>
                        <span style={{ width: `${(p.words_in_deck / p.words_total) * 100}%` }} />
                      </span>
                    )}
                  </button>
                );
              })}
            </div>
          )}
          {openWeek !== null && <WeekPanel level={level} week={openWeek} />}
        </>
      )}
    </section>
  );
}

function WeekPanel({ level, week }: { level: number; week: number }) {
  const data = useApi(() => getWeek(level, week), [level, week]);
  if (data.state !== "ready") return <p className="muted">{data.state === "error" ? data.message : "Loading…"}</p>;
  const d = data.data;
  return (
    <div className="panel week-detail" aria-live="polite">
      <h2>Week {week}: {d.week.theme}</h2>
      <dl className="week-facts">
        <dt>Grammar</dt><dd>{d.week.grammar}</dd>
        <dt>You produce</dt><dd>{d.week.produce}</dd>
        {d.checkpoint && (<><dt>Checkpoint</dt><dd>{d.checkpoint.task}. <em>Pass mark:</em> {d.checkpoint.pass_mark}</dd></>)}
      </dl>
      {d.grammar.map((g) => (
        <p key={g.number} className="pattern-line">
          <strong>Pattern {g.number}: {g.pattern}</strong> <span lang="zh-Hans">{g.example}</span> <ToneText pinyin={g.pinyin} /> <span className="muted">{g.meaning}</span>
        </p>
      ))}
      {d.dialogues.map((dl) => <p key={dl.number} className="muted">Dialogue {dl.number}: {dl.title}</p>)}
      {d.words.length > 0 && (
        <ul className="word-chips" aria-label={`Words for week ${week}`}>
          {d.words.map((w) => (
            <li key={w.id} title={w.meaning}><span className="chip-hanzi" lang="zh-Hans">{w.simplified}</span><ToneText pinyin={w.pinyin} tones={w.tones} /></li>
          ))}
        </ul>
      )}
    </div>
  );
}
