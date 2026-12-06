import { useState, type FormEvent } from "react";
import { friendlyMessage } from "../api/errors";
import { SpeakButton } from "../components/SpeakButton";
import { WordExamples } from "../components/WordExamples";
import { ToneText } from "../components/ToneText";
import { useApi } from "../hooks/useApi";
import { addCards } from "../services/cardsService";
import { deleteStory, generateStory, getReading, getReadings, segmentText, type DictionaryEntry, type TextToken } from "../services/referenceService";

export function ReadScreen() {
  const [openId, setOpenId] = useState<string | null>(null);
  return openId ? <ReadingView id={openId} onBack={() => setOpenId(null)} /> : <ReadingList onOpen={setOpenId} />;
}

function ReadingList({ onOpen }: { onOpen: (id: string) => void }) {
  const list = useApi(() => getReadings(), []);
  const [topic, setTopic] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function write(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const story = await generateStory(topic.trim());
      onOpen(story.id);
    } catch (caught) {
      setError(friendlyMessage(caught));
      setBusy(false);
    }
  }

  return (
    <section aria-labelledby="read-title">
      <h1 className="page-title" id="read-title">Reading room</h1>
      <p className="muted">Short texts built from the words you have met. Click any word to see it.</p>
      <form className="panel story-form" onSubmit={(e) => void write(e)}>
        <h2>A new story, just for you</h2>
        <p className="muted small">Lín lǎoshī asks Gemini for a story at your level and week, using the words you know.</p>
        <div className="search-row">
          <input className="search-input" value={topic} onChange={(e) => setTopic(e.target.value)} maxLength={120} disabled={busy}
            placeholder="Topic (optional), for example: a rainy day, my cat, a trip to the market" aria-label="Story topic" />
          <button type="submit" className="start" disabled={busy}>{busy ? "Writing…" : "Write me a story"}</button>
        </div>
        {error && <p className="form-error" role="alert">{error}</p>}
      </form>
      {list.state === "loading" && <p className="muted" role="status">Loading…</p>}
      {list.state === "error" && <p className="form-error" role="alert">{list.message}</p>}
      {list.state === "ready" && (
        <ul className="reading-list">
          {list.data.map((r) => (
            <li key={r.id}>
              <button type="button" className="reading-item" onClick={() => onOpen(r.id)} data-locked={!r.unlocked}>
                <span className="reading-title" lang="zh-Hans">{r.title}</span>
                <span className="reading-en">{r.english_title}</span>
                <span className="muted small">{r.source === "ai" ? "Written for you by AI · " : ""}Level {r.level} · week {r.week} · {r.characters} characters{r.unlocked ? "" : " · opens later"}</span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

function ReadingView({ id, onBack }: { id: string; onBack: () => void }) {
  const reading = useApi(async () => {
    const r = await getReading(id);
    return { reading: r, tokens: await segmentText(r.text) };
  }, [id]);
  const [showPinyin, setShowPinyin] = useState(false);
  const [showEnglish, setShowEnglish] = useState(false);
  const [selected, setSelected] = useState<TextToken | null>(null);
  const [deleteError, setDeleteError] = useState<string | null>(null);

  if (reading.state === "loading") return <p className="muted" role="status">Opening the text…</p>;
  if (reading.state === "error") return <p className="form-error" role="alert">{reading.message}</p>;
  const { reading: r, tokens } = reading.data;

  return (
    <section aria-labelledby="reading-title">
      <div className="row-gap">
        <button type="button" className="link-button" onClick={onBack}>← All readings</button>
        {r.source === "ai" && (
          <button type="button" className="link-button" onClick={() => void deleteStory(r.id).then(onBack, (caught) => setDeleteError(friendlyMessage(caught)))}>Delete this story</button>
        )}
      </div>
      {deleteError && <p className="form-error" role="alert">{deleteError}</p>}
      <div className="title-row">
        <h1 className="page-title" id="reading-title"><span lang="zh-Hans">{r.title}</span> <span className="page-title-sub">{r.english_title}</span></h1>
        <div className="row-gap">
          <label className="check"><input type="checkbox" checked={showPinyin} onChange={(e) => setShowPinyin(e.target.checked)} />Pinyin</label>
          <label className="check"><input type="checkbox" checked={showEnglish} onChange={(e) => setShowEnglish(e.target.checked)} />English</label>
          <SpeakButton text={r.text} label="Read aloud" />
        </div>
      </div>
      <div className="reading-layout">
        <div className="panel reading-text" lang="zh-Hans">
          {tokens.map((t, i) =>
            t.is_word ? (
              <button key={i} type="button" className="reading-word" data-selected={selected === t} onClick={() => setSelected(t)}>
                {showPinyin ? (
                  <ruby>{t.text}<rt><ToneText pinyin={t.entries[0]?.pinyin ?? ""} tones={t.entries[0]?.tones} /></rt></ruby>
                ) : t.text}
              </button>
            ) : (
              <span key={i}>{t.text}</span>
            ),
          )}
          {showEnglish && <p className="reading-english" lang="en">{r.english}</p>}
        </div>
        <aside className="panel word-panel" aria-live="polite">
          {selected ? <WordDetail entries={selected.entries} /> : <p className="muted">Click a word to see its pinyin and meaning.</p>}
        </aside>
      </div>
    </section>
  );
}

function WordDetail({ entries }: { entries: DictionaryEntry[] }) {
  const [state, setState] = useState<Record<number, "added" | string>>({});
  const first = entries[0];
  if (!first) return null;

  async function add(entry: DictionaryEntry) {
    if (entry.word_id === null) return;
    try {
      await addCards([entry.word_id]);
      setState((s) => ({ ...s, [entry.word_id as number]: "added" }));
    } catch (caught) {
      setState((s) => ({ ...s, [entry.word_id as number]: friendlyMessage(caught) }));
    }
  }

  return (
    <div className="word-detail">
      <p className="flashcard-hanzi small-hanzi" lang="zh-Hans">{first.simplified}</p>
      {entries.map((e, i) => (
        <div key={i} className="word-sense">
          <p className="flashcard-pinyin"><ToneText pinyin={e.pinyin} tones={e.tones} /></p>
          <p>{e.meanings.slice(0, 3).join("; ")}</p>
          {e.word_id !== null && (
            e.in_deck || state[e.word_id] === "added" ? <span className="muted small">In your reviews</span> :
              <button type="button" className="secondary small" onClick={() => void add(e)}>Add to reviews</button>
          )}
          {e.word_id !== null && state[e.word_id] && state[e.word_id] !== "added" && <p className="form-error">{state[e.word_id]}</p>}
        </div>
      ))}
      <SpeakButton text={first.simplified} />
      <WordExamples key={first.simplified} word={first.simplified} compact />
    </div>
  );
}
