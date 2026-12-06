# Content sources

* `vocabulary.json` is built by `scripts/build_content.py` from:
  * the HSK 3.0 word list by Ivan Kraynov (github.com/ivankra/hsk30), which transcribes the
    official 2021 syllabus. Levels are mapped to the app's five levels (HSK 1 → L1, 2 → L2,
    3 → L3, 4–6 → L4, 7–9 → L5).
  * English glosses from CC-CEDICT (www.mdbg.net/chinese/dictionary?page=cc-cedict),
    licensed CC BY-SA 4.0, through the npm package `cedict-json`.
  * Level 1 starter words, meanings and teaching weeks from Viet's study plan, and for Levels
    2–5 the plan's grammar words and five idioms, placed in the week the plan teaches them.
* `curriculum.json` is written by `scripts/curriculum_source.py` from Viet's study plan
  ("Mandarin Study Plan and Materials"). The plan has no week calendar for Level 5 courses 7
  and 8 (weeks 25–72); those weeks follow the plan's focus for each course and are the app's
  own design. The four Level 5 structures come from the plan's Level 5 sample texts.

* `dictionary.tsv.gz` is CC-CEDICT (CC BY-SA 4.0), built by `scripts/build_reference.py`.
* `strokes.json.gz` is Hanzi Writer's character data (github.com/chanind/hanzi-writer-data),
  derived from Make Me a Hanzi and the Arphic PL fonts; see `ARPHICPL.TXT`.
* `readings.json` holds short graded texts. The Level 3 "new city", Level 4 cycling and Level 5
  AI and Analects texts are the plan's own samples; the rest were written for the app from the
  course word list. All need the same tutor check as the words.

* `examples.json` holds example sentences from Tatoeba (tatoeba.org), licensed CC BY 2.0 FR;
  each entry keeps its Tatoeba sentence numbers in `ref`. Built by `scripts/build_examples.py`
  (the "Example sentences" GitHub workflow). Pinyin for these comes from pypinyin, word by word,
  so an occasional tone or reading may be off. Words with no Tatoeba sentence get sentences
  from Gemini inside the app, kept in the database and marked as AI-written.

Entries are marked `reviewed: false` until a tutor has checked them.
