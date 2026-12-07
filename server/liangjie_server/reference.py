"""Read-only reference data loaded once per server: the dictionary, stroke data and readings."""

import gzip
import json
import re
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass
from functools import cache
from pathlib import Path

CONTENT = Path(__file__).resolve().parent / "content"
HANZI = re.compile(r"[㐀-鿿]")


@dataclass(frozen=True)
class Entry:
    simplified: str
    traditional: str
    pinyin_numbered: str
    glosses: tuple[str, ...]


_TONE_MARKS = {"a": "āáǎà", "e": "ēéěè", "i": "īíǐì", "o": "ōóǒò", "u": "ūúǔù", "ü": "ǖǘǚǜ"}


def numbered_to_marked(numbered: str) -> str:
    """'xie4 xie5' -> 'xièxie'; 'Zhong1 guo2' -> 'Zhōngguó'. Other text passes through."""
    out = []
    for syllable in numbered.split():
        match = re.fullmatch(r"([A-Za-zü:]+)([1-5])", syllable.replace("u:", "ü").replace("v", "ü"))
        if not match:
            out.append(syllable)
            continue
        letters, tone = match.group(1), int(match.group(2))
        if tone == 5:
            out.append(letters)
            continue
        lower = letters.lower()
        # Standard rule: a or e takes the mark; in "ou" the o does; otherwise the last vowel.
        if "a" in lower:
            pos = lower.index("a")
        elif "e" in lower:
            pos = lower.index("e")
        elif "ou" in lower:
            pos = lower.index("o")
        else:
            pos = max(lower.rfind(v) for v in "iouü")
        if pos < 0:
            out.append(letters)
            continue
        vowel = lower[pos]
        marked = _TONE_MARKS[vowel][tone - 1]
        if letters[pos].isupper():
            marked = marked.upper()
        out.append(letters[:pos] + marked + letters[pos + 1:])
    return "".join(out) if len(out) > 1 else (out[0] if out else "")


def _strip_tones(text: str) -> str:
    text = unicodedata.normalize("NFD", text.lower())
    return "".join(c for c in text if not unicodedata.combining(c)).replace(" ", "").replace("ü", "v")


@cache
def dictionary() -> dict[str, list[Entry]]:
    index: dict[str, list[Entry]] = {}
    with gzip.open(CONTENT / "dictionary.tsv.gz", "rt", encoding="utf-8") as handle:
        for line in handle:
            simplified, traditional, pinyin, glosses = line.rstrip("\n").split("\t")
            entry = Entry(simplified, traditional, pinyin, tuple(glosses.split(" / ")))
            index.setdefault(simplified, []).append(entry)
            if traditional != simplified:
                index.setdefault(traditional, []).append(entry)
    return index


@cache
def _longest_key() -> int:
    return max(len(k) for k in dictionary())


def lookup(word: str) -> list[Entry]:
    """Entries for a word, common readings first (surnames and place names, capitalised in CC-CEDICT, last)."""
    return sorted(dictionary().get(word, []), key=lambda e: e.pinyin_numbered[:1].isupper())


@cache
def _flat() -> list[tuple[Entry, str, str, str]]:
    """Every entry once, with its toneless pinyin, numbered pinyin and lower-case glosses, for search."""
    seen: set[int] = set()
    rows = []
    for entries in dictionary().values():
        for e in entries:
            if id(e) in seen:
                continue
            seen.add(id(e))
            numbered = e.pinyin_numbered.lower()
            plain = re.sub(r"[\d\s]", "", numbered).replace("u:", "v")
            rows.append((e, plain, numbered, " | ".join(e.glosses).lower()))
    return rows


