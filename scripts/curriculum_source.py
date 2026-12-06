"""Hand-written course content from the study plan. build_curriculum() writes it as JSON.

Run: python scripts/curriculum_source.py
Source: "Mandarin Study Plan and Materials" (Viet's study plan), Level 1 sections.
Levels 2-5 week calendars arrive with milestone W6.
"""

import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "server" / "liangjie_server" / "content" / "curriculum.json"

LEVELS = [
    dict(number=1, name="Beginner", hsk="1–2", cefr="A1", words=500, recognise=371, handwrite=100, weeks=24, daily_minutes=45,
         finish_line="Introduce yourself, order food, ask prices and directions"),
    dict(number=2, name="Advanced beginner", hsk="3", cefr="A2", words=1000, recognise=655, handwrite=250, weeks=24, daily_minutes=60,
         finish_line="Talk about routines, plans and past events in short paragraphs"),
    dict(number=3, name="Intermediate", hsk="4", cefr="B1", words=2000, recognise=1096, handwrite=400, weeks=24, daily_minutes=75,
         finish_line="Discuss familiar topics and read simple articles"),
    dict(number=4, name="Advanced intermediate", hsk="5–6", cefr="B2 to C1", words=5400, recognise=1940, handwrite=700, weeks=48, daily_minutes=90,
         finish_line="Follow news and work meetings; write reports and opinions"),
    dict(number=5, name="Advanced", hsk="7–9", cefr="C2", words=11000, recognise=3088, handwrite=1200, weeks=72, daily_minutes=90,
         finish_line="Read literature and academic texts; interpret and translate"),
]

ROUTINES = {
    1: [("review", 10, "Review", "Flashcards due today"),
        ("new", 10, "New material", "Learn 4 new words or one sentence pattern"),
        ("listening", 10, "Listening", "One short audio clip, played three times"),
        ("speaking", 10, "Speaking", "Read the week's dialogue aloud, then change one detail"),
        ("writing", 5, "Writing", "Weeks 1–4 trace; weeks 5–12 write 2 new characters; weeks 13–24 rewrite the ones you know")],
    2: [("review", 10, "Review", "Flashcards due today"), ("new", 15, "New material", "New words and the week's grammar point"),
        ("listening", 15, "Listening", "Short audio, three times, then shadow it"), ("speaking", 10, "Speaking", "Retell the dialogue in your own words"),
        ("writing", 10, "Writing", "Handwrite new characters and short sentences")],
    3: [("review", 10, "Review", "Flashcards due today"), ("new", 15, "New material", "New words and grammar"),
        ("reading", 20, "Reading", "A graded article"), ("listening", 15, "Listening", "Audio with shadowing"),
        ("writing", 15, "Writing", "A short paragraph")],
    4: [("review", 10, "Review", "Flashcards due today"), ("new", 15, "New material", "New words and structures"),
        ("reading", 25, "Reading", "News or work texts"), ("listening", 25, "Listening", "Podcasts and meetings"),
        ("writing", 15, "Writing", "Reports and opinions")],
    5: [("review", 10, "Review", "Flashcards due today"), ("new", 15, "New material", "New words and structures"),
        ("reading", 25, "Reading", "Literature and academic texts"), ("listening", 25, "Listening", "Lectures and broadcasts"),
        ("writing", 15, "Writing", "Essays, interpreting and translation")],
}

