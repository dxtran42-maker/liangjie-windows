"""Hand-written course content from the study plan. build_curriculum() writes it as JSON.

Run: python scripts/curriculum_source.py
Source: "Mandarin Study Plan and Materials" (Viet's study plan), Levels 1 to 5.
Level 4 runs two 24-week courses (weeks 1-24 are stage 4a, 25-48 stage 4b) and Level 5
three (weeks 1-24 course 6, 25-48 course 7, 49-72 course 8). The plan gives a week-by-week
calendar for every course except Level 5 courses 7 and 8; those two calendars follow the
plan's stated focus for each course and are this app's own design (marked below).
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
    2: [("review", 10, "Review", "Flashcards due today, including sentence cards"),
        ("new", 15, "New material", "4 new words (about 25 a week) plus the week's grammar point"),
        ("listening", 15, "Listening", "A graded clip, three passes: gist, details, shadowing"),
        ("speaking", 10, "Speaking", "Retell yesterday's clip in your own words, recording yourself"),
        ("writing", 10, "Reading and writing", "A 150–300 character text, then write 5 sentences about it")],
    3: [("review", 10, "Review", "Flashcards due today, words shown inside sentences"),
        ("new", 15, "New material", "8 new words with example sentences (about 50 a week), or one grammar point"),
        ("listening", 20, "Listening", "Slow news, a learners' podcast or a TV scene, then check the transcript"),
        ("reading", 15, "Reading", "A 300–600 character article or graded reader chapter"),
        ("writing", 15, "Speaking and writing", "Summarise the reading in 5 spoken sentences; once a week write a 120-character note")],
    4: [("review", 10, "Review", "Flashcards due today, with collocations and idioms"),
        ("new", 15, "New material", "13 to 15 new words a day, plus 5 four-character idioms a week"),
        ("listening", 25, "Listening", "News, interviews or a drama episode at normal speed, replaying hard parts"),
        ("reading", 25, "Reading", "An authentic 800–1,500 character article; card the words you don't know"),
        ("writing", 15, "Speaking and writing", "A 2-minute opinion aloud; once a week a 300-character essay")],
    5: [("review", 10, "Review", "Cards for rare words, set phrases and literary idioms"),
        ("reading", 25, "Reading", "Newspaper commentary, long-form essays, fiction or your own field"),
        ("listening", 20, "Listening", "Lectures, debates, full-speed podcasts and films without subtitles"),
        ("writing", 20, "Writing", "Rewrite a paragraph in another register, or draft an essay of 600+ characters"),
        ("speaking", 15, "Speaking and translation", "Present a view aloud for 3 minutes, or translate a paragraph both ways")],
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


# Level 2 (HSK 3): plan section "Level 2 Advanced beginner", 24-week calendar.
L2_WEEKS = [
    (1, "Bridge: gaps from Level 1", "Revise the ten Level 1 patterns", "Take an HSK 2 practice paper and list gaps", False),
    (2, "Home and neighbours", "的 for belonging; measure words", "Describe your home in 6 sentences", False),
    (3, "Comparing things", "Point 1 (比)", "5 comparisons between two cities", False),
    (4, "Shopping and bargaining", "太…了; 一点儿", "A bargaining dialogue", False),
    (5, "Experiences", "Point 3 (过)", "Tell a partner three places you have been", False),
    (6, "Actions in progress", "Point 4 (正在)", "Say what five people are doing", False),
    (7, "How well you do things", "Point 5 (得)", "Talk about a skill you have", False),
    (8, "Health and the doctor", "Point 6 (resultative complements)", "A doctor's-visit dialogue", False),
    (9, "Reasons", "Point 7 (因为…所以…)", "Explain three decisions you made", False),
    (10, "Review and speaking practice", "Points 1–7", "Record a 3-minute talk about your week", False),
    (11, "Contrasts", "Point 8 (虽然…但是…)", "Pros and cons of a place you know", False),
    (12, "Conditions", "Point 9 (如果…就…)", "Mid-course test: HSK 3 listening, plus a 5-minute conversation", True),
    (13, "Plans and events", "Point 10 (要…了)", "Talk about three upcoming events", False),
    (14, "Travel and transport", "Point 2 (把)", "Buy a ticket in a role-play", False),
    (15, "Work and study", "把 with more verbs", "Describe your working day", False),
    (16, "Weekend plans", "打算 and 想 + verb", "The weekend-plans dialogue, then your own version", False),
    (17, "City life and directions", "Revise points 1–10 in new topics", "Give directions across a map", False),
    (18, "Entertainment", "Revise points 1–10 in new topics", "Recommend a film or show in 6 sentences", False),
    (19, "Describing people", "Revise points 1–10 in new topics", "Describe a friend in 8 sentences", False),
    (20, "Telling a story in order", "先…然后…", "Tell a past event in 10 sentences", False),
    (21, "Review of all ten points", "Points 1–10", "Write 10 sentences, one per point", False),
    (22, "Mock HSK 3 paper", "Listening, reading, writing", "Score yourself and list weak points", False),
    (23, "HSK 3 speaking practice", "Speaking test format", "Record answers to 5 practice questions", False),
    (24, "Final self-test", "All points", "The Level 2 self-test", True),
]

L2_PATTERNS = [
    (1, "比 comparison", "今天比昨天冷。", "Jīntiān bǐ zuótiān lěng.", "Today is colder than yesterday.", 3),
    (2, "把 sentence", "请把门关上。", "Qǐng bǎ mén guān shàng.", "Please close the door.", 14),
    (3, "过 for experience", "我去过北京。", "Wǒ qù guo Běijīng.", "I have been to Beijing.", 5),
    (4, "正在 for in progress", "他正在看书。", "Tā zhèngzài kàn shū.", "He is reading.", 6),
    (5, "得 degree complement", "她说得很好。", "Tā shuō de hěn hǎo.", "She speaks very well.", 7),
    (6, "Resultative complement", "我听懂了。", "Wǒ tīng dǒng le.", "I understood (what I heard).", 8),
    (7, "因为…所以…", "因为下雨，所以我没去。", "Yīnwèi xià yǔ, suǒyǐ wǒ méi qù.", "Because it rained, I didn't go.", 9),
    (8, "虽然…但是…", "虽然很贵，但是很好。", "Suīrán hěn guì, dànshì hěn hǎo.", "Although it is expensive, it is good.", 11),
    (9, "如果…就…", "如果你有时间，我们就去看电影。", "Rúguǒ nǐ yǒu shíjiān, wǒmen jiù qù kàn diànyǐng.", "If you have time, we will go to a film.", 12),
    (10, "要…了 for soon", "火车要到了。", "Huǒchē yào dào le.", "The train is about to arrive.", 13),
]

L2_DIALOGUES = [
    dict(number=4, title="Weekend plans", week=16, lines=[
        ("A", "周末你打算做什么？", "Zhōumò nǐ dǎsuàn zuò shénme?", "What do you plan to do this weekend?"),
        ("B", "我打算去公园跑步，然后和朋友一起吃饭。你呢？", "Wǒ dǎsuàn qù gōngyuán pǎobù, ránhòu hé péngyou yìqǐ chī fàn. Nǐ ne?",
         "I plan to go running in the park, then eat with friends. And you?"),
        ("A", "我要在家复习，因为下个星期有考试。", "Wǒ yào zài jiā fùxí, yīnwèi xià gè xīngqī yǒu kǎoshì.",
         "I'll revise at home, because there's an exam next week."),
        ("B", "虽然你很忙，但是也要休息。", "Suīrán nǐ hěn máng, dànshì yě yào xiūxi.", "Although you're busy, you need to rest too."),
        ("A", "你说得对。我昨天学了三个小时。", "Nǐ shuō de duì. Wǒ zuótiān xué le sān gè xiǎoshí.",
         "You're right. I studied for three hours yesterday."),
    ]),
]

L2_CHECKPOINTS = [
    (12, "Mid-course test: an HSK 3 listening paper, plus a 5-minute conversation with a tutor",
     "70% or higher in listening; the conversation finishes without switching to English"),
    (24, "A full HSK 3 practice paper and the HSK 3 speaking test; a 5-minute conversation about plans, hobbies and the past week; "
         "a 100-character diary entry handwritten; all ten grammar points used in your own sentences",
     "70% or higher in listening and reading; no switch to English; no more than 5 errors in the diary entry"),
]

L2_WEEKLY_CHECKLIST = [
    "Five or six study days done, 60 minutes each",
    "All due flashcards cleared, including sentence cards",
    "About 25 new words learned, plus the week's grammar point",
    "One recording of yourself retelling a clip",
    "Two 30-minute tutor lessons focused on conversation",
    "One written paragraph sent to the tutor to correct",
]

# Level 3 (HSK 4): plan section "Level 3 Intermediate".
L3_WEEKS = [
    (1, "Bridge: gaps from Level 2", "Revise the ten Level 2 points", "Take an HSK 3 practice paper and list gaps", False),
    (2, "Describing change", "Point 2 (越来越)", "Describe how your city has changed", False),
    (3, "Things that happen to you", "Point 1 (被)", "5 passive sentences about daily events", False),
    (4, "Adding information", "Point 3 (除了…以外)", "Talk about hobbies beyond the usual", False),
    (5, "Emphasis", "Point 5 (连…都)", "Describe a bad day with emphasis", False),
    (6, "Details of past events", "Point 6 (是…的)", "Ask someone how, when and where they did something", False),
    (7, "Sequence and speed", "Point 7 (一…就)", "Describe your morning routine", False),
    (8, "Comparing products", "Point 4 (不但…而且)", "Compare two phones or two shops", False),
    (9, "Giving advice", "Point 8 (即使…也)", "Advise a friend in 6 sentences", False),
    (10, "Review and speaking", "Points 1–8", "Record a 3-minute talk on a familiar topic", False),
    (11, "Opinions", "Point 9 (对…来说)", "Give your view on a news item", False),
    (12, "Describing two qualities", "Point 10 (既…又)", "Mid-course test: HSK 4 reading, plus a 10-minute conversation", True),
    (13, "Reading short articles", "Skimming for the main idea", "Summarise a 400-character article", False),
    (14, "Work and careers", "Polite and formal wording", "Write a 120-character email", False),
    (15, "Technology and daily life", "Linking sentences", "Argue for or against one technology", False),
    (16, "Environment and health", "Linking sentences", "Give a 2-minute talk", False),
    (17, "Education and study", "Revise points 1–10 in new topics", "Describe your own study method", False),
    (18, "Culture and festivals", "Revise points 1–10 in new topics", "Explain a festival to a visitor", False),
    (19, "Travel and cities", "Revise points 1–10 in new topics", "Plan a trip in 8 sentences", False),
    (20, "Money and shopping", "Revise points 1–10 in new topics", "Compare two ways of paying", False),
    (21, "Review of all ten points", "Points 1–10", "Write 10 sentences, one per point", False),
    (22, "Mock HSK 4 paper", "Listening, reading, writing", "Score yourself and list weak points", False),
    (23, "HSK 4 speaking practice", "Speaking test format", "Record answers to 5 practice questions", False),
    (24, "Final self-test", "All points", "The Level 3 self-tests", True),
]

L3_PATTERNS = [
    (1, "被 passive", "我的手机被偷了。", "Wǒ de shǒujī bèi tōu le.", "My phone was stolen.", 3),
    (2, "越来越", "天气越来越冷。", "Tiānqì yuèláiyuè lěng.", "The weather is getting colder and colder.", 2),
    (3, "除了…以外，还…", "除了英语以外，我还会说中文。", "Chúle Yīngyǔ yǐwài, wǒ hái huì shuō Zhōngwén.",
     "Besides English, I can also speak Chinese.", 4),
    (4, "不但…而且…", "他不但会唱歌，而且会跳舞。", "Tā búdàn huì chànggē, érqiě huì tiàowǔ.", "He can not only sing but also dance.", 8),
    (5, "连…都…", "他连早饭都没吃。", "Tā lián zǎofàn dōu méi chī.", "He didn't even eat breakfast.", 5),
    (6, "是…的 for emphasis", "我是昨天到的。", "Wǒ shì zuótiān dào de.", "It was yesterday that I arrived.", 6),
    (7, "一…就…", "他一下班就回家。", "Tā yí xiàbān jiù huí jiā.", "As soon as he finishes work he goes home.", 7),
    (8, "即使…也…", "即使下雨，我们也去。", "Jíshǐ xià yǔ, wǒmen yě qù.", "Even if it rains, we will go.", 9),
    (9, "对…来说", "对我来说，这很难。", "Duì wǒ lái shuō, zhè hěn nán.", "For me, this is hard.", 11),
    (10, "既…又…", "这家饭店既便宜又好吃。", "Zhè jiā fàndiàn jì piányi yòu hǎochī.", "This restaurant is both cheap and tasty.", 12),
]

L3_CHECKPOINTS = [
    (12, "Mid-course test: an HSK 4 reading paper, plus a 10-minute conversation with a tutor",
     "70% or higher in reading; you keep the conversation going without English"),
    (24, "A full HSK 4 practice paper and the HSK 4 speaking test; a 10-minute conversation defending an opinion; "
         "a 120-character email; a 400-character article summarised aloud in 5 sentences",
     "70% or higher in listening, reading and writing; no more than 5 errors in the email; the summary spoken without notes"),
]

L3_WEEKLY_CHECKLIST = [
    "Five or six study days done, 75 minutes each",
    "All due flashcards cleared, words shown inside sentences",
    "About 50 new words learned, about 8 a day",
    "Five reading texts of 300–600 characters, each summarised aloud",
    "One 120-character note or email written",
    "Two 45-minute tutor lessons: one free conversation, one correcting your writing",
]

# Level 4 (HSK 5-6): plan section "Level 4 Advanced intermediate". Weeks 1-24 are course 4
# (stage 4a, HSK 5); weeks 25-48 are course 5 (stage 4b, HSK 6), the plan's weeks 1-24 of that course.
L4_WEEKS = [
    (1, "Stage 4a · Bridge: gaps from Level 3", "Revise the ten Level 3 points", "Take an HSK 4 practice paper and list gaps", False),
    (2, "Reading the news", "Headline vocabulary", "Summarise a news item in 3 sentences", False),
    (3, "Whatever the situation", "Connector 1 (不管…都)", "5 sentences about habits you keep", False),
    (4, "What success requires", "Connector 4 (只有…才)", "Say what success requires in 5 sentences", False),
    (5, "Society and daily life", "Reading 800 characters", "Give a 2-minute talk", False),
    (6, "Economy and work", "Reading 1,000 characters", "Write a 200-character summary", False),
    (7, "Despite the difficulty", "Connector 5 (尽管…还是)", "Describe a hard task you finished", False),
    (8, "No matter the result", "Connector 8 (无论…都)", "Argue a point in 8 sentences", False),
    (9, "Education", "Reading 1,000 characters", "Compare two education systems", False),
    (10, "Review and speaking", "Connectors 1, 4, 5 and 8", "Record a 3-minute opinion", False),
    (11, "Technology", "Reading 1,200 characters", "Debate one technology in a role-play", False),
    (12, "Mid-course test", "HSK 5 reading", "HSK 5 reading paper, plus a 15-minute discussion", True),
    (13, "Health and lifestyle", "Reading 1,200 characters", "Write a 250-character opinion", False),
    (14, "Environment", "Reading 1,200 characters", "Summarise an article, then give your view", False),
    (15, "Culture and history", "Reading 1,500 characters", "Explain a historical event briefly", False),
    (16, "Law and public rules", "Formal wording", "Explain a rule and its reason", False),
    (17, "Travel and geography", "Reading 1,500 characters", "Present a region in 3 minutes", False),
    (18, "Business", "Formal wording", "Write a short business email", False),
    (19, "Interviews and opinions", "Listening at normal speed", "Retell an interview in your own words", False),
    (20, "Essay writing", "Structure: claim, reason, example", "Write a 300-character essay", False),
    (21, "Review", "Connectors 1, 4, 5 and 8", "Write 8 sentences, one per structure", False),
    (22, "Mock HSK 5 paper", "Listening, reading, writing", "Score yourself and list weak points", False),
    (23, "HSK 5 speaking practice", "Speaking test format", "Record answers to 5 practice questions", False),
    (24, "Stage 4a final self-test", "All structures", "The stage 4a self-test", True),
    (25, "Stage 4b · Bridge: gaps from HSK 5", "Revise stage 4a structures", "Take an HSK 5 practice paper and list gaps", False),
    (26, "Formal and written register", "Written versus spoken words", "Rewrite a spoken paragraph in a formal style", False),
    (27, "Rather than", "Connector 2 (与其…不如)", "Give advice using the structure 5 times", False),
    (28, "Explaining causes", "Connector 3 (之所以…是因为)", "Explain 5 causes behind a news event", False),
    (29, "Society", "Reading 1,500 characters", "Give a 3-minute talk", False),
    (30, "Economy and finance", "Reading 1,500 characters", "Summarise an economic article", False),
    (31, "Let alone", "Connector 6 (何况)", "Make 5 arguments from easy to hard", False),
    (32, "So that", "Connector 7 (以便)", "Write instructions explaining why each step matters", False),
    (33, "Institutions", "Formal wording", "Explain how an institution works", False),
    (34, "Review and translation", "Connectors 2, 3, 6 and 7", "Translate a 150-character paragraph both ways", False),
    (35, "Science and innovation", "Reading 1,800 characters", "Present a scientific idea simply", False),
    (36, "Mid-course test", "HSK 6 reading", "HSK 6 reading paper, plus a 20-minute discussion", True),
    (37, "Literature", "Reading short stories", "Retell a short story", False),
    (38, "History", "Reading 1,800 characters", "Explain a cause and effect in history", False),
    (39, "Media and advertising", "Reading 1,800 characters", "Analyse an advert in writing", False),
    (40, "Ethics and public debate", "Formal argument", "Defend a position, then argue against it", False),
    (41, "Translation practice", "Both directions", "Translate a 200-character passage", False),
    (42, "Essay writing", "Structure: claim, evidence, counter-argument", "Write a 300-character essay", False),
    (43, "Idioms and set phrases", "Four-character idioms in context", "Use 10 idioms in a paragraph", False),
    (44, "Presenting an argument", "Speaking for 5 minutes", "Present and take questions", False),
    (45, "Review", "Connectors 2, 3, 6 and 7", "Write 8 sentences, one per structure", False),
    (46, "Mock HSK 6 paper", "Listening, reading, writing", "Score yourself and list weak points", False),
    (47, "HSK 6 speaking practice", "Speaking test format", "Record answers to 5 practice questions", False),
    (48, "Stage 4b final self-test", "All structures", "The stage 4b self-test", True),
]

# The plan's eight connectors; the week is when the calendar teaches each one.
L4_PATTERNS = [
    (1, "不管…都…", "不管多忙，他都坚持锻炼。", "Bùguǎn duō máng, tā dōu jiānchí duànliàn.", "No matter how busy, he keeps exercising.", 3),
    (2, "与其…不如…", "与其抱怨，不如想办法解决。", "Yǔqí bàoyuàn, bùrú xiǎng bànfǎ jiějué.", "Rather than complain, better to find a solution.", 27),
    (3, "之所以…是因为…", "他之所以迟到，是因为堵车。", "Tā zhī suǒyǐ chídào, shì yīnwèi dǔchē.", "The reason he was late is the traffic.", 28),
    (4, "只有…才…", "只有多练习，才能进步。", "Zhǐyǒu duō liànxí, cái néng jìnbù.", "Only with more practice can you improve.", 4),
    (5, "尽管…还是…", "尽管很累，他还是完成了工作。", "Jǐnguǎn hěn lèi, tā háishi wánchéng le gōngzuò.", "Although tired, he still finished the work.", 7),
    (6, "何况", "大人都觉得难，何况孩子呢？", "Dàren dōu juéde nán, hékuàng háizi ne?", "Even adults find it hard, let alone children.", 31),
    (7, "以便", "请提前告诉我，以便我安排时间。", "Qǐng tíqián gàosu wǒ, yǐbiàn wǒ ānpái shíjiān.", "Tell me in advance so that I can plan my time.", 32),
    (8, "无论…都…", "无论结果如何，我们都接受。", "Wúlùn jiéguǒ rúhé, wǒmen dōu jiēshòu.", "Whatever the result, we accept it.", 8),
]

# The plan's five starter idioms are words in week 43 (see PLAN_WORDS in build_content.py).

L4_CHECKPOINTS = [
    (12, "Mid-course test: an HSK 5 reading paper, plus a 15-minute discussion with a tutor",
     "70% or higher in reading; you give reasons and answer counter-arguments"),
    (24, "Stage 4a self-test: a full HSK 5 practice paper and the HSK 5 speaking test; a 300-character essay",
     "70% or higher on the paper; no more than 8 errors in the essay"),
    (36, "Mid-course test: an HSK 6 reading paper, plus a 20-minute discussion with a tutor",
     "70% or higher in reading; you keep a formal register through the discussion"),
    (48, "Stage 4b self-test: a full HSK 6 practice paper and the HSK 6 speaking test; a 15-minute news discussion; "
         "a 200-character passage translated both ways",
     "70% or higher on the paper; a tutor confirms the translation in both directions"),
]

L4_WEEKLY_CHECKLIST = [
    "Five or six study days done, 90 minutes each",
    "All due flashcards cleared, with collocations and idioms",
    "80 new words in stage 4a or 90 in stage 4b, plus 5 four-character idioms",
    "Five authentic articles of 800–1,500 characters read, unknown words carded",
    "One 300-character essay written",
    "Two 60-minute tutor lessons: one debate, one rewriting your essay",
]

# Level 5 (HSK 7-9): plan section "Level 5 Advanced". Weeks 1-24 are course 6 from the plan's calendar.
# Weeks 25-72 (courses 7 and 8) have no calendar in the plan: these follow the plan's focus for each
# course ("deeper specialist reading, interpreting and longer writing"; "literary and academic texts,
# then the HSK 7-9 exam") and are this app's own design.
L5_WEEKS = [
    (1, "Course 6 · Bridge: gaps from HSK 6", "Revise stage 4b structures", "Take an HSK 6 practice paper and list gaps", False),
    (2, "Choose your field", "Primary-source reading in your field", "Build a 50-term glossary", False),
    (3, "Newspaper commentary", "Formal written register", "Summarise a commentary in 150 characters", False),
    (4, "Long-form essays", "How Chinese essays build an argument", "Outline an essay and critique the outline", False),
    (5, "Spoken versus written", "Register contrast", "Rewrite a speech as a report", False),
    (6, "Debate", "Rebuttal phrases", "A 10-minute debate with a native professional", False),
    (7, "Fiction: short stories", "Literary vocabulary", "Retell and review a story", False),
    (8, "Classical fragments 1", "Common classical particles", "Explain a short passage in modern Chinese", False),
    (9, "Idioms in context", "Set phrases and proverbs", "Use 15 idioms in a 400-character text", False),
    (10, "Review and interpreting", "Consecutive interpreting basics", "Interpret a 2-minute talk", False),
    (11, "Your field: vocabulary", "Technical terms", "Present your field for 5 minutes", False),
    (12, "Mid-course test", "Essay and discussion", "A 600-character essay, plus a 30-minute discussion", True),
    (13, "Policy and official documents", "Formal documents", "Summarise a policy document", False),
    (14, "Economics and business", "Reading 2,000 characters", "Write a 400-character analysis", False),
    (15, "Science and technology", "Reading 2,000 characters", "Explain a technical idea to a general reader", False),
    (16, "Culture and the arts", "Reading a review", "Write a 400-character review", False),
    (17, "Classical fragments 2", "Common classical particles", "Explain a second passage", False),
    (18, "Interpreting practice", "Both directions", "Interpret a 3-minute talk each way", False),
    (19, "Translation practice", "Accuracy over fluency", "Translate a 300-character text each way", False),
    (20, "Presenting in your field", "Speaking for 10 minutes", "Present and answer questions", False),
    (21, "Review", "Weak points from the course", "Rewrite your three weakest pieces", False),
    (22, "Mock exam", "HSK 7–9 practice paper", "Score yourself and list weak points", False),
    (23, "Speaking practice", "Extended answers", "Record a 5-minute extended answer", False),
    (24, "Course 6 final self-test", "All skills", "A 600-character essay and a 30-minute discussion", True),
    # Course 7 (app's own design): deeper specialist reading, interpreting and longer writing.
    (25, "Course 7 · Bridge: gaps from course 6", "Revise your weakest registers", "List 20 gaps from the course 6 self-test", False),
    (26, "Research articles in your field", "Abstracts and conclusions", "Summarise a research abstract in 200 characters", False),
    (27, "Data and reports", "Describing figures and trends", "Describe a chart in 300 characters", False),
    (28, "Meetings and minutes", "Formal spoken register", "Write the minutes of a recorded meeting", False),
    (29, "Negotiation", "Hedging and concession", "A 15-minute negotiation role-play", False),
    (30, "Contracts and agreements", "Legal and formal wording", "Explain the key terms of a contract", False),
    (31, "Long-form journalism", "Reading 3,000 characters", "Write an 800-character response", False),
    (32, "Interpreting: numbers and names", "Note-taking for interpreting", "Interpret a 5-minute talk with figures", False),
    (33, "Classical fragments 3", "Classical sentence patterns", "Explain a passage and the idioms it gave", False),
    (34, "Review and interpreting", "Consecutive interpreting both ways", "Interpret a 5-minute talk each way", False),
    (35, "Opinion columns", "Persuasive structure", "Write an 800-character column", False),
    (36, "Mid-course test", "Essay and interpreting", "An 800-character essay, plus a 5-minute interpreting task", True),
    (37, "Public speaking", "Speeches and toasts", "Give a 10-minute speech", False),
    (38, "Social issues", "Reading 3,000 characters", "Compare two positions in writing", False),
    (39, "History in depth", "Historical narrative", "Explain a turning point in 600 characters", False),
    (40, "Philosophy and ideas", "Abstract vocabulary", "Explain one idea to a general reader", False),
    (41, "Translation: your field", "Terminology consistency", "Translate a 500-character field text each way", False),
    (42, "Interpreting practice", "Longer segments", "Interpret a 10-minute talk", False),
    (43, "Long report writing", "Sections, headings and summaries", "Write a 1,000-character report", False),
    (44, "Presenting a project", "Speaking for 15 minutes", "Present and defend a project", False),
    (45, "Review", "Weak points from the course", "Rewrite your three weakest pieces", False),
    (46, "Mock exam", "HSK 7–9 practice paper", "Score yourself and list weak points", False),
    (47, "Speaking practice", "Extended answers", "Record a 10-minute talk with questions", False),
    (48, "Course 7 final self-test", "All skills", "A 1,000-character report and a 10-minute interpreting task", True),
    # Course 8 (app's own design): literary and academic texts, then the HSK 7-9 exam.
    (49, "Course 8 · Bridge: gaps from course 7", "Revise your weakest registers", "List 20 gaps from the course 7 self-test", False),
    (50, "Modern short fiction", "Literary description", "Write a 600-character story", False),
    (51, "Modern essays (散文)", "Lyrical prose", "Write a 600-character personal essay", False),
    (52, "Modern poetry", "Imagery and rhythm", "Read a poem aloud and explain it", False),
    (53, "Tang poetry", "Classical verse forms", "Recite and explain two Tang poems", False),
    (54, "Classical prose", "Classical function words", "Explain a classical prose passage", False),
    (55, "Academic writing", "Citations and hedging", "Write a 1,000-character literature review", False),
    (56, "Academic lectures", "Note-taking at full speed", "Summarise a 30-minute lecture", False),
    (57, "Literary criticism", "Evaluative language", "Review a novel chapter in 800 characters", False),
    (58, "Review and translation", "Literary translation", "Translate a 300-character literary passage", False),
    (59, "Drama and film", "Dialogue and subtext", "Analyse a scene in 600 characters", False),
    (60, "Mid-course test", "Literary reading and essay", "Explain an unseen literary passage, plus a 1,000-character essay", True),
    (61, "Novels: a full chapter", "Reading 5,000 characters", "Retell and discuss a chapter", False),
    (62, "Academic debate", "Argument and counter-argument", "A 30-minute debate on an abstract topic", False),
    (63, "Classical fragments 4", "Classical allusions in modern texts", "Find and explain 10 allusions", False),
    (64, "Interpreting: academic talks", "Simultaneous listening practice", "Interpret a 10-minute academic talk", False),
    (65, "Exam writing", "HSK 7–9 writing tasks", "Write two timed exam essays", False),
    (66, "Exam reading", "HSK 7–9 reading tasks", "A timed reading section", False),
    (67, "Exam listening", "HSK 7–9 listening tasks", "A timed listening section", False),
    (68, "Exam speaking and translation", "HSK 7–9 speaking and translation tasks", "Record a full speaking section", False),
    (69, "Review", "Weak points from the mock sections", "Rewrite your three weakest pieces", False),
    (70, "Mock exam 1", "Full HSK 7–9 practice paper", "Score yourself and list weak points", False),
    (71, "Mock exam 2", "Full HSK 7–9 practice paper", "Score yourself against mock exam 1", False),
    (72, "Level 5 final self-test", "All skills", "The Level 5 self-tests, then sit the HSK 7–9 exam", True),
]

# Level 5 has no grammar checklist in the plan ("you gain range by reading and writing in specialist
# registers"). These are the formal structures in the plan's own Level 5 samples, to drill.
L5_PATTERNS = [
    (1, "随着… (with the development of)", "随着技术的发展，生活越来越方便。", "Suízhe jìshù de fāzhǎn, shēnghuó yuèláiyuè fāngbiàn.",
     "With the development of technology, life is ever more convenient.", 3),
    (2, "一方面…另一方面…", "一方面，自动化提高了效率；另一方面，它也引发了担忧。", "Yì fāngmiàn, zìdònghuà tígāo le xiàolǜ; lìng yì fāngmiàn, tā yě yǐnfā le dānyōu.",
     "On the one hand, automation raises efficiency; on the other, it also raises worries.", 4),
    (3, "在…与…之间", "我们要在创新与稳定之间取得平衡。", "Wǒmen yào zài chuàngxīn yǔ wěndìng zhījiān qǔdé pínghéng.",
     "We must strike a balance between innovation and stability.", 5),
    (4, "不亦…乎 (classical: is it not…?)", "有朋自远方来，不亦乐乎？", "Yǒu péng zì yuǎnfāng lái, bú yì lè hū?",
     "To have friends come from far away: is that not a joy?", 8),
]

L5_CHECKPOINTS = [
    (12, "Mid-course test: a 600-character essay, plus a 30-minute discussion with a native professional",
     "A clear argument with no more than 8 errors; the discussion stays on an abstract topic in Chinese"),
    (24, "Course 6 self-test: a 30-minute discussion of policy, ethics or culture; a 600-character essay; "
         "a 3-minute talk interpreted both ways",
     "No more than 8 errors in the essay; the main points survive interpreting in both directions"),
    (36, "Mid-course test (course 7): an 800-character essay, plus a 5-minute talk interpreted consecutively",
     "No more than 8 errors; the figures and names in the talk come through correctly"),
    (48, "Course 7 self-test: a 1,000-character report in your field and a 10-minute talk interpreted both ways",
     "A tutor confirms the report's register and the interpreting's accuracy"),
    (60, "Mid-course test (course 8): explain an unseen literary passage in your own words; a 1,000-character essay",
     "The passage's meaning and register explained correctly; no more than 8 errors in the essay"),
    (72, "Level 5 self-tests: the HSK 7–9 exam at the level you want; an unseen literary or classical passage explained",
     "Certified at HSK 7, 8 or 9; the passage explained without help"),
]

L5_WEEKLY_CHECKLIST = [
    "Five or six study days done, 90 minutes or more each",
    "All due cards cleared: rare words, set phrases and literary idioms",
    "About 100 new words (80 in course 8), each marked by register",
    "Daily reading in your chosen field",
    "One essay of 600 characters or more, or one paragraph rewritten in another register",
    "Two sessions with a native professional: one debate, one interpreting a short talk",
]

def _weeks(rows):
    return [dict(week=w, theme=t, grammar=g, produce=p, checkpoint=c) for w, t, g, p, c in rows]


def _patterns(rows):
    return [dict(number=n, pattern=p, example=e, pinyin=py, meaning=m, week=w) for n, p, e, py, m, w in rows]


def _dialogues(rows):
    return [dict(d, lines=[dict(speaker=s, chinese=c, pinyin=p, english=e) for s, c, p, e in d["lines"]]) for d in rows]


def _checkpoints(rows):
    return [dict(week=w, task=t, pass_mark=p) for w, t, p in rows]


WEEKS = {1: L1_WEEKS, 2: L2_WEEKS, 3: L3_WEEKS, 4: L4_WEEKS, 5: L5_WEEKS}
PATTERNS = {1: L1_PATTERNS, 2: L2_PATTERNS, 3: L3_PATTERNS, 4: L4_PATTERNS, 5: L5_PATTERNS}
DIALOGUES = {1: L1_DIALOGUES, 2: L2_DIALOGUES}
CHECKPOINTS = {1: L1_CHECKPOINTS, 2: L2_CHECKPOINTS, 3: L3_CHECKPOINTS, 4: L4_CHECKPOINTS, 5: L5_CHECKPOINTS}
CHECKLISTS = {1: L1_WEEKLY_CHECKLIST, 2: L2_WEEKLY_CHECKLIST, 3: L3_WEEKLY_CHECKLIST, 4: L4_WEEKLY_CHECKLIST, 5: L5_WEEKLY_CHECKLIST}


def build_curriculum() -> dict:
    for level in LEVELS:
        weeks = WEEKS[level["number"]]
        assert [w[0] for w in weeks] == list(range(1, level["weeks"] + 1)), f"level {level['number']} weeks"
        assert {c[0] for c in CHECKPOINTS[level["number"]]} == {w[0] for w in weeks if w[4]}, f"level {level['number']} checkpoints"
    return {
        "levels": LEVELS,
        "routines": {str(level): [dict(kind=k, minutes=m, title=t, detail=d) for k, m, t, d in blocks]
                     for level, blocks in ROUTINES.items()},
        "weeks": {str(n): _weeks(rows) for n, rows in WEEKS.items()},
        "grammar": {str(n): _patterns(rows) for n, rows in PATTERNS.items()},
        "dialogues": {str(n): _dialogues(rows) for n, rows in DIALOGUES.items()},
        "checkpoints": {str(n): _checkpoints(rows) for n, rows in CHECKPOINTS.items()},
        "weekly_checklist": {str(n): rows for n, rows in CHECKLISTS.items()},
        "radicals": [dict(radical=r, name=n, meaning=m, examples=e) for r, n, m, e in RADICALS],
    }

if __name__ == "__main__":
    OUT.write_text(json.dumps(build_curriculum(), ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"wrote {OUT}")
