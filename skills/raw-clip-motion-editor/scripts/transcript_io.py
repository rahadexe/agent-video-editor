#!/usr/bin/env python3
"""
transcript_io.py: one place for getting timed text in or out of the pipeline.

Standard library only (plus ffmpeg on PATH for `stt`). The same file ships in
`skills/raw-cut/scripts/` and `skills/raw-clip-motion-editor/scripts/` so each
skill still works when installed on its own; CI checks the two copies match.

What it does
  import     any timed transcript file -> normalized segments / word timings
             (.srt, .vtt, Whisper/Deepgram-style .json, sentence or word .json,
             timestamped .txt such as "[00:01.2] text" or "0:01 - 0:04 text")
  stt        speech-to-text through any OpenAI-compatible /audio/transcriptions
             endpoint (Groq, OpenAI, a local whisper server, ...) with word times
  providers  list which transcription providers this machine can use right now
             (key presence only, never prints a key)

Usage
  python transcript_io.py import subs.srt --out transcript.json            # word list
  python transcript_io.py import subs.srt --out sentences.json --segments  # sentence list
  python transcript_io.py stt voice.wav --out transcript.json --lang bn
  python transcript_io.py providers [--json]

Environment (all optional; first match wins for `stt`)
  RAWCUT_STT_BASE_URL + RAWCUT_STT_API_KEY [+ RAWCUT_STT_MODEL]   any OpenAI-compatible STT
  GROQ_API_KEY     -> https://api.groq.com/openai/v1, whisper-large-v3 (free tier)
  OPENAI_API_KEY   -> https://api.openai.com/v1, whisper-1 (paid)
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request
import uuid

PAUSE_END = re.compile(r"[,;:।?!.]$")

# ----------------------------------------------------------------------------- env
def load_env(start_dirs=None) -> None:
    """Read KEY=VALUE lines from the nearest .env (cwd, its parent, this skill) without overriding."""
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    dirs = list(start_dirs or [])
    d = os.getcwd()
    for _ in range(2):
        dirs.append(d)
        parent = os.path.dirname(d)
        if parent == d:
            break
        d = parent
    dirs.append(here)
    for d in dirs:
        p = os.path.join(d, ".env")
        if not os.path.isfile(p):
            continue
        with open(p, encoding="utf-8") as fh:
            for line in fh:
                if "=" in line and not line.lstrip().startswith("#"):
                    k, v = line.strip().split("=", 1)
                    if v.strip():
                        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def validate_api_url(url: str) -> str:
    parsed = urllib.parse.urlparse(url)
    host = (parsed.hostname or "").lower()
    if parsed.scheme == "https" and host:
        return url
    if parsed.scheme == "http" and host in ("localhost", "127.0.0.1", "::1"):
        return url
    raise ValueError("API base URL must use https:// (or http://localhost for a local server).")


# ----------------------------------------------------------------------------- providers
# Chat-audio providers understand retakes and false starts (best for raw-cut).
# STT providers return precise word times (best for motion-graphics timing).
CHAT_AUDIO = [
    ("RAWCUT_API_KEY", "custom chat-audio endpoint (RAWCUT_BASE_URL)", "paid or free, depends on endpoint"),
    ("GEMINI_API_KEY", "Google AI Studio Gemini (understands retakes, strong Bangla)", "free tier"),
]
STT = [
    ("RAWCUT_STT_API_KEY", "custom OpenAI-compatible STT (RAWCUT_STT_BASE_URL)", None, None, "depends"),
    ("GROQ_API_KEY", "Groq Whisper large-v3", "https://api.groq.com/openai/v1", "whisper-large-v3", "free tier"),
    ("OPENAI_API_KEY", "OpenAI Whisper", "https://api.openai.com/v1", "whisper-1", "paid"),
]


def providers() -> dict:
    load_env()
    e = os.environ.get
    chat = [{"env": k, "name": n, "cost": c, "ready": bool(e(k) or (k == "GEMINI_API_KEY" and e("GOOGLE_API_KEY")))}
            for k, n, c in CHAT_AUDIO]
    stt = [{"env": k, "name": n, "cost": c, "ready": bool(e(k))} for k, n, _b, _m, c in STT]
    return {"chat_audio": chat, "stt": stt}


def stt_config():
    """(base_url, key, model, label) for the first configured STT provider, else None."""
    load_env()
    e = os.environ.get
    for env, name, base, mdl, _cost in STT:
        if e(env):
            if env == "RAWCUT_STT_API_KEY":
                base = e("RAWCUT_STT_BASE_URL")
                if not base:
                    continue
            return base, e(env), e("RAWCUT_STT_MODEL") or mdl or "whisper-1", name
    return None


# ----------------------------------------------------------------------------- parsing
_TS = r"(?:(\d+):)?(\d{1,2}):(\d{2})(?:[.,](\d{1,3}))?"


def _secs(h, m, s, frac) -> float:
    v = int(h or 0) * 3600 + int(m) * 60 + int(s)
    if frac:
        v += int(frac.ljust(3, "0")[:3]) / 1000
    return float(v)


def _clean(text: str) -> str:
    text = re.sub(r"<[^>]+>", "", text)          # vtt/srt inline tags
    text = re.sub(r"\{\\[^}]*\}", "", text)       # ass-style tags
    return re.sub(r"\s+", " ", text).strip()


def parse_cues(text: str) -> list[dict]:
    """SRT and WebVTT."""
    arrow = re.compile(_TS + r"\s*-->\s*" + _TS)
    segs, cur = [], None
    for raw in text.splitlines():
        line = raw.strip("﻿").strip()
        m = arrow.search(line)
        if m:
            g = m.groups()
            cur = {"start": _secs(*g[0:4]), "end": _secs(*g[4:8]), "text": ""}
            segs.append(cur)
            continue
        if not line:
            cur = None
            continue
        if cur is not None:
            cur["text"] = (cur["text"] + " " + line).strip()
    out = []
    for s in segs:
        s["text"] = _clean(s["text"])
        if s["text"] and s["end"] > s["start"]:
            out.append(s)
    return out


def parse_timestamped_txt(text: str) -> list[dict]:
    """Lines starting with a time ("[00:01.2] hi", "0:01 - 0:04 hi", "(00:00:01) hi")."""
    rng = re.compile(r"^[\[(]?\s*" + _TS + r"\s*(?:-|–|to)\s*" + _TS + r"\s*[\])]?\s*[:\-–]?\s*(.*)$")
    one = re.compile(r"^[\[(]?\s*" + _TS + r"\s*[\])]?\s*[:\-–]?\s*(.*)$")
    rows = []
    for raw in text.splitlines():
        line = raw.strip("﻿").strip()
        if not line:
            continue
        m = rng.match(line)
        if m:
            g = m.groups()
            rows.append({"start": _secs(*g[0:4]), "end": _secs(*g[4:8]), "text": _clean(g[8])})
            continue
        m = one.match(line)
        if m:
            g = m.groups()
            rows.append({"start": _secs(*g[0:4]), "end": None, "text": _clean(g[4])})
        elif rows:  # continuation line
            rows[-1]["text"] = (rows[-1]["text"] + " " + _clean(line)).strip()
    for i, r in enumerate(rows):
        if r["end"] is None:
            nxt = rows[i + 1]["start"] if i + 1 < len(rows) else None
            est = r["start"] + max(1.0, 0.35 * len(r["text"].split()))
            r["end"] = min(nxt, est) if nxt is not None and nxt > r["start"] else est
    return [r for r in rows if r["text"] and r["end"] > r["start"]]


def _word_items(items) -> list[dict]:
    out = []
    for w in items:
        t = str(w.get("word", w.get("text", w.get("punctuated_word", "")))).strip()
        if t and "start" in w and "end" in w:
            out.append({"word": t, "start": float(w["start"]), "end": float(w["end"])})
    return out


def parse_json(data) -> list[dict]:
    """Whisper verbose_json, Deepgram, plain sentence lists, plain word lists."""
    if isinstance(data, dict):
        if "results" in data and isinstance(data["results"], dict):  # Deepgram
            try:
                alt = data["results"]["channels"][0]["alternatives"][0]
                return words_to_segments(_word_items(alt.get("words", [])))
            except (KeyError, IndexError):
                pass
        if isinstance(data.get("segments"), list) and data["segments"]:
            segs = []
            for s in data["segments"]:
                seg = {"start": float(s["start"]), "end": float(s["end"]), "text": _clean(str(s.get("text", "")))}
                if s.get("words"):
                    seg["words"] = _word_items(s["words"])
                segs.append(seg)
            top_words = _word_items(data.get("words") or [])
            if top_words and not any("words" in s for s in segs):
                for s in segs:
                    s["words"] = [w for w in top_words if s["start"] - 0.05 <= w["start"] < s["end"] + 0.05]
            return [s for s in segs if s["text"]]
        if isinstance(data.get("words"), list):
            return words_to_segments(_word_items(data["words"]))
        raise ValueError("Unrecognized JSON transcript object (expected 'segments' or 'words').")
    if isinstance(data, list) and data:
        if all(isinstance(x, dict) and "word" in x for x in data):
            return words_to_segments(_word_items(data))
        return [{"start": float(x["start"]), "end": float(x["end"]), "text": _clean(str(x["text"]))}
                for x in data if isinstance(x, dict) and str(x.get("text", "")).strip()]
    raise ValueError("Empty or unrecognized JSON transcript.")


def load_any(path: str) -> list[dict]:
    """Return sorted segments [{start, end, text, words?}] from any supported file."""
    ext = os.path.splitext(path)[1].lower()
    with open(path, encoding="utf-8-sig") as fh:
        text = fh.read()
    if ext == ".json":
        segs = parse_json(json.loads(text))
    elif ext in (".srt", ".vtt") or "-->" in text:
        segs = parse_cues(text)
    else:
        segs = parse_timestamped_txt(text)
    if not segs:
        raise ValueError(f"No timed lines found in {path}. Supported: .srt .vtt .json timestamped .txt")
    return sorted(segs, key=lambda s: s["start"])


# ----------------------------------------------------------------------------- words <-> segments
def segment_words(seg: dict) -> list[dict]:
    """Real word times when present, else spread words by length (about +/-0.3 s)."""
    if seg.get("words"):
        return [dict(w) for w in seg["words"]]
    ws = seg["text"].split()
    if not ws:
        return []
    weights = [max(len(w), 2) + (3 if PAUSE_END.search(w) else 0) for w in ws]
    total, span, t, out = sum(weights), seg["end"] - seg["start"], seg["start"], []
    for w, wt in zip(ws, weights):
        d = span * wt / total
        out.append({"word": w, "start": round(t, 2), "end": round(t + d * 0.92, 2)})
        t += d
    return out


def to_words(segs: list[dict]) -> list[dict]:
    return [w for s in segs for w in segment_words(s)]


def words_to_segments(words: list[dict], gap: float = 0.4) -> list[dict]:
    """Group words into phrases, splitting at pauses longer than `gap` seconds."""
    out, cur = [], []
    for w in words:
        if cur and w["start"] - cur[-1]["end"] > gap:
            out.append(cur)
            cur = []
        cur.append(w)
    if cur:
        out.append(cur)
    return [{"start": c[0]["start"], "end": c[-1]["end"], "text": " ".join(w["word"].strip() for w in c), "words": c}
            for c in out]


# ----------------------------------------------------------------------------- STT over HTTP
def _multipart(fields: list[tuple[str, str]], file_field: str, file_path: str):
    boundary = "----avt" + uuid.uuid4().hex
    parts = []
    for k, v in fields:
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode("utf-8"))
    with open(file_path, "rb") as fh:
        blob = fh.read()
    name = os.path.basename(file_path)
    parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{file_field}"; filename="{name}"\r\n'
                 f"Content-Type: audio/mpeg\r\n\r\n".encode("utf-8") + blob + b"\r\n")
    parts.append(f"--{boundary}--\r\n".encode("utf-8"))
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def _stt_request(cfg, mp3_path: str, lang: str | None, prompt: str | None, timeout: int = 300) -> dict:
    base, key, model, _label = cfg
    fields = [("model", model), ("response_format", "verbose_json"), ("temperature", "0"),
              ("timestamp_granularities[]", "word"), ("timestamp_granularities[]", "segment")]
    if lang:
        fields.append(("language", lang))
    if prompt:
        fields.append(("prompt", prompt))
    body, ctype = _multipart(fields, "file", mp3_path)
    url = validate_api_url(base.rstrip("/") + "/audio/transcriptions")
    req = urllib.request.Request(url, body, {"Authorization": "Bearer " + key, "Content-Type": ctype,
                                             "User-Agent": "agent-video-editor/1.1"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def _duration(path: str) -> float:
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                   "-of", "csv=p=0", path]).decode().strip()
    return float(out)


def stt_transcribe(audio_path: str, lang: str | None = None, prompt: str | None = None,
                   chunk_s: float = 600.0, overlap_s: float = 2.0, cfg=None) -> list[dict]:
    """Transcribe with word times; long audio is sent in chunks (<25 MB each) and stitched."""
    cfg = cfg or stt_config()
    if not cfg:
        raise RuntimeError("No STT provider configured. Set GROQ_API_KEY (free tier), OPENAI_API_KEY, "
                           "or RAWCUT_STT_BASE_URL + RAWCUT_STT_API_KEY.")
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg is required for stt.")
    dur = _duration(audio_path)
    tmp = tempfile.mkdtemp(prefix="avt_stt_")
    words: list[dict] = []
    try:
        starts = [0.0]
        while starts[-1] + chunk_s < dur:
            starts.append(starts[-1] + chunk_s)
        for i, a in enumerate(starts):
            b = min(dur, a + chunk_s + overlap_s)
            mp3 = os.path.join(tmp, f"c{i:03d}.mp3")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.3f}", "-to", f"{b:.3f}", "-i", audio_path,
                            "-ac", "1", "-ar", "16000", "-b:a", "48k", mp3], check=True)
            res = _stt_request(cfg, mp3, lang, prompt)
            segs = parse_json(res) if (res.get("segments") or res.get("words")) else []
            lo = a + (overlap_s / 2 if i > 0 else 0)
            hi = a + chunk_s + overlap_s / 2 if i < len(starts) - 1 else 1e12
            for w in to_words(segs):
                w = {"word": w["word"].strip(), "start": round(w["start"] + a, 3), "end": round(w["end"] + a, 3)}
                if w["word"] and lo <= w["start"] < hi:
                    words.append(w)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return words_to_segments(sorted(words, key=lambda w: w["start"]))


# ----------------------------------------------------------------------------- CLI
def _save(obj, path: str) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=1)


def main(argv=None) -> int:
    import argparse
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Import, create or inspect timed transcripts.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_imp = sub.add_parser("import", help="convert .srt/.vtt/.json/.txt into transcript JSON")
    p_imp.add_argument("file")
    p_imp.add_argument("--out", required=True)
    p_imp.add_argument("--segments", action="store_true", help="write sentence list instead of word list")
    p_stt = sub.add_parser("stt", help="transcribe audio through an OpenAI-compatible STT endpoint")
    p_stt.add_argument("audio")
    p_stt.add_argument("--out", required=True)
    p_stt.add_argument("--lang", default=os.environ.get("RAWCUT_LANG") or None)
    p_stt.add_argument("--prompt", default=None, help="names/terms to spell right, e.g. 'Claude, Gemini'")
    p_stt.add_argument("--segments", action="store_true")
    p_pr = sub.add_parser("providers", help="show which providers are configured (no secrets printed)")
    p_pr.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)

    if a.cmd == "providers":
        info = providers()
        if a.json:
            print(json.dumps(info, indent=2))
        else:
            for group, rows in (("Chat-audio (retake aware)", info["chat_audio"]), ("Speech-to-text (word times)", info["stt"])):
                print(group)
                for r in rows:
                    print(f"  [{'x' if r['ready'] else ' '}] {r['env']:<20} {r['name']} ({r['cost']})")
        return 0
    if a.cmd == "import":
        segs = load_any(a.file)
    else:
        segs = stt_transcribe(a.audio, lang=a.lang, prompt=a.prompt)
    if a.segments:
        _save([{"start": s["start"], "end": s["end"], "text": s["text"]} for s in segs], a.out)
        print(f"{len(segs)} segments -> {a.out}")
    else:
        words = to_words(segs)
        _save(words, a.out)
        print(f"{len(words)} words from {len(segs)} segments -> {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
