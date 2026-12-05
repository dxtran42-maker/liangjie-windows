"""Build the dictionary and stroke data the server bundles (developers only).

    python scripts/build_reference.py --cedict cedict.json --strokes hanzi-writer-data/package

Writes, in server/liangjie_server/content/:
  * dictionary.tsv.gz: CC-CEDICT (CC BY-SA 4.0), one entry per line:
    simplified, traditional, numbered pinyin, glosses joined by " / "
  * strokes.json.gz: Hanzi Writer stroke data (Arphic Public License, from Make Me a Hanzi)
    for every character in vocabulary.json, the reading texts and the radicals table.
"""

import argparse
import gzip
import json
from pathlib import Path

CONTENT = Path(__file__).resolve().parents[1] / "server" / "liangjie_server" / "content"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cedict", required=True, type=Path)
    parser.add_argument("--strokes", required=True, type=Path, help="folder of hanzi-writer-data JSON files")
    args = parser.parse_args()

    entries = json.loads(args.cedict.read_text(encoding="utf-8"))
    with gzip.open(CONTENT / "dictionary.tsv.gz", "wt", encoding="utf-8", compresslevel=9) as out:
        for e in entries:
            glosses = " / ".join(g.replace("\t", " ") for g in e["english"])
            out.write(f"{e['simplified']}\t{e['traditional']}\t{e['pinyin']}\t{glosses}\n")

    chars: set[str] = set()
    for word in json.loads((CONTENT / "vocabulary.json").read_text(encoding="utf-8")):
        chars.update(word["simplified"])
    for extra in ("readings.json", "curriculum.json"):
        path = CONTENT / extra
        if path.exists():
            chars.update(path.read_text(encoding="utf-8"))
    data = {}
    for ch in sorted(chars):
        file = args.strokes / f"{ch}.json"
        if file.exists():
            data[ch] = json.loads(file.read_text(encoding="utf-8"))
    with gzip.open(CONTENT / "strokes.json.gz", "wt", encoding="utf-8", compresslevel=9) as out:
        json.dump(data, out, ensure_ascii=False, separators=(",", ":"))
    print(f"{len(entries)} dictionary entries, stroke data for {len(data)} characters")


if __name__ == "__main__":
    main()