def search(query: str, limit: int = 30, priority: Callable[[Entry], int] | None = None) -> list[Entry]:
    """Characters match exactly then by prefix; pinyin by letters (tones optional); English by whole word.

    `priority` ranks matches of the same kind (lower first), e.g. course words before others.
    """
    query = query.strip()
    if not query:
        return []
    rank = priority or (lambda e: 0)
    if HANZI.search(query):
        index = dictionary()
        exact = list(dict.fromkeys(index.get(query, [])))
        prefix = [e for k in index if k.startswith(query) and k != query for e in index[k]]
        prefix = list(dict.fromkeys(prefix))
        prefix.sort(key=lambda e: (rank(e), len(e.simplified)))
        return _dedupe(exact + prefix)[:limit]

    lower = query.lower()
    plain = _strip_tones(query)
    word = re.compile(rf"(^|[^a-z]){re.escape(lower)}($|[^a-z])")
    exact_gloss = {lower, f"to {lower}"}
    scored: list[tuple[tuple, Entry]] = []
    for entry, entry_plain, numbered, glosses in _flat():
        if entry_plain == plain or numbered == lower:
            scored.append(((0, rank(entry), len(entry.simplified)), entry))
        elif word.search(glosses):
            senses = [part.strip().lower() for g in entry.glosses for part in g.split(";")]
            exact = any(sense in exact_gloss for sense in senses)
            first = senses[0] in exact_gloss
            scored.append(((1, not exact, rank(entry), not first, len(entry.simplified)), entry))
    scored.sort(key=lambda pair: pair[0])
    return _dedupe([e for _, e in scored])[:limit]


def _dedupe(entries: list[Entry]) -> list[Entry]:
    seen: set[tuple[str, str]] = set()
    out = []
    for e in entries:
        key = (e.simplified, e.pinyin_numbered.lower())
        if key not in seen:
            seen.add(key)
            out.append(e)
    return out


def segment(text: str) -> list[str]:
    """Greedy longest-match split of Chinese text into dictionary words; other characters pass through one at a time."""
    index = dictionary()
    longest = min(_longest_key(), 8)
    out: list[str] = []
    i = 0
    while i < len(text):
        if not HANZI.match(text[i]):
            j = i
            while j < len(text) and not HANZI.match(text[j]):
                j += 1
            out.append(text[i:j])
            i = j
            continue
        for size in range(min(longest, len(text) - i), 0, -1):
            piece = text[i:i + size]
            if size == 1 or piece in index:
                out.append(piece)
                i += size
                break
    return out


@cache
def strokes() -> dict[str, dict]:
    with gzip.open(CONTENT / "strokes.json.gz", "rt", encoding="utf-8") as handle:
        return json.load(handle)


@cache
def readings() -> list[dict]:
    return json.loads((CONTENT / "readings.json").read_text(encoding="utf-8"))


@cache
def _hsk_pinyin() -> dict[str, str]:
    """The course word list's readings (吗 ma, 看 kàn), which pick the right one of a character's several readings."""
    import json

    path = CONTENT / "vocabulary.json"
    if not path.exists():
        return {}
    return {w["simplified"]: w["pinyin"] for w in json.loads(path.read_text("utf-8")) if w.get("pinyin")}


_PUNCTUATION = str.maketrans({"。": ".", "，": ",", "！": "!", "？": "?", "：": ":", "；": ";", "、": ",", "“": '"', "”": '"'})


def pinyin_for(text: str) -> str:
    """Pinyin with tone marks, spaced by word, from CC-CEDICT: '我想吃面条。' -> 'wǒ xiǎng chī miàntiáo.'

    Used for sentences from the small model on this PC, whose own pinyin can't be trusted.
    Words with several readings take the most common one, so a tutor should still check.
    """
    words: list[str] = []
    hsk = _hsk_pinyin()
    for piece in segment(text):
        entries = lookup(piece)
        if piece in hsk:
            words.append(hsk[piece])
        elif entries:
            words.append(numbered_to_marked(entries[0].pinyin_numbered.lower()))
        elif HANZI.match(piece):
            words.append(piece)
        elif words and piece.strip() and not piece.strip()[0].isalnum():
            words[-1] += piece.strip().translate(_PUNCTUATION)
        elif piece.strip():
            words.append(piece.strip().translate(_PUNCTUATION))
    return " ".join(words)