# (week, theme, grammar and skills, what you produce, checkpoint?)
L1_WEEKS = [
    (1, "Pinyin initials and finals", "Sounds; tones 1–4", "Read 20 pinyin syllables aloud", False),
    (2, "Tones and tone changes", "Third-tone change; 不 becomes bú", "Record 10 tone pairs and compare with a native speaker", False),
    (3, "Greetings and names", "Patterns 1–2 (是, 叫)", "Dialogue 1, with your own name", False),
    (4, "Numbers 1–100", "Pattern 3 (很 + adjective)", "Week 4 self-test", True),
    (5, "People and family", "Pattern 5 (有 / 没有); start handwriting", "Describe your family in 5 sentences", False),
    (6, "Time and dates", "Time words go before the verb", "Say today's date and your wake-up time", False),
    (7, "Food and drink", "Pattern 6 (想 / 要) and pattern 4 (不)", "Say what you want and don't want, 5 sentences", False),
    (8, "Ordering in a restaurant", "Pattern 7 (吗 questions)", "Dialogue 2, swapping the food", False),
    (9, "Shopping and prices", "多少钱; numbers to 1,000", "Ask the price of 5 items", False),
    (10, "Places in town", "Pattern 8 (在 + place)", "Say where 5 places are", False),
    (11, "Directions and transport", "Pattern 9 (去); 左 / 右", "Dialogue 3, asking the way", False),
    (12, "Review of weeks 1–11", "Patterns 1–9", "Week 12 self-test; 100 characters handwritten", True),
    (13, "Daily routine", "Pattern 10 (了)", "Describe yesterday in 5 sentences", False),
    (14, "Weather and seasons", "Question words 什么, 谁, 哪里, 几", "Ask and answer 5 questions", False),
    (15, "Hobbies", "喜欢 + verb; 会", "Talk about 3 hobbies", False),
    (16, "Health and the body", "能 and 可以", "Say what hurts and what you cannot do", False),
    (17, "School and work", "的 for belonging", "Describe your day at school or work", False),
    (18, "Phones and the internet", "和 and 也", "Write 5 short text messages", False),
    (19, "Travel and hotels", "都; patterns 6 and 8 with new places", "Book a room in a role-play", False),
    (20, "Festivals and invitations", "一起; 吧 for suggestions", "Send an invitation as a voice message", False),
    (21, "Opinions and descriptions", "All patterns with new vocabulary", "Give 5 opinions about food, places or people", False),
    (22, "Mock HSK 2 paper", "Listening and reading", "Score yourself and list weak points", False),
    (23, "Speaking and character review", "Rewrite your handwritten characters", "Record a 5-minute conversation", False),
    (24, "Final self-test", "All patterns", "Week 24 self-test", True),
]

L1_PATTERNS = [
    (1, "A 是 B", "我是老师。", "Wǒ shì lǎoshī.", "I am a teacher.", 3),
    (2, "我叫 + name", "我叫小明。", "Wǒ jiào Xiǎo Míng.", "My name is Xiao Ming.", 3),
    (3, "很 + adjective", "茶很好。", "Chá hěn hǎo.", "The tea is good.", 4),
    (4, "不 + verb", "我不喝咖啡。", "Wǒ bù hē kāfēi.", "I don't drink coffee.", 7),
    (5, "有 / 没有", "我有一个朋友。", "Wǒ yǒu yí gè péngyou.", "I have a friend.", 5),
    (6, "想 / 要 + verb", "我想吃面条。", "Wǒ xiǎng chī miàntiáo.", "I would like to eat noodles.", 7),
    (7, "Question with 吗", "你喝茶吗？", "Nǐ hē chá ma?", "Do you drink tea?", 8),
    (8, "在 + place + verb", "我在学校学中文。", "Wǒ zài xuéxiào xué Zhōngwén.", "I study Chinese at school.", 10),
    (9, "去 + place", "我们去商店。", "Wǒmen qù shāngdiàn.", "We are going to the shop.", 11),
    (10, "了 for completed action", "我买了茶。", "Wǒ mǎi le chá.", "I bought tea.", 13),
]

