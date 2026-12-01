import json

import pytest

import transcript_io as tio
from conftest import needs_ffmpeg

SRT = """1
00:00:00,500 --> 00:00:02,000
আমি আজকে একটা <i>জিনিস</i>

2
00:00:04,000 --> 00:00:05,500
Claude Code
দেখাবো
"""

VTT = """WEBVTT

NOTE made by a phone app

00:01.000 --> 00:02.500 align:start
hello there

00:03.000 --> 00:04.000
second line
"""


def write(tmp_path, name, text):
    p = tmp_path / name
    p.write_text(text, encoding="utf-8")
    return str(p)


def test_srt(tmp_path):
    segs = tio.load_any(write(tmp_path, "a.srt", SRT))
    assert [s["start"] for s in segs] == [0.5, 4.0]
    assert segs[0]["text"] == "আমি আজকে একটা জিনিস"  # inline tags stripped
    assert segs[1]["text"] == "Claude Code দেখাবো"  # multi-line cue joined


def test_vtt_without_hours(tmp_path):
    segs = tio.load_any(write(tmp_path, "a.vtt", VTT))
    assert [(s["start"], s["end"], s["text"]) for s in segs] == [(1.0, 2.5, "hello there"), (3.0, 4.0, "second line")]


def test_timestamped_txt_ranges_and_points(tmp_path):
    txt = "[0:01 - 0:03] first line\n(00:00:05) second line\ncontinues here\n00:09.5 third\n"
    segs = tio.load_any(write(tmp_path, "a.txt", txt))
    assert segs[0] == {"start": 1.0, "end": 3.0, "text": "first line"}
    assert segs[1]["start"] == 5.0 and segs[1]["text"] == "second line continues here"
    assert 5.0 < segs[1]["end"] <= 9.5  # end inferred, never past the next line
    assert segs[2]["start"] == 9.5


def test_json_shapes(tmp_path):
    whisper = {"segments": [{"start": 0, "end": 2, "text": " hi there",
                             "words": [{"word": " hi", "start": 0.1, "end": 0.5}, {"word": " there", "start": 0.6, "end": 1.2}]}]}
    sentences = [{"start": 0, "end": 1, "text": "one two"}]
    words = [{"word": "a", "start": 0, "end": 0.2}, {"word": "b", "start": 1.5, "end": 1.7}]
    groq_top_words = {"segments": [{"start": 0, "end": 2, "text": "x y"}],
                      "words": [{"word": "x", "start": 0.2, "end": 0.4}, {"word": "y", "start": 0.9, "end": 1.1}]}
    deepgram = {"results": {"channels": [{"alternatives": [{"words": [
        {"word": "ok", "punctuated_word": "Ok.", "start": 0.0, "end": 0.3}]}]}]}}
    assert tio.to_words(tio.parse_json(whisper))[1] == {"word": "there", "start": 0.6, "end": 1.2}
    assert tio.parse_json(sentences)[0]["text"] == "one two"
    assert len(tio.parse_json(words)) == 2  # split at the 1.3 s pause
    assert [w["word"] for w in tio.to_words(tio.parse_json(groq_top_words))] == ["x", "y"]
    assert tio.parse_json(deepgram)[0]["text"] == "ok"
    p = write(tmp_path, "w.json", json.dumps(whisper))
    assert tio.load_any(p)[0]["words"][0]["word"] == "hi"


def test_estimated_word_times_stay_inside_segment():
    words = tio.segment_words({"start": 2.0, "end": 5.0, "text": "এক দুই, তিন চার"})
    assert len(words) == 4
    assert words[0]["start"] == 2.0 and words[-1]["end"] <= 5.0
    assert all(a["end"] <= b["start"] for a, b in zip(words, words[1:]))


def test_empty_file_is_a_clear_error(tmp_path):
    with pytest.raises(ValueError, match="No timed lines"):
        tio.load_any(write(tmp_path, "a.txt", "just some text\nwithout times\n"))


@pytest.mark.parametrize("url,ok", [
    ("https://api.groq.com/openai/v1/audio/transcriptions", True),
    ("http://localhost:8000/v1/audio/transcriptions", True),
    ("http://example.com/v1", False),
    ("file:///etc/passwd", False),
])
def test_validate_api_url(url, ok):
    if ok:
        assert tio.validate_api_url(url) == url
    else:
        with pytest.raises(ValueError):
            tio.validate_api_url(url)


def test_stt_provider_precedence(clean_env, monkeypatch):
    assert tio.stt_config() is None
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    assert tio.stt_config()[2] == "whisper-1"
    monkeypatch.setenv("GROQ_API_KEY", "gsk-test")
    assert tio.stt_config()[0] == "https://api.groq.com/openai/v1"
    monkeypatch.setenv("RAWCUT_STT_API_KEY", "x")  # custom key without base url is ignored
    assert tio.stt_config()[0] == "https://api.groq.com/openai/v1"
    monkeypatch.setenv("RAWCUT_STT_BASE_URL", "http://localhost:9000/v1")
    monkeypatch.setenv("RAWCUT_STT_MODEL", "my-whisper")
    assert tio.stt_config()[0:3] == ("http://localhost:9000/v1", "x", "my-whisper")


def test_env_file_is_read_and_never_overrides(clean_env, monkeypatch):
    (clean_env / ".env").write_text('GROQ_API_KEY="from-file"\nOPENAI_API_KEY=\n', encoding="utf-8")
    assert tio.stt_config()[1] == "from-file"
    rows = {r["env"]: r["ready"] for r in tio.providers()["stt"]}
    assert rows["GROQ_API_KEY"] and not rows["OPENAI_API_KEY"]


def test_multipart_body(tmp_path):
    f = tmp_path / "a.mp3"
    f.write_bytes(b"ID3fake")
    body, ctype = tio._multipart([("model", "whisper-large-v3"), ("timestamp_granularities[]", "word")], "file", str(f))
    boundary = ctype.split("boundary=")[1]
    assert body.endswith(f"--{boundary}--\r\n".encode())
    assert b'name="model"\r\n\r\nwhisper-large-v3' in body and b"ID3fake" in body


@needs_ffmpeg
def test_stt_chunks_are_stitched_with_offsets(tmp_path, monkeypatch):
    import subprocess
    audio = tmp_path / "long.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=f=300:d=25", str(audio)], check=True)
    calls = []

    def fake_request(cfg, mp3, lang, prompt, timeout=300):
        calls.append(mp3)
        # each 12 s chunk hears a word at 0.5 s and one at 10.5 s (inside the 2 s overlap):
        # the overlap word of chunk N is the 0.5 s word of chunk N+1, so it must survive exactly once
        return {"segments": [{"start": 0, "end": 11, "text": "a b"}],
                "words": [{"word": "head", "start": 0.5, "end": 0.9}, {"word": "edge", "start": 10.5, "end": 10.9}]}

    monkeypatch.setattr(tio, "_stt_request", fake_request)
    segs = tio.stt_transcribe(str(audio), cfg=("https://x/v1", "k", "m", "fake"), chunk_s=10.0, overlap_s=2.0)
    starts = [round(w["start"], 2) for w in tio.to_words(segs)]
    assert len(calls) == 3
    assert starts == [0.5, 10.5, 20.5, 30.5]  # offsets applied, overlap duplicates dropped
