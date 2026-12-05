/**
 * Today: where the learner is in the course and what today's study holds.
 * Shows the live week, routine, deck and new words; Start opens the timed session.
 */
import { useApi } from "../hooks/useApi";
import { useUser } from "../hooks/useSession";
import { currentWeek, getLevel, getWeek } from "../services/curriculumService";
import { ToneText } from "../components/ToneText";
import type { ScreenId } from "../components/Sidebar";
import { getDeckSummary } from "../services/cardsService";

function greeting(now = new Date()): string {
  const hour = now.getHours();
  return hour < 12 ? "Good morning" : hour < 18 ? "Good afternoon" : "Good evening";
}

export function TodayScreen({ serverOnline, onNavigate }: { serverOnline: boolean; onNavigate: (screen: ScreenId) => void }) {
  const user = useUser();
  const level = user.settings.current_level;
  const detail = useApi(() => getLevel(level), [level]);
  const totalWeeks = detail.state === "ready" ? Math.max(detail.data.weeks.length, 1) : 24;
  const week = currentWeek(user.settings.start_date, totalWeeks);
  const weekDetail = useApi(() => getWeek(level, week), [level, week]);
  const deck = useApi(() => getDeckSummary(), [level, week]);

  if (detail.state === "error") return <p className="form-error" role="alert">{detail.message}</p>;

  const theme = weekDetail.state === "ready" ? weekDetail.data.week.theme : "";
  const words = weekDetail.state === "ready" ? weekDetail.data.words : [];
  const routine = detail.state === "ready" ? detail.data.routine : [];
  const minutes = routine.reduce((sum, block) => sum + block.minutes, 0);

  return (
    <section aria-labelledby="today-title">
      <p className="eyebrow">
        {greeting()}, {user.display_name}
      </p>
      <h1 className="page-title" id="today-title">
        Level {level} · Week {week}
        {theme && <span className="page-title-sub"> · {theme}</span>}
      </h1>
      {!user.settings.start_date && (
        <p className="hint">Set your course start date in Settings and Today follows the calendar.</p>
      )}

      {words.length > 0 && (
        <div className="hero">
          <p className="hero-hanzi" lang="zh-Hans">{words.slice(0, 2).map((w) => w.simplified).join(" ")}</p>
          <span className="hero-gloss">
            <ToneText pinyin={words.slice(0, 2).map((w) => w.pinyin).join(", ")} /> : two of this week's {words.length} new words
          </span>
        </div>
      )}

      <div className="blocks">
        {routine.map((block, index) => (
          <div className="block" key={block.kind} data-current={index === 0} title={block.detail}>
            <div className="block-name">{block.title}</div>
            <div className="block-min">{block.minutes} min</div>
          </div>
        ))}
      </div>
      <div className="brush-bar" aria-hidden="true">
        <div className="brush-bar-fill" style={{ width: "0%" }} />
      </div>
      <div className="start-row">
        <button type="button" className="start" disabled={!serverOnline} onClick={() => onNavigate("session")}>
          Start {minutes ? `${minutes}-minute ` : ""}session
        </button>
        <span className="start-note">
          {serverOnline ? "Five blocks with a timer each. Your place is saved if you stop." : "Start the server to begin."}
        </span>
      </div>

      {deck.state === "ready" && (
        <div className="deck-row">
          <button type="button" className="deck-tile" onClick={() => onNavigate("review")}>
            <strong>{deck.data.due_now}</strong>
            <span>cards due now</span>
          </button>
          <button type="button" className="deck-tile" onClick={() => onNavigate("learn")}>
            <strong>{deck.data.new_available}</strong>
            <span>new words waiting</span>
          </button>
          <div className="deck-tile deck-tile-static">
            <strong>{deck.data.reviewed_today}</strong>
            <span>reviewed today</span>
          </div>
          <div className="deck-tile deck-tile-static">
            <strong>{deck.data.total_cards}</strong>
            <span>words in your deck</span>
          </div>
        </div>
      )}

      {weekDetail.state === "ready" && (
        <div className="panel week-panel">
          <h2>This week</h2>
          <dl className="week-facts">
            <dt>Grammar</dt>
            <dd>{weekDetail.data.week.grammar}</dd>
            <dt>You produce</dt>
            <dd>{weekDetail.data.week.produce}</dd>
          </dl>
          {words.length > 0 && (
            <ul className="word-chips" aria-label="New words this week">
              {words.map((w) => (
                <li key={w.id} title={w.meaning}>
                  <span lang="zh-Hans" className="chip-hanzi">{w.simplified}</span>
                  <ToneText pinyin={w.pinyin} tones={w.tones} />
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </section>
  );
}
