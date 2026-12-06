import { useState, type FormEvent } from "react";
import { friendlyMessage } from "../api/errors";
import { TutorSays } from "../components/Avatar";
import { GrammarDrills } from "../components/GrammarDrills";
import { HanziCanvas } from "../components/HanziCanvas";
import { SpeakButton } from "../components/SpeakButton";
import { WordExamples } from "../components/WordExamples";
import { ToneText } from "../components/ToneText";
import { useApi } from "../hooks/useApi";
import { useUser } from "../hooks/useSession";
import { addCards, getDeckSummary, getNewWords } from "../services/cardsService";
import type { Word } from "../services/curriculumService";
import { searchDictionary, type DictionaryEntry } from "../services/referenceService";

type Tab = "new" | "grammar" | "dictionary";

export function LearnScreen({ onReview }: { onReview: () => void }) {
  const [tab, setTab] = useState<Tab>("new");
  return (
    <section aria-labelledby="learn-title">
      <div className="title-row">
        <h1 className="page-title" id="learn-title">Learn</h1>
        <div className="segmented" role="group" aria-label="Learn mode">
          <button type="button" aria-pressed={tab === "new"} onClick={() => setTab("new")}>New words</button>
          <button type="button" aria-pressed={tab === "grammar"} onClick={() => setTab("grammar")}>Grammar</button>
          <button type="button" aria-pressed={tab === "dictionary"} onClick={() => setTab("dictionary")}>Dictionary</button>
        </div>
      </div>
      {tab === "new" ? <NewWords onReview={onReview} /> : tab === "grammar" ? <GrammarDrills /> : <Dictionary />}
    </section>
  );
}

export function NewWords({ onReview }: { onReview: () => void }) {
  const user = useUser();
  const [round, setRound] = useState(0);
  const words = useApi(() => getNewWords(4), [round]);
  const summary = useApi(() => getDeckSummary(), [round]);
  const [index, setIndex] = useState(0);
  const [speaking, setSpeaking] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [added, setAdded] = useState(false);

  if (words.state === "loading") return <p className="muted" role="status">Finding this week's words…</p>;
  if (words.state === "error") return <p className="form-error" role="alert">{words.message}</p>;

  const list = words.data;
  if (list.length === 0) {
    return (
      <TutorSays mood="happy" size={user.settings.avatar_size}>
        You have every word up to this week in your reviews. New words open each week; meanwhile, keep reviewing.
      </TutorSays>
    );
  }

  const word: Word | undefined = list[index];
  const atEnd = index >= list.length;

  async function addAll() {
    setError(null);
    try {
      await addCards(list.map((w) => w.id));
      setAdded(true);
    } catch (caught) {
      setError(friendlyMessage(caught));
    }
  }

  function nextRound() {
    setAdded(false);
    setIndex(0);
    setRound((r) => r + 1);
  }

  return (
    <div className="learn">
      <p className="muted">
        {summary.state === "ready"
          ? `Level ${summary.data.level}, week ${summary.data.week}: ${summary.data.new_available} words waiting. Four at a time, as the plan says.`
          : "Four new words at a time, as the plan says."}
      </p>
      <ol className="steps" aria-label="Words in this set">
        {list.map((w, i) => (
          <li key={w.id} data-state={i < index ? "done" : i === index ? "current" : "todo"}>
            <button type="button" onClick={() => setIndex(i)} lang="zh-Hans">{w.simplified}</button>
          </li>
        ))}
        <li data-state={atEnd ? "current" : "todo"}><button type="button" onClick={() => setIndex(list.length)}>Add</button></li>
      </ol>

      {!atEnd && word ? (
        <div className="learn-card">
          <div className="learn-word">
            <p className="flashcard-hanzi" lang="zh-Hans">{word.simplified}</p>
            <p className="flashcard-pinyin"><ToneText pinyin={word.pinyin} tones={word.tones} /></p>
            <p className="flashcard-meaning">{word.meaning}</p>
            <div className="row-gap">
              <SpeakButton text={word.simplified} onSpeaking={setSpeaking} />
              <SpeakButton text={word.simplified} label="Slowly" speed="slow" onSpeaking={setSpeaking} />
            </div>
            <p className="muted small">Week {word.intro_week}{word.hsk_level ? ` · HSK ${word.hsk_level}` : ""}{word.pos ? ` · ${word.pos}` : ""}</p>
            <WordExamples word={word.simplified} />
          </div>
          <div className="learn-strokes">
            <div className="stroke-row">
              {[...word.simplified].slice(0, 3).map((ch) => (
                <HanziCanvas key={`${word.id}-${ch}`} character={ch} mode="watch" size={[...word.simplified].length > 1 ? 150 : 220} />
              ))}
            </div>
            <TutorSays key={word.id} mood={speaking ? "speaking" : "calm"} gesture="point" size="small">
              Listen, say it aloud three times, and watch the strokes.
            </TutorSays>
          </div>
          <div className="form-actions">
            <button type="button" className="secondary" disabled={index === 0} onClick={() => setIndex(index - 1)}>Back</button>
            <button type="button" className="start" onClick={() => setIndex(index + 1)}>Next</button>
          </div>
        </div>
      ) : (
        <div className="panel">
          {added ? (
            <>
              <TutorSays mood="happy" size={user.settings.avatar_size}>
                加油！ These {list.length} words are in your reviews now. Review them once today to lock them in.
              </TutorSays>
              <div className="form-actions">
                <button type="button" className="start" onClick={onReview}>Review now</button>
                <button type="button" className="secondary" onClick={nextRound}>Next four words</button>
              </div>
            </>
          ) : (
            <>
              <h2>Add these to your reviews</h2>
              <ul className="word-chips">
                {list.map((w) => (
                  <li key={w.id}><span className="chip-hanzi" lang="zh-Hans">{w.simplified}</span><ToneText pinyin={w.pinyin} tones={w.tones} /></li>
                ))}
              </ul>
              {error && <p className="form-error" role="alert">{error}</p>}
              <div className="form-actions">
                <button type="button" className="start" onClick={() => void addAll()}>Add {list.length} words</button>
              </div>
            </>
          )}
        </div>
      )}
    </div>
  );
}

