"""Pick example sentences for the word list from Tatoeba (tatoeba.org, CC BY 2.0 FR).

Run by a developer or the "Example sentences" GitHub workflow, not by the app:

    python scripts/build_examples.py --sentences sentences.csv --links links.csv
    python scripts/build_examples.py --pairs cmn.txt            # tab-separated English, Chinese pairs

For each word, up to two short simplified-Chinese sentences that contain it as a whole word
(not inside a longer word), preferring sentences whose other words are at or below the word's
level. Pinyin comes from pypinyin, word by word. Words without a match get sentences from
Gemini inside the app, on demand. Writes server/liangjie_server/content/examples.json.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "server"))

from liangjie_server import reference  # noqa: E402

CONTENT = ROOT / "server" / "liangjie_server" / "content"
OUT = CONTENT / "examples.json"
PER_WORD = 2
HAN = re.compile(r"[㐀-鿿]")
LATIN = re.compile(r"[A-Za-z0-9]")
csv.field_size_limit(10_000_000)


def read_tatoeba(sentences: Path, links: Path) -> list[tuple[str, str, str]]:
    """(chinese, english, attribution) from the full Tatoeba export."""
    cmn: dict[str, str] = {}
    eng: dict[str, str] = {}
    with sentences.open(encoding="utf-8") as handle:
        for row in csv.reader(handle, delimiter="\t", quoting=csv.QUOTE_NONE):
            if len(row) >= 3 and row[1] in ("cmn", "eng"):
                (cmn if row[1] == "cmn" else eng)[row[0]] = row[2]
    pairs: dict[str, tuple[str, str]] = {}
    with links.open(encoding="utf-8") as handle:
        for row in csv.reader(handle, delimiter="\t", quoting=csv.QUOTE_NONE):
            if len(row) >= 2 and row[0] in cmn and row[1] in eng:
                best = pairs.get(row[0])
                if best is None or len(eng[row[1]]) < len(eng[best[0]]):
                    pairs[row[0]] = (row[1], eng[row[1]])
    return [(cmn[c], e, f"tatoeba.org #{c} & #{eid}") for c, (eid, e) in pairs.items()]


def read_pairs(path: Path) -> list[tuple[str, str, str]]:
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        parts = line.split("\t")
        if len(parts) >= 2:
            ref = re.search(r"#(\d+).*#(\d+)", parts[2]) if len(parts) > 2 else None
            out.append((parts[1], parts[0], f"tatoeba.org #{ref.group(2)} & #{ref.group(1)}" if ref else "tatoeba.org"))
    return out


def pinyin_of(tokens: list[str]) -> str:
    from pypinyin import Style, pinyin

    words: list[str] = []
    for token in tokens:
        if HAN.search(token):
            words.append("".join(s[0] for s in pinyin(token, style=Style.TONE, heteronym=False)))
        elif words and token.strip():
            words[-1] += token.strip().replace("，", ",").replace("。", ".").replace("？", "?").replace("！", "!")
    return " ".join(words)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sentences", type=Path)
    parser.add_argument("--links", type=Path)
    parser.add_argument("--pairs", type=Path)
    args = parser.parse_args()
    if args.pairs:
        rows = read_pairs(args.pairs)
    elif args.sentences and args.links:
        rows = read_tatoeba(args.sentences, args.links)
    else:
        parser.error("give --pairs, or --sentences and --links")

    vocab = json.loads((CONTENT / "vocabulary.json").read_text(encoding="utf-8"))
    level = {w["simplified"]: w["app_level"] for w in vocab}
    traditional_only = {t for w in vocab for s, t in zip(w["simplified"], w["traditional"]) if s != t}

    candidates: dict[str, list[tuple[tuple, str, str, list[str], str]]] = defaultdict(list)
    seen: set[str] = set()
    for chinese, english, ref in rows:
        chinese = chinese.strip()
        han = len(HAN.findall(chinese))
        if chinese in seen or not 4 <= han <= 24 or LATIN.search(chinese) or any(c in traditional_only for c in chinese):
            continue
        seen.add(chinese)
        tokens = reference.segment(chinese)
        words = [t for t in tokens if HAN.search(t)]
        hardest = max((level.get(t, 5 if len(t) > 1 else 1) for t in words), default=1)
        for token in set(words):
            if token not in level:
                continue
            too_hard = max(0, hardest - level[token])
            candidates[token].append(((too_hard, abs(han - 10), chinese), chinese, english, tokens, ref))

    out = []
    for word in level:
        for _, chinese, english, tokens, ref in sorted(candidates.get(word, []))[:PER_WORD]:
            out.append({"word": word, "chinese": chinese, "pinyin": pinyin_of(tokens), "english": english, "ref": ref})
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    covered = len({e["word"] for e in out})
    print(f"wrote {len(out)} sentences for {covered} of {len(level)} words to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
