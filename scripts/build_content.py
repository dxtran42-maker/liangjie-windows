"""Build the app's word list from open data.

Run once by a developer, not by the app:

    python scripts/build_content.py --hsk path/to/hsk30.csv --cedict path/to/cedict.json

Sources (see server/liangjie_server/content/SOURCES.md):
  * HSK 3.0 word list, github.com/ivankra/hsk30 (hsk30.csv)
  * CC-CEDICT English glosses, through the npm package cedict-json (CC BY-SA 4.0)

Writes server/liangjie_server/content/vocabulary.json. Level 1 places the study plan's
starter words in their theme weeks first, then fills each teaching week to 24 words.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "server" / "liangjie_server" / "content" / "vocabulary.json"

# HSK 3.0 band -> app level (cumulative targets in the study plan: 500, 1000, 2000, 3600-5400, 11000).
APP_LEVEL = {"1": 1, "2": 2, "3": 3, "4": 4, "5": 4, "6": 4, "7-9": 5}
# The course weeks that teach new words, for each app level. Each 24-week course has 20 teaching
# weeks then 4 review weeks (Level 1 teaches in weeks 1-21). Level 4 is two courses, Level 5 three.
TEACHING_WEEKS = {
    1: list(range(1, 22)),
    2: list(range(1, 21)),
    3: list(range(1, 21)),
    4: [*range(1, 21), *range(25, 45)],
    5: [*range(1, 21), *range(25, 45), *range(49, 69)],
}

# Levels 2-5: the plan's grammar words and idioms, placed in the week the calendar teaches them.
# A word already taught at an earlier level stays there. (simplified, level, week, pinyin, meaning);
# pinyin and meaning are only used when the HSK list does not have the word.
PLAN_WORDS = [
    ("比", 2, 3, "", ""), ("过", 2, 5, "", ""), ("正在", 2, 6, "", ""), ("因为", 2, 9, "", ""), ("所以", 2, 9, "", ""),
    ("虽然", 2, 11, "", ""), ("但是", 2, 11, "", ""), ("如果", 2, 12, "", ""), ("把", 2, 14, "", ""), ("打算", 2, 16, "", ""),
    ("越来越", 3, 2, "", ""), ("被", 3, 3, "", ""), ("除了", 3, 4, "", ""), ("以外", 3, 4, "", ""), ("连", 3, 5, "", ""),
    ("不但", 3, 8, "", ""), ("而且", 3, 8, "", ""), ("即使", 3, 9, "", ""),
    ("不管", 4, 3, "", ""), ("只有", 4, 4, "", ""), ("尽管", 4, 7, "", ""), ("无论", 4, 8, "", ""),
    ("与其", 4, 27, "", ""), ("不如", 4, 27, "", ""), ("之所以", 4, 28, "", ""), ("何况", 4, 31, "", ""), ("以便", 4, 32, "", ""),
    ("一举两得", 4, 43, "yì jǔ liǎng dé", "kill two birds with one stone"),
    ("半途而废", 4, 43, "bàn tú ér fèi", "give up halfway"),
    ("事半功倍", 4, 43, "shì bàn gōng bèi", "get twice the result for half the effort"),
    ("自相矛盾", 4, 43, "zì xiāng máodùn", "contradict oneself"),
    ("亡羊补牢", 4, 43, "wáng yáng bǔ láo", "mend the pen after the sheep are lost"),
    ("一方面", 5, 4, "", ""), ("不亦乐乎", 5, 8, "", ""),
]

# Study plan, "Level 1: starter word list", with the week each group is taught.
# (simplified, pinyin, meaning, week)
STARTER: list[tuple[str, str, str, int]] = [
    # Weeks 1-2 are pinyin and tones: the simplest greetings and pronouns go here.
    ("你", "nǐ", "you", 1), ("我", "wǒ", "I, me", 1), ("他", "tā", "he", 1), ("她", "tā", "she", 1),
    ("好", "hǎo", "good", 1), ("你好", "nǐ hǎo", "hello", 1), ("不", "bù", "not", 1),
    ("大", "dà", "big", 2), ("小", "xiǎo", "small", 2), ("很", "hěn", "very", 2),
    ("是", "shì", "to be", 2), ("也", "yě", "also", 2),
    ("谢谢", "xièxie", "thank you", 3), ("不客气", "bú kèqi", "you're welcome", 3),
    ("对不起", "duìbuqǐ", "sorry", 3), ("再见", "zàijiàn", "goodbye", 3), ("请", "qǐng", "please", 3),
    ("朋友", "péngyou", "friend", 3), ("老师", "lǎoshī", "teacher", 3), ("学生", "xuésheng", "student", 3),
    ("叫", "jiào", "be called", 3), ("名字", "míngzi", "name", 3), ("高兴", "gāoxìng", "glad", 3),
    ("认识", "rènshi", "meet, know", 3),
    ("一", "yī", "one", 4), ("二", "èr", "two", 4), ("三", "sān", "three", 4), ("四", "sì", "four", 4),
    ("五", "wǔ", "five", 4), ("六", "liù", "six", 4), ("七", "qī", "seven", 4), ("八", "bā", "eight", 4),
    ("九", "jiǔ", "nine", 4), ("十", "shí", "ten", 4), ("百", "bǎi", "hundred", 4),
    ("有", "yǒu", "have", 5), ("没有", "méiyǒu", "do not have", 5), ("说", "shuō", "speak", 5),
    ("看", "kàn", "look, watch", 5), ("听", "tīng", "listen", 5), ("学", "xué", "study", 5),
    ("今天", "jīntiān", "today", 6), ("明天", "míngtiān", "tomorrow", 6), ("昨天", "zuótiān", "yesterday", 6),
    ("现在", "xiànzài", "now", 6), ("点", "diǎn", "o'clock", 6), ("年", "nián", "year", 6),
    ("月", "yuè", "month", 6), ("日", "rì", "day", 6), ("星期", "xīngqī", "week", 6),
    ("吃", "chī", "eat", 7), ("喝", "hē", "drink", 7), ("水", "shuǐ", "water", 7), ("茶", "chá", "tea", 7),
    ("米饭", "mǐfàn", "cooked rice", 7), ("面条", "miàntiáo", "noodles", 7), ("肉", "ròu", "meat", 7),
    ("菜", "cài", "vegetable, dish", 7), ("想", "xiǎng", "want, would like", 7), ("要", "yào", "want, need", 7),
    ("块", "kuài", "yuan (money)", 8), ("还是", "háishi", "or (in questions)", 8),
    ("买", "mǎi", "buy", 9), ("多少钱", "duōshao qián", "how much money", 9), ("贵", "guì", "expensive", 9),
    ("便宜", "piányi", "cheap", 9),
    ("家", "jiā", "home", 10), ("学校", "xuéxiào", "school", 10), ("商店", "shāngdiàn", "shop", 10),
    ("饭店", "fàndiàn", "restaurant, hotel", 10), ("医院", "yīyuàn", "hospital", 10), ("在", "zài", "be at", 10),
    ("这里", "zhèlǐ", "here", 10), ("那里", "nàlǐ", "there", 10), ("中国", "Zhōngguó", "China", 10),
    ("去", "qù", "go", 11), ("来", "lái", "come", 11), ("左", "zuǒ", "left", 11), ("右", "yòu", "right", 11),
    ("往", "wǎng", "toward", 11), ("走", "zǒu", "walk", 11), ("拐", "guǎi", "turn", 11), ("远", "yuǎn", "far", 11),
    ("分钟", "fēnzhōng", "minute", 11),
    ("喜欢", "xǐhuan", "like", 15), ("都", "dōu", "all, both", 19),
]

TONE_MARKS = {
    "ā": ("a", 1), "á": ("a", 2), "ǎ": ("a", 3), "à": ("a", 4),
    "ē": ("e", 1), "é": ("e", 2), "ě": ("e", 3), "è": ("e", 4),
    "ī": ("i", 1), "í": ("i", 2), "ǐ": ("i", 3), "ì": ("i", 4),
    "ō": ("o", 1), "ó": ("o", 2), "ǒ": ("o", 3), "ò": ("o", 4),
    "ū": ("u", 1), "ú": ("u", 2), "ǔ": ("u", 3), "ù": ("u", 4),
    "ǖ": ("ü", 1), "ǘ": ("ü", 2), "ǚ": ("ü", 3), "ǜ": ("ü", 4),
}


def tones_of(pinyin_numbered: str) -> list[int]:
    """'xie4 xie5' -> [4, 5]."""
    return [int(s[-1]) if s and s[-1].isdigit() else 5 for s in pinyin_numbered.split()]


def marked_to_tones(pinyin: str, syllables: int) -> list[int]:
    """Best effort tone list from marked pinyin when CEDICT has no entry."""
    tones: list[int] = []
    for ch in unicodedata.normalize("NFC", pinyin):
        if ch in TONE_MARKS:
            tones.append(TONE_MARKS[ch][1])
    while len(tones) < syllables:
        tones.append(5)
    return tones[:syllables]


GLOSS_SKIP = re.compile(r"^(surname|variant of|old variant|see |used in|\(old\)|CL:|abbr\. for)", re.I)


def gloss(entries: list[dict], numbered: str | None) -> str:
    # Exact reading first: "bi3" is the word, "Bi3" (Belgium) a proper noun with the same sound.
    chosen = ([e for e in entries if numbered and e["pinyin"] == numbered]
              or [e for e in entries if numbered and e["pinyin"].lower() == numbered.lower()] or entries)
    senses: list[str] = []
    for entry in chosen:
        for sense in entry["english"]:
            if GLOSS_SKIP.search(sense) or sense in senses:
                continue
            senses.append(sense)
    text = "; ".join(senses[:3])
    return text if len(text) <= 90 else text[:87].rsplit(" ", 1)[0] + "…"


def by_character(word: str, cedict: dict[str, list[dict]]) -> str:
    """Fallback gloss for words CC-CEDICT lacks, built from each character: '车 vehicle + 上 on'."""
    parts = []
    for ch in word:
        if ch in cedict:
            first = gloss(cedict[ch], None).split(";")[0].strip()
            parts.append(f"{ch} {first}")
    return " + ".join(parts)


def clean(value: str) -> str:
    """'爸爸|爸' -> '爸爸'; '第（第二）' -> '第'; 'dì (dì-èr)' -> 'dì'."""
    value = value.split("|")[0]
    value = re.sub(r"[（(][^）)]*[）)]", "", value)
    return re.sub(r"\d+$", "", value.strip())


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--hsk", required=True, type=Path)
    parser.add_argument("--cedict", required=True, type=Path)
    args = parser.parse_args()

    cedict: dict[str, list[dict]] = {}
    for entry in json.loads(args.cedict.read_text(encoding="utf-8")):
        cedict.setdefault(entry["simplified"], []).append(entry)

    words: dict[str, dict] = {}
    with args.hsk.open(encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            simplified = clean(row["Simplified"])
            if simplified in words:
                continue
            match = re.search(r"\[([^\]]+)\]", row["CEDICT"] or "")
            numbered = match.group(1) if match else None
            entries = cedict.get(simplified, [])
            if numbered is None and entries:
                numbered = entries[0]["pinyin"]
            syllables = len(numbered.split()) if numbered else len(simplified)
            words[simplified] = {
                "simplified": simplified,
                "traditional": clean(row["Traditional"]) or simplified,
                "pinyin": clean(row["Pinyin"]),
                "tones": tones_of(numbered) if numbered else marked_to_tones(clean(row["Pinyin"]), syllables),
                "meaning": gloss(entries, numbered) or by_character(simplified, cedict),
                "pos": row["POS"],
                "hsk_level": row["Level"],
                "app_level": APP_LEVEL[row["Level"]],
                "intro_week": None,
                "source": "hsk30",
            }

    # Level 1: the starter words keep the study plan's wording and their theme week.
    for simplified, pinyin, meaning, week in STARTER:
        entry = words.get(simplified)
        if entry is None:
            entries = cedict.get(simplified, [])
            entry = {
                "simplified": simplified,
                "traditional": entries[0]["traditional"] if entries else simplified,
                "pinyin": pinyin,
                "tones": tones_of(entries[0]["pinyin"]) if entries else marked_to_tones(pinyin, len(simplified)),
                "pos": "",
                "hsk_level": "",
                "source": "study-plan",
            }
            words[simplified] = entry
        entry.update(pinyin=pinyin, meaning=meaning, app_level=1, intro_week=week)

    for simplified, level, week, pinyin, meaning in PLAN_WORDS:
        entry = words.get(simplified)
        if entry is None:
            entries = cedict.get(simplified, [])
            entry = {
                "simplified": simplified,
                "traditional": entries[0]["traditional"] if entries else simplified,
                "pinyin": pinyin,
                "tones": tones_of(entries[0]["pinyin"]) if entries else marked_to_tones(pinyin, len(simplified)),
                "meaning": meaning or gloss(entries, entries[0]["pinyin"] if entries else None),
                "pos": "",
                "hsk_level": "",
                "source": "study-plan",
            }
            words[simplified] = entry
        elif entry["app_level"] < level:
            continue
        entry.update(app_level=level, intro_week=week)

    for level, weeks in TEACHING_WEEKS.items():
        pool = [w for w in words.values() if w["app_level"] == level]
        placed = [w for w in pool if w["intro_week"] is not None]
        rest = sorted((w for w in pool if w["intro_week"] is None), key=lambda w: (w["hsk_level"], len(w["simplified"])))
        per_week = 24 if level == 1 else -(-len(pool) // len(weeks))
        counts = {week: 0 for week in weeks}
        for w in placed:
            counts[w["intro_week"]] += 1
        index = 0
        for w in rest:
            while index < len(weeks) - 1 and counts[weeks[index]] >= per_week:
                index += 1
            w["intro_week"] = weeks[index]
            counts[weeks[index]] += 1

    ordered = sorted(words.values(), key=lambda w: (w["app_level"], w["intro_week"], w["source"] != "study-plan"))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(ordered, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    by_level = {lvl: sum(1 for w in ordered if w["app_level"] == lvl) for lvl in TEACHING_WEEKS}
    print(f"wrote {len(ordered)} words to {OUT.relative_to(ROOT)}: {by_level}")


if __name__ == "__main__":
    main()
