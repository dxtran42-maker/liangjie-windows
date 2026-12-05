from pathlib import Path

from liangjie_server.reference import numbered_to_marked, segment


def test_numbered_to_marked():
    assert numbered_to_marked("xie4 xie5") == "xièxie"
    assert numbered_to_marked("Zhong1 guo2") == "Zhōngguó"
    assert numbered_to_marked("lu:4") == "lǜ"
    assert numbered_to_marked("gui4") == "guì"
    assert numbered_to_marked("liu4") == "liù"
    assert numbered_to_marked("zhou1") == "zhōu"


def test_segment_prefers_long_words():
    assert segment("我想吃面条。") == ["我", "想", "吃", "面条", "。"]


def test_dictionary_search(auth_client):
    eat = auth_client.get("/v1/dictionary", params={"q": "eat"}).json()
    assert eat[0]["simplified"] == "吃"
    by_pinyin = auth_client.get("/v1/dictionary", params={"q": "xiexie"}).json()
    assert by_pinyin[0]["simplified"] == "谢谢"
    assert by_pinyin[0]["pinyin"] == "xièxie"
    assert by_pinyin[0]["word_id"] is not None and by_pinyin[0]["app_level"] == 1
    hanzi = auth_client.get("/v1/dictionary", params={"q": "面条"}).json()
    assert hanzi[0]["simplified"] == "面条" and hanzi[0]["tones"] == [4, 2]


def test_segment_endpoint_marks_course_words(auth_client):
    tokens = auth_client.post("/v1/text/segment", json={"text": "我想吃面条。"}).json()
    assert [t["text"] for t in tokens] == ["我", "想", "吃", "面条", "。"]
    assert tokens[3]["entries"][0]["meanings"][0] == "noodles"
    assert tokens[4]["is_word"] is False
    water = auth_client.post("/v1/text/segment", json={"text": "水"}).json()
    assert water[0]["entries"][0]["pinyin"] == "shuǐ"  # not the surname Shuǐ


def test_strokes(auth_client):
    data = auth_client.get("/v1/strokes/吃").json()
    assert len(data["strokes"]) == 6 and len(data["medians"]) == 6
    assert auth_client.get("/v1/strokes/A").status_code == 404


def test_readings_unlock_with_the_week(auth_client):
    listing = auth_client.get("/v1/readings").json()
    assert len(listing) >= 8
    unlocked = {r["id"] for r in listing if r["unlocked"]}
    assert unlocked == set()  # week 1: the first reading is in week 3
    reading = auth_client.get("/v1/readings/l1-07-food").json()
    assert reading["title"] == "我想吃面条" and reading["english"]


def test_tts_uses_cache_and_falls_back(auth_client, tmp_path):
    calls = []

    async def fake(text, voice, rate, target: Path):
        calls.append((text, voice, rate))
        target.write_bytes(b"ID3fake-mp3")

    auth_client.app.state.synthesizer = fake
    first = auth_client.get("/v1/tts", params={"text": "你好"})
    assert first.status_code == 200 and first.headers["content-type"] == "audio/mpeg"
    assert first.content == b"ID3fake-mp3"
    auth_client.get("/v1/tts", params={"text": "你好"})
    assert len(calls) == 1  # second time from the cache
    assert calls[0][1] == "zh-CN-XiaoxiaoNeural"

    async def broken(*_args):
        raise OSError("offline")

    auth_client.app.state.synthesizer = broken
    failed = auth_client.get("/v1/tts", params={"text": "再见", "speed": "slow"})
    assert failed.status_code == 503
    assert failed.json()["detail"] == "The online voice is not available right now."
