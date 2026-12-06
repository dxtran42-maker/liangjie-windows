# Content sources

* `vocabulary.json` is built by `scripts/build_content.py` from:
  * the HSK 3.0 word list by Ivan Kraynov (github.com/ivankra/hsk30), which transcribes the
    official 2021 syllabus. Levels are mapped to the app's five levels (HSK 1 → L1, 2 → L2,
    3 → L3, 4–6 → L4, 7–9 → L5).
  * English glosses from CC-CEDICT (www.mdbg.net/chinese/dictionary?page=cc-cedict),
    licensed CC BY-SA 4.0, through the npm package `cedict-json`.
  * Level 1 starter words, meanings and teaching weeks from Viet's study plan.
* `curriculum.json` is written by `scripts/curriculum_source.py` from Viet's study plan
  ("Mandarin Study Plan and Materials").

* `dictionary.tsv.gz` is CC-CEDICT (CC BY-SA 4.0), built by `scripts/build_reference.py`.
* `strokes.json.gz` is Hanzi Writer's character data (github.com/chanind/hanzi-writer-data),
  derived from Make Me a Hanzi and the Arphic PL fonts; see `ARPHICPL.TXT`.
* `readings.json` holds short Level 1 texts written for the app from the course word list.
  They need the same tutor check as the words.

Entries are marked `reviewed: false` until a tutor has checked them.
