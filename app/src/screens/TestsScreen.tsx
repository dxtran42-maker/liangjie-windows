/** Checkpoint self-tests: words, tones and sentences marked by the app, then the plan's spoken task, marked by you. */
import { useState } from "react";
import { friendlyMessage } from "../api/errors";
import { TutorSays } from "../components/Avatar";
import { ToneText } from "../components/ToneText";
import { useApi } from "../hooks/useApi";
import { useUser } from "../hooks/useSession";
import { speak } from "../services/audioService";
import { getCheckpoints, getPaper, nextSection, PASS_PERCENT, submitTest, type Paper, type Section, type TestResult } from "../services/testsService";

export function TestsScreen() {
  const [taking, setTaking] = useState<{ level: number; week: number } | null>(null);
  const [round, setRound] = useState(0);
  const list = useApi(() => getCheckpoints(), [round]);

  if (taking) return <TakeTest {...taking} onDone={() => { setTaking(null); setRound((r) => r + 1); }} />;

  return (
    <section aria-labelledby="tests-title">
      <h1 className="page-title" id="tests-title">Tests</h1>
      <p className="muted">Pass each checkpoint before moving on. If you miss one, the plan says to repeat the last two weeks rather than pressing ahead.</p>
      {list.state === "error" && <p className="form-error" role="alert">{list.message}</p>}
      {list.state === "ready" && (
        <div className="test-list">
          {list.data.map((c) => (
            <article key={`${c.level}-${c.week}`} className="panel test-card" data-passed={c.passed}>
              <div className="test-head">
                <h2>Level {c.level} · Week {c.week} checkpoint</h2>
                {c.passed ? <span className="badge badge-jade">Passed</span> : c.attempts ? <span className="badge">Best {c.best_score}%</span> : null}
              </div>
              <p><strong>Spoken task:</strong> {c.task}.</p>
              <p className="muted small"><strong>Pass mark:</strong> {c.pass_mark}.</p>
              <div className="form-actions">
                <button type="button" className={c.available ? "start" : "secondary"} onClick={() => setTaking({ level: c.level, week: c.week })}>
                  {c.attempts ? "Take it again" : c.available ? "Take the test" : "Try it early"}
                </button>
                {c.last_at && <span className="muted small">Last taken {c.last_at.toLocaleDateString()}</span>}
              </div>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}

function TakeTest({ level, week, onDone }: { level: number; week: number; onDone: () => void }) {
  const user = useUser();
  const paper = useApi(() => getPaper(level, week), [level, week]);
  const [section, setSection] = useState<Section | null>(null);
  const [q, setQ] = useState(0);
  const [words, setWords] = useState<number[]>([]);
  const [tones, setTones] = useState<number[]>([]);
  const [sentences, setSentences] = useState<string[][]>([]);
  const [order, setOrder] = useState<number[]>([]);
  const [selfPassed, setSelfPassed] = useState(false);
  const [result, setResult] = useState<TestResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  if (paper.state !== "ready") return <p className="muted">{paper.state === "error" ? paper.message : "Preparing your paper…"}</p>;
  const p: Paper = paper.data;
  const current = section ?? nextSection(p, null);

  function advance(nextQ: number, length: number) {
    if (nextQ < length) setQ(nextQ);
    else {
      setSection(nextSection(p, current));
      setQ(0);
    }
  }

  async function finish() {
    setError(null);
    try {
      setResult(await submitTest(level, week, { seed: p.seed, words, tones, sentences, self_passed: selfPassed }));
    } catch (e) {
      setError(friendlyMessage(e));
    }
  }

  if (result) {
    return (
      <section className="test-result" aria-labelledby="result-title">
        <h1 className="page-title" id="result-title">Week {week} checkpoint: {result.passed ? "passed" : "not yet"}</h1>
        <TutorSays mood={result.passed ? "happy" : "thinking"} size={user.settings.avatar_size}>
          {result.passed
            ? "恭喜！ Congratulations. You're ready for the next stretch."
            : result.score < PASS_PERCENT
              ? `You scored ${result.score}%; ${PASS_PERCENT}% passes. Repeat the last two weeks, then try again.`
              : "The written parts passed. Finish the spoken task with a tutor or a recording, then take it again."}
        </TutorSays>
        <div className="deck-row">
          <div className="deck-tile deck-tile-static"><strong>{result.score}%</strong><span>overall (pass {PASS_PERCENT}%)</span></div>
          <div className="deck-tile deck-tile-static"><strong>{result.words_right}/{result.words_total}</strong><span>word meanings</span></div>
          <div className="deck-tile deck-tile-static"><strong>{result.tones_right}/{result.tones_total}</strong><span>tones heard</span></div>
          <div className="deck-tile deck-tile-static"><strong>{result.sentences_right}/{result.sentences_total}</strong><span>sentences</span></div>
        </div>
        {result.missed_words.length > 0 && (
          <div className="panel">
            <h2>Worth another look</h2>
            <ul className="word-chips">{result.missed_words.map((w) => <li key={w}><span className="chip-hanzi" lang="zh-Hans">{w}</span></li>)}</ul>
          </div>
        )}
        <div className="form-actions"><button type="button" className="start" onClick={onDone}>Back to tests</button></div>
      </section>
    );
  }

  const parts: Section[] = ["words", "tones", "sentences", "task"];
  return (
    <section className="take-test" aria-labelledby="test-title">
      <div className="title-row">
        <h1 className="page-title" id="test-title">Week {week} checkpoint</h1>
        <ol className="test-steps">
          {parts.map((s) => (
            <li key={s} data-state={s === current ? "current" : parts.indexOf(s) < parts.indexOf(current) ? "done" : "todo"}>
              {s === "words" ? "Words" : s === "tones" ? "Tones" : s === "sentences" ? "Sentences" : "Spoken task"}
            </li>
          ))}
        </ol>
      </div>

      {current === "words" && p.words[q] && (
        <div className="panel test-question">
          <p className="muted">Word {q + 1} of {p.words.length}: what does it mean?</p>
          <p className="flashcard-hanzi" lang="zh-Hans">{p.words[q].simplified}</p>
          <div className="option-grid">
            {p.words[q].options.map((option, i) => (
              <button key={i} type="button" className="option" onClick={() => { setWords([...words, i]); advance(q + 1, p.words.length); }}>{option}</button>
            ))}
          </div>
        </div>
      )}

      {current === "tones" && p.tones[q] && (
        <div className="panel test-question">
          <p className="muted">Sound {q + 1} of {p.tones.length}: which tone?</p>
          <button type="button" className="play-big" aria-label="Play" onClick={() => void speak(p.tones[q].character)}>
            <svg width="40" height="40" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M8 5v14l11-7z" /></svg>
          </button>
          <div className="tone-options">
            {([1, 2, 3, 4] as const).map((t) => (
              <button key={t} type="button" className="tone-option" onClick={() => { setTones([...tones, t]); advance(q + 1, p.tones.length); }}>
                <span className={`tone-mark tone-${t}`}>{({ 1: "ā", 2: "á", 3: "ǎ", 4: "à" } as const)[t]}</span>
                <span>Tone {t}</span>
              </button>
            ))}
          </div>
        </div>
      )}

      {current === "sentences" && p.sentences[q] && (
        <div className="panel test-question">
          <p className="muted">Sentence {q + 1} of {p.sentences.length}: put it in order.</p>
          <p className="grammar-english">“{p.sentences[q].english}”</p>
          <div className="answer-line">
            {order.map((pi, i) => (
              <button key={i} type="button" className="piece placed" lang="zh-Hans" onClick={() => setOrder(order.filter((_, j) => j !== i))}>{p.sentences[q].shuffled[pi]}</button>
            ))}
          </div>
          <div className="pieces">
            {p.sentences[q].shuffled.map((piece, i) => (
              <button key={i} type="button" className="piece" lang="zh-Hans" disabled={order.includes(i)} onClick={() => setOrder([...order, i])}>{piece}</button>
            ))}
          </div>
          <div className="form-actions">
            <button type="button" className="start" disabled={order.length !== p.sentences[q].shuffled.length}
              onClick={() => { setSentences([...sentences, order.map((i) => p.sentences[q].shuffled[i])]); setOrder([]); advance(q + 1, p.sentences.length); }}>
              Next
            </button>
          </div>
        </div>
      )}

      {current === "task" && (
        <div className="panel test-question">
          <h2>The spoken task</h2>
          <p>{p.task}.</p>
          <p className="muted"><strong>Pass mark:</strong> {p.pass_mark}.</p>
          <p className="muted small">Do this with your tutor, or record yourself in Pronounce and play it back honestly. Pinyin examples for reading aloud: <ToneText pinyin="nǐ hǎo, xièxie, zàijiàn" />.</p>
          <label className="check"><input type="checkbox" checked={selfPassed} onChange={(e) => setSelfPassed(e.target.checked)} />I did the task and met the pass mark</label>
          {error && <p className="form-error" role="alert">{error}</p>}
          <div className="form-actions">
            <button type="button" className="start" onClick={() => void finish()}>Finish and mark</button>
            <button type="button" className="secondary" onClick={onDone}>Leave without saving</button>
          </div>
        </div>
      )}
    </section>
  );
}