function Dictionary() {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<DictionaryEntry[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [open, setOpen] = useState<number | null>(null);

  async function search(event: FormEvent) {
    event.preventDefault();
    if (!query.trim()) return;
    setBusy(true);
    setError(null);
    try {
      setResults(await searchDictionary(query.trim()));
      setOpen(null);
    } catch (caught) {
      setError(friendlyMessage(caught));
    } finally {
      setBusy(false);
    }
  }

  async function add(entry: DictionaryEntry) {
    if (entry.word_id === null) return;
    try {
      await addCards([entry.word_id]);
      setResults((list) => list?.map((e) => (e === entry ? { ...e, in_deck: true } : e)) ?? null);
    } catch (caught) {
      setError(friendlyMessage(caught));
    }
  }

  return (
    <div className="dictionary">
      <form className="search-row" onSubmit={search} role="search">
        <input className="search-input" value={query} onChange={(e) => setQuery(e.target.value)}
          placeholder="Search 汉字, pinyin (xiexie) or English" aria-label="Search the dictionary" autoFocus />
        <button type="submit" className="start" disabled={busy}>Search</button>
      </form>
      {error && <p className="form-error" role="alert">{error}</p>}
      {results && results.length === 0 && <p className="muted">No matches. Try fewer letters or another spelling.</p>}
      {results && results.length > 0 && (
        <ul className="dict-list">
          {results.map((e, i) => (
            <li key={`${e.simplified}-${e.pinyin_numbered}-${i}`} className="dict-row">
              <span className="dict-hanzi" lang="zh-Hans">{e.simplified}</span>
              <div className="dict-body">
                <div className="dict-head">
                  <ToneText pinyin={e.pinyin} tones={e.tones} />
                  {e.traditional !== e.simplified && <span className="muted" lang="zh-Hant">{e.traditional}</span>}
                  {e.app_level && <span className="badge">Level {e.app_level}</span>}
                </div>
                <p className="dict-meaning">{e.meanings.slice(0, 4).join("; ")}</p>
                {open === i ? <WordExamples word={e.simplified} compact /> : (
                  <button type="button" className="link-button small" onClick={() => setOpen(i)}>Example sentences</button>
                )}
              </div>
              <div className="dict-actions">
                <SpeakButton text={e.simplified} label="" />
                {e.word_id !== null && (
                  e.in_deck ? <span className="muted small">In reviews</span> :
                    <button type="button" className="secondary small" onClick={() => void add(e)}>Add to reviews</button>
                )}
              </div>
            </li>
          ))}
        </ul>
      )}
      <p className="muted small">Dictionary: CC-CEDICT (CC BY-SA 4.0).</p>
    </div>
  );
}