L1_DIALOGUES = [
    dict(number=1, title="Meeting someone", week=3, lines=[
        ("A", "你好！我叫李明。你叫什么名字？", "Nǐ hǎo! Wǒ jiào Lǐ Míng. Nǐ jiào shénme míngzi?", "Hello! I'm Li Ming. What's your name?"),
        ("B", "我叫王芳。我是学生。你呢？", "Wǒ jiào Wáng Fāng. Wǒ shì xuésheng. Nǐ ne?", "I'm Wang Fang. I'm a student. And you?"),
        ("A", "我是老师。很高兴认识你。", "Wǒ shì lǎoshī. Hěn gāoxìng rènshi nǐ.", "I'm a teacher. Pleased to meet you."),
        ("B", "我也很高兴认识你。再见！", "Wǒ yě hěn gāoxìng rènshi nǐ. Zàijiàn!", "Pleased to meet you too. Goodbye!"),
    ]),
    dict(number=2, title="At a restaurant", week=8, lines=[
        ("Waiter", "你想吃什么？", "Nǐ xiǎng chī shénme?", "What would you like to eat?"),
        ("You", "我想吃面条。有茶吗？", "Wǒ xiǎng chī miàntiáo. Yǒu chá ma?", "I'd like noodles. Do you have tea?"),
        ("Waiter", "有。你要大的还是小的？", "Yǒu. Nǐ yào dà de háishi xiǎo de?", "Yes. Large or small?"),
        ("You", "小的。多少钱？", "Xiǎo de. Duōshao qián?", "Small. How much?"),
        ("Waiter", "三十块。", "Sānshí kuài.", "Thirty yuan."),
        ("You", "谢谢！", "Xièxie!", "Thank you!"),
    ]),
    dict(number=3, title="Asking the way", week=11, lines=[
        ("You", "请问，医院在哪里？", "Qǐngwèn, yīyuàn zài nǎlǐ?", "Excuse me, where is the hospital?"),
        ("Local", "你往前走，然后往左拐。", "Nǐ wǎng qián zǒu, ránhòu wǎng zuǒ guǎi.", "Go straight ahead, then turn left."),
        ("You", "远吗？", "Yuǎn ma?", "Is it far?"),
        ("Local", "不远，走五分钟就到了。", "Bù yuǎn, zǒu wǔ fēnzhōng jiù dào le.", "Not far, five minutes' walk."),
        ("You", "谢谢你！", "Xièxie nǐ!", "Thank you!"),
    ]),
]

L1_CHECKPOINTS = [
    (4, "Read 20 unseen pinyin words aloud, then record and play back a 6-sentence self-introduction",
     "Tones right in at least 16 of 20 words; a tutor or app confirms the recording is clear"),
    (12, "Order a meal and ask the price in a role-play; write 10 sentences using patterns 1–10",
     "No more than 3 errors in the 10 sentences; role-play finishes without switching to English"),
    (24, "A 5-minute conversation with a tutor on family, work, food and plans; read a 60-word beginner text",
     "You answer 8 of 10 questions without help; you understand about 80% of the text"),
]

RADICALS = [
    ("人 / 亻", "person", "people", "你 他 们"), ("女", "woman", "female", "她 好 妈"),
    ("口", "mouth", "speaking, eating", "吃 喝 叫"), ("讠", "speech", "language", "说 请 谢"),
    ("氵", "water", "liquid", "河 汉 汤"), ("木", "tree", "wood, plants", "林 校"),
    ("日", "sun", "day, time", "明 星 昨"), ("心", "heart", "feeling", "想 您"),
    ("手 / 扌", "hand", "action", "打 找"), ("饣", "food", "eating", "饭 饱"),
    ("门", "gate", "doors, openings", "问 间"), ("辶", "walk", "movement", "这 过"),
]

L1_WEEKLY_CHECKLIST = [
    "Five or six study days done, 45 minutes each",
    "All due flashcards cleared",
    "This week's dialogue read aloud three times",
    "One recording of yourself, compared with a native speaker",
    "24 new words learned, plus about 12 new handwritten characters in weeks 5–12",
    "One short conversation or voice message with a tutor or language partner",
]


def build_curriculum() -> dict:
    return {
        "levels": LEVELS,
        "routines": {str(level): [dict(kind=k, minutes=m, title=t, detail=d) for k, m, t, d in blocks]
                     for level, blocks in ROUTINES.items()},
        "weeks": {"1": [dict(week=w, theme=t, grammar=g, produce=p, checkpoint=c) for w, t, g, p, c in L1_WEEKS]},
        "grammar": {"1": [dict(number=n, pattern=p, example=e, pinyin=py, meaning=m, week=w)
                          for n, p, e, py, m, w in L1_PATTERNS]},
        "dialogues": {"1": [dict(d, lines=[dict(speaker=s, chinese=c, pinyin=p, english=e) for s, c, p, e in d["lines"]])
                            for d in L1_DIALOGUES]},
        "checkpoints": {"1": [dict(week=w, task=t, pass_mark=p) for w, t, p in L1_CHECKPOINTS]},
        "weekly_checklist": {"1": L1_WEEKLY_CHECKLIST},
        "radicals": [dict(radical=r, name=n, meaning=m, examples=e) for r, n, m, e in RADICALS],
    }


if __name__ == "__main__":
    OUT.write_text(json.dumps(build_curriculum(), ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"wrote {OUT}")
