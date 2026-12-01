"""
rawcut: turn a raw talking-head video OR raw voiceover audio into a clean, tight cut (no graphics, no grading).

Dual-Mode (Video + Audio-Only):
  python rawcut.py doctor [--force]                                        # machine + API check (cached 30 days)
  python rawcut.py run        <src> <out> [W] [--mode auto|audio|video]    # full pipeline in one go
  python rawcut.py prep       <src> <work_dir> [--mode auto|audio|video]   # video: CFR master.mov | audio: lossless 48kHz WAV (0% video)
  python rawcut.py transcribe <work_dir> [--transcript FILE]               # every attempt, timed (engine below, or your file)
  python rawcut.py takes      <work_dir>                                   # group retakes, pick defaults (contact sheets only in video mode)
  python rawcut.py cut        <work_dir> <out> [--denoise] [--also-mp3]    # tight gaps; frame-locked video OR pure audio cut
  python rawcut.py verify     <work_dir> <out> [--quick]                   # A/V lip-sync (video) or pure audio QA + transcript check

Flags:
  --mode auto|audio|video   auto-detects from input/output extension & streams (default: auto)
  --audio-only / --audio    shorthand for --mode audio (never touches video, even on .mp4 inputs)
  --video                   shorthand for --mode video
  --transcript FILE         skip the engine: use a timed .srt/.vtt/.json/.txt (from the agent's own listening,
                            a subtitle export or any tool). Works with no API key and no GPU.
  --denoise                 in audio mode, cut from denoised clean.wav instead of raw source_audio.wav
  --also-mp3                in audio mode when outputting .wav, also export a companion .mp3

Transcription engines (doctor picks the best one this machine can actually run; RAWCUT_ENGINE forces one):
  local  faster-whisper on an NVIDIA GPU (free, private)                       pip install faster-whisper
  api    chat-audio model that hears retakes (best for Bangla)                 GEMINI_API_KEY (free) or RAWCUT_BASE_URL + RAWCUT_API_KEY
  stt    Whisper-style /audio/transcriptions API with word times               GROQ_API_KEY (free tier), OPENAI_API_KEY,
                                                                               or RAWCUT_STT_BASE_URL + RAWCUT_STT_API_KEY
Keys are read from the environment or a .env in cwd/parent/skill folder. Optional: RAWCUT_MODEL, RAWCUT_STT_MODEL,
RAWCUT_LOCAL_MODEL, RAWCUT_LANG (default bn; use en for English), RAWCUT_PROMPT (names to spell right, stt only).
"""
import base64, difflib, json, os, re, shutil, subprocess, sys, tempfile, time, urllib.parse, urllib.request, wave
from concurrent.futures import ThreadPoolExecutor

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import transcript_io as tio  # noqa: E402  (same folder; stdlib only)

sys.stdout.reconfigure(encoding="utf-8")
FPS = 30
AUDIO_EXTS = {".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg", ".opus", ".wma"}
VIDEO_EXTS = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v"}
AUDIO_XFADE_S = 0.04  # 40 ms smooth triangular audio crossfade for soft joins in audio-only mode

# ---- gap policy (seconds) ---------------------------------------------------------
PAD_IN = 0.05       # air kept before a phrase starts
MIN_SKIP = 0.15       # never cut out less than this much (not worth a join)
MIN_SKIP_SHORT = 0.60 # ...or less than this when it would leave a clip shorter than MIN_CLIP
MIN_CLIP = 0.35       # shortest clip allowed between two joins
SOFT_F = 4            # dissolve length (frames) for joins inside one take region
SOFT_JUMP = 12        # ...only when the head barely moves across the join
SOFT_GAP = 3.0        # ...and the two pieces are < 3 s apart in the source
PAD_OUT = 0.06      # air kept after a phrase ends  -> clear-speech gap between lines <= ~0.3 s
STRONG_DB = 15      # "clear speech" = within 15 dB of the speaker; quieter = breath / tail / room
TAIL_IN = 0.06      # soft onset kept before clear speech
TAIL_OUT = 0.12     # soft word tail kept after clear speech
MAX_INNER = 0.30    # pauses inside a phrase longer than this get compressed
INNER_IN, INNER_OUT = 0.05, 0.08  # compressed inner pause ~0.13 s
BG_DROP_DB = 12     # phrase this much quieter than the speaker = background voice


# ---------------------------------------------------------------- utilities
def ffmpeg_major():
    out = subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True).stdout
    m = re.search(r"ffmpeg version n?(\d+)", out)
    return int(m.group(1)) if m else 7


def ff(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True)


def load_env():
    if os.environ.get("RAWCUT_API_KEY") or os.environ.get("GEMINI_API_KEY"):
        return
    dirs, d = [], os.getcwd()
    for _ in range(2):
        dirs.append(d)
        parent = os.path.dirname(d)
        if parent == d:
            break
        d = parent
    dirs.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    for d in dirs:
        p = os.path.join(d, ".env")
        if os.path.isfile(p):
            with open(p, encoding="utf-8") as fh:
                for line in fh:
                    if "=" in line and not line.lstrip().startswith("#"):
                        k, v = line.strip().split("=", 1)
                        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
            if os.environ.get("RAWCUT_API_KEY") or os.environ.get("GEMINI_API_KEY"):
                return


GOOGLE_OPENAI = "https://generativelanguage.googleapis.com/v1beta/openai"


def api():
    """(base_url, key, tier). Order: explicit RAWCUT_* > free Google AI Studio key."""
    load_env()
    e = os.environ.get
    if e("RAWCUT_API_KEY"):
        return e("RAWCUT_BASE_URL") or GOOGLE_OPENAI, e("RAWCUT_API_KEY"), "configured"
    if e("GEMINI_API_KEY") or e("GOOGLE_API_KEY"):
        return GOOGLE_OPENAI, e("GEMINI_API_KEY") or e("GOOGLE_API_KEY"), "free (Google AI Studio)"
    return None, None, None


def model():
    base, _, tier = api()
    if os.environ.get("RAWCUT_MODEL"):
        return os.environ["RAWCUT_MODEL"]
    return "gemini-flash-latest"


ENGINES = ("local", "api", "stt")


def engine():
    """'local' (faster-whisper on this PC), 'api' (chat-audio model) or 'stt' (Whisper-style API).
    RAWCUT_ENGINE overrides; else the doctor's choice."""
    if os.environ.get("RAWCUT_ENGINE") in ENGINES:
        return os.environ["RAWCUT_ENGINE"]
    return (jload(DOCTOR).get("engine") or "api") if os.path.exists(DOCTOR) else "api"


def lang():
    """Speech language hint. Default Bangla (bn); set RAWCUT_LANG=en (or any ISO code) for others."""
    return os.environ.get("RAWCUT_LANG", "bn") or None


def _validate_api_url(url):
    parsed = urllib.parse.urlparse(url)
    host = (parsed.hostname or "").lower()
    if parsed.scheme == "https" and host:
        return url
    if parsed.scheme == "http" and host in ("localhost", "127.0.0.1", "::1"):
        return url
    raise ValueError("API base URL must use https:// (or http://localhost for local servers).")


def gemini(body, timeout=100):
    base, key, _ = api()
    if not base or not key:
        raise RuntimeError("No transcription API key configured. Set GEMINI_API_KEY or RAWCUT_API_KEY.")
    url = _validate_api_url(base.rstrip("/") + "/chat/completions")
    req = urllib.request.Request(url, json.dumps(body).encode("utf-8"), {
        "Authorization": "Bearer " + key,
        "Content-Type": "application/json",
        "User-Agent": "agent-video-editor-rawcut/1.0",
    })
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read().decode("utf8")
    try:
        return json.loads(raw)["choices"][0]["message"]["content"]
    except ValueError:  # SSE fallback
        out = ""
        for line in raw.splitlines():
            if line.startswith("data:") and "[DONE]" not in line:
                try:
                    out += json.loads(line[5:])["choices"][0]["delta"].get("content") or ""
                except (ValueError, KeyError, IndexError):
                    pass
        return out


def read_wav(path):
    with wave.open(path) as w:
        sr = w.getframerate()
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    return x, sr


def loudness(work, thr=None):
    """10 ms dB envelope + a voiced mask well above room noise."""
    x, sr = read_wav(os.path.join(work, "a16.wav"))
    hop = sr // 100
    n = len(x) // hop
    db = 20 * np.log10(np.sqrt(np.mean(x[: n * hop].reshape(n, hop) ** 2, axis=1)) + 1e-12)
    floor, speech = np.percentile(db, 15), np.percentile(db, 92)
    # must be near the SPEAKER's level: TV / room voices at -45..-60 dB are not speech
    voiced = db > (thr if thr is not None else max(floor + 0.35 * (speech - floor), speech - 24))
    return db, voiced


def runs_of(mask, min_len=4):
    out, st = [], None
    for i, v in enumerate(mask):
        if v and st is None:
            st = i
        if not v and st is not None:
            out.append([st, i]); st = None
    if st is not None:
        out.append([st, len(mask)])
    joined = []
    for r in out:  # bridge 60 ms gaps (consonants)
        if joined and r[0] - joined[-1][1] < 6:
            joined[-1][1] = r[1]
        else:
            joined.append(r)
    return [(a / 100, b / 100) for a, b in joined if b - a >= min_len]


def norm(t):
    t = re.sub(r"[^\w\s]", " ", t.lower())
    return re.sub(r"\s+", " ", t).strip()


def jload(p):
    with open(p, encoding="utf-8-sig") as f:
        return json.load(f)


def jsave(o, p):
    with open(p, "w", encoding="utf8") as f:
        json.dump(o, f, ensure_ascii=False, indent=1)


def has_video_stream(path):
    try:
        out = subprocess.check_output(
            ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=codec_type",
             "-of", "csv=p=0", path]
        ).decode().strip()
        return bool(out)
    except Exception:
        return False


def resolve_mode(src, out=None, mode="auto"):
    """Resolve 'audio' vs 'video' mode cleanly.
    - Explicit --mode audio / video always wins.
    - Auto checks output extension first (if .wav/.mp3 -> audio), then input extension, then ffprobe streams.
    """
    m = (mode or "auto").lower().strip()
    if m in ("audio", "audio-only", "voice"):
        return "audio"
    if m == "video":
        if not has_video_stream(src):
            raise RuntimeError(f"Requested video mode, but input has no video stream: {src}")
        return "video"
    if out and os.path.splitext(out)[1].lower() in AUDIO_EXTS:
        return "audio"
    if os.path.splitext(src)[1].lower() in AUDIO_EXTS:
        return "audio"
    return "video" if has_video_stream(src) else "audio"


def is_audio_only(work):
    mp = os.path.join(work, "meta.json")
    if os.path.exists(mp):
        meta = jload(mp)
        if meta.get("mode") == "audio" or meta.get("audio_only"):
            return True
    return not os.path.exists(os.path.join(work, "master.mov")) and os.path.exists(os.path.join(work, "source_audio.wav"))


# ---------------------------------------------------------------- 1. prep
def prep(src, work, mode="auto", out=None):
    os.makedirs(work, exist_ok=True)
    actual_mode = resolve_mode(src, out, mode)
    if actual_mode == "audio":
        # Audio-only mode: NEVER decode or encode video. Fast lossless 48kHz stereo PCM master.
        src_wav = os.path.join(work, "source_audio.wav")
        ff("-i", src, "-vn", "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2", src_wav)
        ff("-i", src_wav, "-ac", "1", "-ar", "16000", os.path.join(work, "a16.wav"))
        ff("-i", src_wav, "-af", "highpass=f=80,afftdn=nf=-25", "-ac", "1", "-ar", "48000",
           os.path.join(work, "clean.wav"))
        dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                             "-of", "csv=p=0", src_wav]).decode())
        jsave({"src": os.path.abspath(src), "duration": dur, "fps": FPS,
               "mode": "audio", "audio_only": True}, os.path.join(work, "meta.json"))
        print(f"source_audio.wav {dur:.2f}s (audio-only mode, 48kHz stereo PCM, video skipped)")
        return

    master = os.path.join(work, "master.mov")
    # constant 30 fps master: every later cut is on an exact frame for BOTH audio and video
    ff("-i", src, "-vf", f"fps={FPS}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "14",
       "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "1", master)
    ff("-i", master, "-vn", "-ac", "1", "-ar", "16000", os.path.join(work, "a16.wav"))
    ff("-i", master, "-vn", "-af", "highpass=f=80,afftdn=nf=-25", "-ac", "1", "-ar", "48000",
       os.path.join(work, "clean.wav"))
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                         "-of", "csv=p=0", master]).decode())
    jsave({"src": os.path.abspath(src), "duration": dur, "fps": FPS,
           "mode": "video", "audio_only": False}, os.path.join(work, "meta.json"))
    print(f"master.mov {dur:.2f}s @ {FPS} fps (video mode)")


# ---------------------------------------------------------------- 2. transcribe
PROMPT = (
    "Raw, unedited recording of one person speaking (mostly Bangla) for a short video. The speaker "
    "makes retakes: starts a sentence, stops, says it again. Other voices (TV, phone, people nearby) may "
    "be audible in the background. Transcribe EVERY attempt by the main speaker separately, including "
    "false starts and repeats, in order. Return ONLY a JSON array of "
    '{"start": s, "end": s, "text": "...", "complete": true|false, "voice": "main"|"background"} '
    "with times in seconds from the start of THIS audio (precise to 0.1 s). Split at every pause > 0.4 s. "
    "complete=false if the attempt is cut off, stumbles, or is abandoned. Bengali script; keep English/"
    "technical words in English letters. Never merge attempts, fix grammar, or invent words."
)


def ask_window(clean, a, b, tmp):
    mp3 = os.path.join(tmp, f"w{a:.1f}.mp3")
    ff("-ss", f"{a:.2f}", "-to", f"{b:.2f}", "-i", clean, "-ac", "1", "-b:a", "64k", mp3)
    body = {"model": model(), "temperature": 0, "stream": False, "messages": [{"role": "user", "content": [
        {"type": "text", "text": PROMPT},
        {"type": "input_audio", "input_audio": {"data": base64.b64encode(open(mp3, "rb").read()).decode(),
                                                "format": "mp3"}}]}]}
    for attempt in range(3):
        try:
            s = gemini(body)
            s = s[s.find("["): s.rfind("]") + 1] if "[" in s else "[]"
            items = json.loads(s)
            return [{"start": a + float(p["start"]), "end": a + float(p["end"]), "text": p["text"].strip(),
                     "complete": bool(p.get("complete", True)), "voice": p.get("voice", "main")}
                    for p in items if str(p.get("text", "")).strip()]
        except Exception as e:  # timeouts (Cloudflare 524), bad JSON
            err = e
            time.sleep(3)
    if b - a > 12:  # split the window and try smaller halves
        m = (a + b) / 2
        return ask_window(clean, a, m + 1, tmp) + ask_window(clean, m - 1, b, tmp)
    print(f"  !! window {a:.0f}-{b:.0f} failed: {err}")
    return []


LOCAL_GPU_MODEL = "large-v3"                                  # best multilingual (Bangla) quality
LOCAL_CPU_MODEL = "mobiuslabsgmbh/faster-whisper-large-v3-turbo"  # faster, weaker


def local_model_name(gpu):
    return os.environ.get("RAWCUT_LOCAL_MODEL") or (LOCAL_GPU_MODEL if gpu else LOCAL_CPU_MODEL)


def cuda_ok():
    try:
        import ctranslate2
        return ctranslate2.get_cuda_device_count() > 0
    except Exception:
        return False


def transcribe_local(work):
    """faster-whisper on this PC: word timestamps -> attempts split at pauses > 0.4 s."""
    from faster_whisper import WhisperModel
    gpu = cuda_ok()
    m = WhisperModel(local_model_name(gpu), device="cuda" if gpu else "cpu",
                     compute_type="float16" if gpu else "int8", cpu_threads=os.cpu_count() or 4)
    x, sr = read_wav(os.path.join(work, "a16.wav"))  # numpy in: avoids PyAV version clashes
    segs, _ = m.transcribe(x, language=lang(), word_timestamps=True,
                           condition_on_previous_text=False, vad_filter=False, beam_size=5)
    words = [w for sg in segs for w in (sg.words or [])]
    out, cur = [], []
    for w in words:
        if cur and w.start - cur[-1].end > 0.4:
            out.append(cur); cur = []
        cur.append(w)
    if cur:
        out.append(cur)
    return [{"start": c[0].start, "end": c[-1].end, "text": "".join(w.word for w in c).strip(),
             "complete": True, "voice": "main"} for c in out]


def _attempts(segs):
    """Normalized transcript segments -> rawcut attempts (one per phrase)."""
    return [{"start": float(s["start"]), "end": float(s["end"]), "text": s["text"].strip(),
             "complete": bool(s.get("complete", True)), "voice": s.get("voice", "main")}
            for s in segs if s.get("text", "").strip()]


def transcribe(work, source_file=None):
    """Timed attempts -> phrases.json. source_file = an existing .srt/.vtt/.json/.txt transcript
    (from the agent's own listening, a subtitle export or any tool) instead of running an engine."""
    meta = jload(os.path.join(work, "meta.json"))
    dur, clean = meta["duration"], os.path.join(work, "clean.wav")
    STEP, OV = 20.0, 4.0
    wins = [(s, min(dur, s + STEP + OV)) for s in np.arange(0, dur, STEP)]
    tmp = tempfile.mkdtemp()
    cache = os.path.join(work, "windows"); os.makedirs(cache, exist_ok=True)

    def run(w):
        f = os.path.join(cache, f"{w[0]:07.2f}.json")
        if os.path.exists(f):
            return jload(f)
        t0 = time.time()
        res = ask_window(clean, w[0], w[1], tmp)
        jsave(res, f)
        print(f"  window {w[0]:6.1f}-{w[1]:6.1f}: {len(res)} phrases, {time.time() - t0:.0f}s", flush=True)
        return res

    eng = "file" if source_file else engine()
    label = {"local": "local", "file": f"file:{os.path.basename(source_file or '')}",
             "stt": f"stt:{(tio.stt_config() or ('', '', 'none', ''))[2]}"}.get(eng, model())
    try:
        if eng == "file":
            results = [_attempts(tio.load_any(source_file))]
            wins = [(0.0, dur)]
        elif eng == "local":
            results = [transcribe_local(work)]
            wins = [(0.0, dur)]
        elif eng == "stt":
            results = [_attempts(tio.stt_transcribe(clean, lang=lang(), prompt=os.environ.get("RAWCUT_PROMPT")))]
            wins = [(0.0, dur)]
        else:
            with ThreadPoolExecutor(min(16, len(wins))) as ex:
                results = list(ex.map(run, wins))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    # merge windows: every phrase from every window competes; where two overlap, keep the copy
    # heard furthest from its window's edges (edges cut words off and shift timestamps)
    cands = []
    for i, ((a, b), res) in enumerate(zip(wins, results)):
        ea = -1e9 if i == 0 else a
        eb = 1e9 if i == len(wins) - 1 else b
        for p in res:
            p["_m"] = min(p["start"] - ea, eb - p["end"])
            cands.append(p)
    cands.sort(key=lambda p: -p["_m"])
    chosen = []
    for p in cands:
        clash = False
        for q in chosen:
            ov = min(p["end"], q["end"]) - max(p["start"], q["start"])
            if ov > 0.4 * min(p["end"] - p["start"], q["end"] - q["start"]):
                clash = True; break
        if not clash:
            chosen.append(p)
    phrases = sorted(chosen, key=lambda p: p["start"])
    for p, q in zip(phrases, phrases[1:]):  # small leftover overlap: split at the later start
        if q["start"] < p["end"]:
            p["end"] = q["start"]
    for p in phrases:
        p.pop("_m", None)
    db, voiced = loudness(work)
    for i, p in enumerate(phrases):
        seg = db[int(p["start"] * 100): max(int(p["end"] * 100), int(p["start"] * 100) + 1)]
        p["id"] = i
        p["db"] = round(float(np.percentile(seg, 90)), 1)
    speaker = float(np.median([p["db"] for p in phrases if p["voice"] == "main"] or [-25]))
    for p in phrases:
        p["background"] = p["voice"] == "background" or p["db"] < speaker - BG_DROP_DB
    jsave(phrases, os.path.join(work, "phrases.json"))
    print(f"speaker level {speaker:.1f} dB")
    # quality guard: clear speech the transcript does not cover = the model missed lines
    clear = db > np.percentile(db, 92) - STRONG_DB
    cov = np.zeros(len(db), bool)
    for p in phrases:
        cov[max(0, int(p["start"] * 100) - 30):int(p["end"] * 100) + 30] = True
    miss = float((clear & ~cov).sum() / max(1, clear.sum()))
    failed = sum(1 for r in results if not r)
    jsave({"uncovered_speech": round(miss, 3), "failed_windows": failed, "model": label},
          os.path.join(work, "transcribe_quality.json"))
    print(f"transcript covers {100 * (1 - miss):.0f}% of clear speech, {failed} empty windows")
    if miss > 0.12 or failed:
        print("!! TRANSCRIPT WEAK: the transcript misses clear speech. Cutting now would drop lines. Tell the "
              "user: use a stronger engine / check API key & quota (rawcut.py doctor --force) or give a better "
              "transcript file, then delete W/windows + W/phrases.json and re-run transcribe.")
    for p in phrases:
        tag = "BG " if p["background"] else ("   " if p["complete"] else "~  ")
        print(f"[{p['id']:03d}] {tag}{p['start']:7.2f}-{p['end']:7.2f} {p['db']:6.1f}dB  {p['text']}")


# ---------------------------------------------------------------- 3. takes
def similar(a, b):
    """How much attempt a looks like (the start of) attempt b."""
    a, b = norm(a), norm(b)
    if not a or not b:
        return 0.0
    full = difflib.SequenceMatcher(None, a, b).ratio()
    head = difflib.SequenceMatcher(None, a, b[: len(a) + 4]).ratio()
    return max(full, head if len(a) >= 6 else 0)


def thumb(master, t, path, w=200):
    ff("-ss", f"{max(0, t):.3f}", "-i", master, "-frames:v", "1", "-vf", f"scale={w}:-2", path)


def takes(work):
    audio_only = is_audio_only(work)
    phrases = [p for p in jload(os.path.join(work, "phrases.json")) if not p["background"]]
    master = os.path.join(work, "master.mov")
    # group: an attempt joins a later one if it is (the start of) the same sentence, within 30 s
    gid, groups = {}, []
    for i, p in enumerate(phrases):
        if p["id"] in gid:
            continue
        g = [p]
        for q in phrases[i + 1:]:
            if q["start"] - g[-1]["end"] > 30:
                break
            if q["id"] not in gid and any(similar(x["text"], q["text"]) >= 0.72 for x in g):
                g.append(q)
        for x in g:
            gid[x["id"]] = len(groups)
        groups.append(g)
    groups.sort(key=lambda g: g[-1]["start"])
    # default pick: the LAST complete take that is as long as the fullest attempt
    out, keep = [], []
    if not audio_only:
        from PIL import Image, ImageDraw
        tdir = os.path.join(work, "thumbs"); os.makedirs(tdir, exist_ok=True)
    prev_end_img = None
    for gi, g in enumerate(groups):
        longest = max(len(norm(x["text"])) for x in g)
        full = [x for x in g if x["complete"] and len(norm(x["text"])) >= 0.88 * longest] or \
               [x for x in g if len(norm(x["text"])) >= 0.88 * longest]
        pick = full[-1]
        if len(g) == 1 and not pick["complete"] and len(norm(pick["text"]).split()) <= 2:
            print(f"   drop scrap {pick['id']:03d} '{pick['text']}'")
            continue  # a lone 'আর' / 'so' before a retake
        sheet_path = None
        if audio_only:
            for x in g:
                x["move"], x["join"] = 0.0, 0.0
        else:
            rows = []
            for x in g:
                a, b = x["start"] + 0.12, x["end"] - 0.12
                paths = []
                for k, t in enumerate([a, (a + b) / 2, b]):
                    pth = os.path.join(tdir, f"g{gi:02d}_{x['id']:03d}_{k}.jpg")
                    thumb(master, t, pth); paths.append(pth)
                ims = [Image.open(p_) for p_ in paths]
                # visual metrics: movement inside the take, and how well its first frame
                # matches the previous kept shot's last frame (smaller = smoother jump cut)
                g0, g2 = [np.asarray(im.convert("L").resize((50, 89)), np.float32) for im in (ims[0], ims[2])]
                move = float(np.abs(g0 - g2).mean())
                join = float(np.abs(prev_end_img - g0).mean()) if prev_end_img is not None else 0.0
                x["move"], x["join"] = round(move, 1), round(join, 1)
                rows.append((x, ims))
            prev_end_img = np.asarray(Image.open(os.path.join(tdir, f"g{gi:02d}_{pick['id']:03d}_2.jpg"))
                                      .convert("L").resize((50, 89)), np.float32)
            # contact sheet: one row per take (start | middle | end)
            w, h = rows[0][1][0].size
            sheet = Image.new("RGB", (w * 3 + 10, (h + 34) * len(rows)), "white")
            d = ImageDraw.Draw(sheet)
            for r, (x, ims) in enumerate(rows):
                for k, im in enumerate(ims):
                    sheet.paste(im, (k * (w + 5), r * (h + 34) + 30))
                mark = "  <== default" if x is pick else ""
                d.text((4, r * (h + 34) + 8), f"take {x['id']}  {x['end'] - x['start']:.1f}s  move {x['move']}"
                       f"  join {x['join']}{mark}", fill=(200, 40, 0) if x is pick else (0, 0, 0))
            sheet_path = os.path.join(tdir, f"group_{gi:02d}.jpg")
            sheet.save(sheet_path, quality=85)
        keep.append(pick["id"])
        out.append({"group": gi, "pick": pick["id"], "sheet": sheet_path, "takes": [
            {k: x[k] for k in ("id", "start", "end", "text", "complete", "db", "move", "join")} for x in g]})
    jsave(out, os.path.join(work, "takes.json"))
    jsave(sorted(keep, key=lambda i: next(p["start"] for p in phrases if p["id"] == i)),
          os.path.join(work, "keep.json"))
    for gr in out:
        hdr = f"({gr['sheet']})" if gr["sheet"] else "(audio-only)"
        print(f"-- group {gr['group']:02d}  {hdr}")
        for x in gr["takes"]:
            star = "*" if x["id"] == gr["pick"] else " "
            flag = "" if x["complete"] else " [incomplete]"
            if audio_only:
                print(f"  {star} {x['id']:03d} {x['start']:7.2f}-{x['end']:7.2f} {x['db']:5.1f}dB{flag}  {x['text']}")
            else:
                print(f"  {star} {x['id']:03d} {x['start']:7.2f}-{x['end']:7.2f} move {x['move']:5.1f} "
                      f"join {x['join']:5.1f}{flag}  {x['text']}")
    print("keep.json:", keep)


# ---------------------------------------------------------------- 4. cut
def plan(work):
    phrases = {p["id"]: p for p in jload(os.path.join(work, "phrases.json"))}
    keep = jload(os.path.join(work, "keep.json"))
    db, voiced = loudness(work)
    runs = runs_of(voiced)
    kept_ids = set(keep)
    # voice that belongs to phrases we are NOT keeping: pads must never reach into it
    others = [(p["start"], p["end"]) for p in phrases.values() if p["id"] not in kept_ids]
    order = [p for p in sorted(phrases.values(), key=lambda p: p["start"]) if not p.get("background")]
    pos = {p["id"]: i for i, p in enumerate(order)}

    def dip(t, back, fwd):
        """quietest 10 ms point near t: where one attempt ends and the next begins"""
        i0, i1 = max(0, int((t - back) * 100)), min(len(db), int((t + fwd) * 100))
        return (i0 + int(np.argmin(db[i0:i1]))) / 100 if i1 > i0 else t

    sp = np.percentile(db, 92)
    strong = runs_of(db > sp - STRONG_DB)

    def grow(t, d, most):
        """extend t outward through still-voiced (weak) sound, at most `most` seconds"""
        i, n = int(round(t * 100)), int(most * 100)
        for _ in range(n):
            j = i + d
            if not (0 <= j < len(voiced)) or not voiced[j]:
                break
            i = j
        return i / 100

    def settle(t, d, lim):
        """move a cut point outward (d=-1 earlier, +1 later) until it is in silence; never past lim.
        If the neighbour attempt is glued on (no silence before lim), cut at the quietest point."""
        i = int(round(t * 100))
        for _ in range(40):  # up to 0.4 s
            if 0 <= i < len(voiced) and not voiced[i] and not voiced[max(0, i - 1)] and not voiced[min(len(voiced) - 1, i + 1)]:
                return i / 100
            j = i + d
            if (j / 100 < lim) if d < 0 else (j / 100 > lim):
                break
            i = j
        a0, a1 = sorted((t, (min(max(lim, t - 0.4), t) if d < 0 else max(min(lim, t + 0.4), t))))
        i0 = max(0, min(len(db) - 1, int(a0 * 100)))
        i1 = max(i0 + 1, min(len(db), int(a1 * 100)))
        return (i0 + int(np.argmin(db[i0:i1]))) / 100

    spans = []
    for k, pid in enumerate(keep):
        p = phrases[pid]
        i = pos[pid]
        prev = order[i - 1] if i > 0 else None
        nxt = order[i + 1] if i + 1 < len(order) else None
        # hard limits: never reach into a neighbouring attempt we are not keeping right next to this one
        lim_lo = -1e9 if prev is None or (k > 0 and keep[k - 1] == prev["id"]) else dip(prev["end"], 0.15, 0.3)
        lim_hi = 1e9 if nxt is None or (k + 1 < len(keep) and keep[k + 1] == nxt["id"]) else dip(nxt["start"], 0.3, 0.15)
        # transcript times can be ~0.5 s off: take the voiced runs that overlap the phrase
        r = [x for x in strong if x[1] > p["start"] - 0.15 and x[0] < p["end"] + 0.15]
        r = [(max(x0, lim_lo), min(x1, lim_hi)) for x0, x1 in r if min(x1, lim_hi) - max(x0, lim_lo) > 0.04]
        r = [x for x in r if not any(o[0] <= (x[0] + x[1]) / 2 <= o[1] for o in others)] or             [(max(p["start"], lim_lo), min(p["end"], lim_hi))]
        # compress long pauses inside the phrase, keep short natural ones
        parts = [list(r[0])]
        for x in r[1:]:
            if x[0] - parts[-1][1] > MAX_INNER:
                parts.append(list(x))
            else:
                parts[-1][1] = x[1]
        # a tiny isolated blip at the very start/end (breath, click) is not speech
        while len(parts) > 1 and parts[0][1] - parts[0][0] < 0.15:
            parts.pop(0)
        while len(parts) > 1 and parts[-1][1] - parts[-1][0] < 0.15:
            parts.pop()
        for j, (a, b) in enumerate(parts):
            # pauses are judged on CLEAR speech (strong mask); breaths and faint tails count as pause.
            # Give each part back its own soft onset/tail, but only a little, so no syllable is lost.
            a, b = grow(a, -1, TAIL_IN), grow(b, +1, TAIL_OUT)
            pin = PAD_IN if j == 0 else INNER_IN
            pout = PAD_OUT if j == len(parts) - 1 else INNER_OUT
            lo, hi = max(a - pin, lim_lo), min(b + pout, lim_hi)
            # guard: a boundary must sit in silence, never inside a word (no clipped heads/tails)
            lo, hi = settle(lo, -1, lim_lo), settle(hi, +1, lim_hi)
            # frame-align: audio and video get the identical start/end -> no drift, ever
            fa, fb = int(np.floor(lo * FPS)), int(np.ceil(hi * FPS))
            # rounding to a frame must never step over a retake limit (would leak its first syllable)
            fa, fb = max(fa, int(np.ceil(lim_lo * FPS))), min(fb, int(np.floor(lim_hi * FPS)))
            spans.append([fa, fb, pid])
    merged = []
    for fa, fb, pid in spans:
        if merged and fa <= merged[-1][1]:  # touching/overlapping in source -> one span
            merged[-1][1] = max(merged[-1][1], fb)
            if pid not in merged[-1][2]: merged[-1][2].append(pid)
        else:
            merged.append([fa, fb, [pid]])
    # no pointless jump cuts: a cut that removes only a little silence makes the face jump/freeze
    # for nothing, and a sub-second clip between two cuts looks like a stutter. Keep the pause instead.
    out = []
    for sp in merged:
        if out:
            skip = (sp[0] - out[-1][1]) / FPS
            short = min(sp[1] - sp[0], out[-1][1] - out[-1][0]) / FPS < MIN_CLIP
            g0, g1 = out[-1][1] / FPS, sp[0] / FPS
            # only silence may be kept: never pull a dropped attempt / background voice back in
            clean_gap = not any(o[0] < g1 and o[1] > g0 for o in others) and not voiced[int(g0 * 100) + 2:int(g1 * 100) - 2].any()
            if clean_gap and (skip < MIN_SKIP or (short and skip < MIN_SKIP_SHORT)):
                out[-1][1] = sp[1]
                out[-1][2] += [p for p in sp[2] if p not in out[-1][2]]
                continue
        out.append(sp)
    return out


def _audio_encode_args(out_path):
    ext = os.path.splitext(out_path)[1].lower()
    if ext == ".mp3":
        return ["-c:a", "libmp3lame", "-b:a", "192k", "-ar", "48000", "-ac", "2"]
    if ext in (".m4a", ".aac"):
        return ["-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]
    if ext == ".flac":
        return ["-c:a", "flac", "-ar", "48000", "-ac", "2"]
    # Default lossless 48 kHz stereo 16-bit PCM WAV (ideal for Remotion & downstream editing)
    return ["-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2"]


def cut_audio(work, out, denoise=False, also_mp3=False):
    spans = plan(work)
    if not spans:
        raise RuntimeError("No speech spans to cut (check keep.json / phrases.json).")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    src_wav = os.path.join(work, "clean.wav" if denoise else "source_audio.wav")
    if not os.path.exists(src_wav):
        src_wav = os.path.join(work, "clean.wav")
    db, _ = loudness(work)
    quiet = db < np.percentile(db, 92) - STRONG_DB - 6

    def silent_s(t0, t1):
        i0, i1 = max(0, int(t0 * 100)), min(len(quiet), int(np.ceil(t1 * 100)))
        return bool(quiet[i0:i1].all()) if i1 > i0 else True

    spans = [list(x) for x in spans]
    xf = AUDIO_XFADE_S
    soft = [False]
    for k in range(1, len(spans)):
        prev_end = spans[k - 1][1] / FPS
        curr_start = spans[k][0] / FPS
        gap = curr_start - prev_end
        can_xf = (
            gap < SOFT_GAP
            and (spans[k - 1][1] - spans[k - 1][0]) / FPS > xf * 3
            and (spans[k][1] - spans[k][0]) / FPS > xf * 3
            and silent_s(prev_end - xf, prev_end)
            and silent_s(curr_start, curr_start + xf)
        )
        soft.append(can_xf)

    fc, groups, edl, t = [], [], [], 0.0
    for i, (fa, fb, pids) in enumerate(spans):
        a, b = fa / FPS, fb / FPS
        d = max(0.02, b - a)
        fade = min(0.008, d / 4)
        fc.append(
            f"[0:a]atrim=start={a:.6f}:end={b:.6f},asetpts=PTS-STARTPTS,"
            f"afade=t=in:d={fade:.6f},afade=t=out:st={max(0.0, d - fade):.6f}:d={fade:.6f}[a{i}]"
        )
        if soft[i]:
            g = groups[-1]
            n = f"x{i}"
            fc.append(f"[{g['a']}][a{i}]acrossfade=d={xf:.6f}:c1=tri:c2=tri[a{n}]")
            g.update(a=f"a{n}", d=g["d"] + d - xf)
            t -= xf
        else:
            groups.append({"a": f"a{i}", "d": d})
        edl.append({"out_start": round(t, 4), "out_end": round(t + d, 4), "src_start": round(a, 4),
                    "src_end": round(b, 4), "phrases": pids, "jump": None,
                    "join": None if i == 0 else ("crossfade" if soft[i] else "cut")})
        t += d

    if len(groups) == 1:
        fc.append(f"[{groups[0]['a']}]anull[a]")
    else:
        fc.append("".join(f"[{g['a']}]" for g in groups) + f"concat=n={len(groups)}:v=0:a=1[a]")
    script = os.path.join(work, "cut_filter_audio.txt")
    open(script, "w", encoding="utf8").write(";\n".join(fc))
    fopt = ["-/filter_complex", script] if ffmpeg_major() >= 7 else ["-filter_complex_script", script]
    ff("-i", src_wav, *fopt, "-map", "[a]", *_audio_encode_args(out), out)
    if also_mp3 and os.path.splitext(out)[1].lower() != ".mp3":
        mp3_out = os.path.splitext(out)[0] + ".mp3"
        ff("-i", out, "-c:a", "libmp3lame", "-b:a", "192k", "-ar", "48000", "-ac", "2", mp3_out)
        print(f"companion mp3 -> {mp3_out}")
    print(f"audio-only cut: {sum(soft)} crossfades, {len(groups) - 1} clean cuts (source: {os.path.basename(src_wav)})")
    jsave(edl, os.path.join(work, "edl.json"))
    print(f"{len(spans)} spans, {t:.2f}s -> {out}")


def cut(work, out, denoise=False, also_mp3=False):
    if is_audio_only(work):
        cut_audio(work, out, denoise=denoise, also_mp3=also_mp3)
        return
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    spans = plan(work)
    master = os.path.join(work, "master.mov")
    # jump score of every join, measured on the source before encoding
    jumps = [None] + [round(float(np.abs(_gray(master, spans[k - 1][1] / FPS - 1 / FPS)
                                          - _gray(master, spans[k][0] / FPS)).mean()), 1)
                      for k in range(1, len(spans))]
    # soft join = same take region + small head move -> short dissolve ("morph cut") instead of a hard
    # jump. The pause stays tight AND the face doesn't jump/freeze. Each side gets SOFT_F/2 extra frames
    # of its own silence so the overlap doesn't eat the gap.
    soft = [False] + [jumps[k] < SOFT_JUMP and (spans[k][0] - spans[k - 1][1]) / FPS < SOFT_GAP
                      and spans[k][0] - spans[k - 1][1] >= SOFT_F for k in range(1, len(spans))]
    spans = [list(x) for x in spans]
    db, _ = loudness(work)
    quiet = db < np.percentile(db, 92) - STRONG_DB - 6

    def silent(f0, f1):  # frames f0..f1 of the source are pure pause (safe to show)
        return bool(quiet[int(f0 / FPS * 100):int(np.ceil(f1 / FPS * 100))].all())

    for k in range(1, len(spans)):
        if soft[k]:
            e = SOFT_F // 2
            if silent(spans[k - 1][1], spans[k - 1][1] + e):  # never extend into a dropped retake
                spans[k - 1][1] += e
            if silent(spans[k][0] - e, spans[k][0]):
                spans[k][0] -= e
            # the overlap must be silence on both sides, else the fade would eat a word -> hard cut
            if not (silent(spans[k - 1][1] - SOFT_F, spans[k - 1][1]) and silent(spans[k][0], spans[k][0] + SOFT_F)):
                soft[k] = False
    fc, groups, edl, t = [], [], [], 0.0
    F = SOFT_F / FPS
    for i, (fa, fb, pids) in enumerate(spans):
        a, b = fa / FPS, fb / FPS
        d = b - a
        # TIME-based trim on both streams: phone files often start video later than audio
        # (e.g. video start_time 0.30 s). trim=start_frame counts from the first video frame and
        # would shift picture vs sound by that offset (lips 9 frames early). Half-frame guard for rounding.
        h = 0.5 / FPS
        fc.append(f"[0:v]trim=start={a - h:.6f}:end={b - h:.6f},setpts=PTS-STARTPTS[v{i}]")
        fc.append(f"[0:a]atrim=start={a:.6f}:end={b:.6f},asetpts=PTS-STARTPTS,"
                  f"afade=t=in:d=0.008,afade=t=out:st={d - 0.008:.6f}:d=0.008[a{i}]")
        if soft[i]:
            g = groups[-1]  # chain onto the running group with an overlap of F
            n = f"x{i}"
            fc.append(f"[{g['v']}][v{i}]xfade=transition=fade:duration={F:.6f}:offset={g['d'] - F:.6f}[v{n}]")
            fc.append(f"[{g['a']}][a{i}]acrossfade=d={F:.6f}:c1=tri:c2=tri[a{n}]")
            g.update(v=f"v{n}", a=f"a{n}", d=g["d"] + d - F)
            t -= F
        else:
            groups.append({"v": f"v{i}", "a": f"a{i}", "d": d})
        edl.append({"out_start": round(t, 4), "out_end": round(t + d, 4), "src_start": round(a, 4),
                    "src_end": round(b, 4), "phrases": pids, "jump": jumps[i],
                    "join": None if i == 0 else ("dissolve" if soft[i] else "cut")})
        t += d
    fc.append("".join(f"[{g['v']}][{g['a']}]" for g in groups) + f"concat=n={len(groups)}:v=1:a=1[v][a]")
    script = os.path.join(work, "cut_filter.txt")
    with open(script, "w", encoding="utf-8") as fh:
        fh.write(";\n".join(fc))
    fopt = ["-/filter_complex", script] if ffmpeg_major() >= 7 else ["-filter_complex_script", script]
    ff("-i", master, *fopt, "-map", "[v]", "-map", "[a]",
       "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS),
       "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", out)
    big = [f'{e["out_start"]:.2f}s' for e in edl[1:] if e["join"] == "cut" and e["jump"] > 14]
    print(f"{sum(soft)} dissolve joins, {len(groups) - 1} hard cuts; big head/position jumps at:", ", ".join(big) or "none")
    jsave(edl, os.path.join(work, "edl.json"))
    print(f"{len(spans)} spans, {t:.2f}s -> {out}")


def _gray(path, t):
    raw = subprocess.check_output(["ffmpeg", "-nostdin", "-v", "error", "-ss", f"{max(0, t):.3f}", "-i", path,
                                   "-frames:v", "1", "-vf", "scale=72:128,format=gray", "-f", "rawvideo", "-"])
    return np.frombuffer(raw, np.uint8).astype(float)


def sync_check(work, out):
    """frame-match output vs master at a few points: returns offsets in frames (must all be 0)"""
    edl = jload(os.path.join(work, "edl.json"))
    master, res = os.path.join(work, "master.mov"), []
    for e in edl[:: max(1, len(edl) // 4)]:
        mid = (e["out_end"] - e["out_start"]) / 2
        o = _gray(out, e["out_start"] + mid)
        errs = [np.abs(o - _gray(master, e["src_start"] + mid + k / FPS)).mean() for k in range(-10, 11)]
        res.append(int(np.argmin(errs)) - 10)
    return res


# ---------------------------------------------------------------- 5. verify
def verify(work, out, quick=False):
    audio_only = is_audio_only(work)
    q = lambda e: subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", e, "-show_entries",
                                           "stream=duration", "-of", "csv=p=0", out]).decode().strip()
    edl = jload(os.path.join(work, "edl.json"))
    if audio_only:
        ad_str = q("a:0")
        ad = float(ad_str) if ad_str and ad_str != "N/A" else float(
            subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                     "-of", "csv=p=0", out]).decode().strip()
        )
        edl_dur = edl[-1]["out_end"] if edl else 0.0
        print(f"audio {ad:.3f}s  edl {edl_dur:.3f}s  diff {abs(ad - edl_dur) * 1000:.0f} ms (audio-only mode)")
        out_dur = ad
    else:
        vd, ad = float(q("v:0")), float(q("a:0"))
        print(f"video {vd:.3f}s  audio {ad:.3f}s  diff {abs(vd - ad) * 1000:.0f} ms")
        off = sync_check(work, out)
        print("lip-sync (picture offset in frames, must be 0):", off, "OK" if not any(off) else "<-- BROKEN")
        out_dur = vd
    vw = os.path.join(work, "verify")
    os.makedirs(vw, exist_ok=True)
    ff("-i", out, "-vn", "-ac", "1", "-ar", "16000", os.path.join(vw, "a16.wav"))
    ff("-i", out, "-vn", "-ac", "1", "-ar", "48000", os.path.join(vw, "clean.wav"))
    sdb, _ = loudness(work)  # judge silence with the SOURCE threshold, not the output's own
    f_, sp_ = np.percentile(sdb, 15), np.percentile(sdb, 92)
    db, voiced = loudness(vw, max(f_ + 0.35 * (sp_ - f_), sp_ - 24))
    voiced = db > sp_ - STRONG_DB  # judge pauses as a listener hears them (breaths/tails = pause)
    gaps = [(a / 100, (b - a) / 100) for a, b in _silences(voiced) if b - a >= 40]
    # joins: audio level right at each cut must be silence (no clipped / overlapping words)
    clear = db > np.percentile(db, 92) - 10  # a join must not land on clear speech (a fading tail at the dip is fine)
    hot = [f'{e["out_start"]:.2f}s' for e in edl[1:] if clear[max(0, int(e["out_start"] * 100) - 2):int(e["out_start"] * 100) + 2].any()]
    print("joins inside speech:", ", ".join(hot) or "none")
    short = [f'{e["out_start"]:.2f}s ({e["out_end"] - e["out_start"]:.2f})' for e in edl if e["out_end"] - e["out_start"] < MIN_CLIP]
    print(f"clips < {MIN_CLIP} s (stutter):", ", ".join(short) or "none")
    print("pauses > 0.4 s (clear speech):", ", ".join(f"{t:.2f}s ({d:.2f})" for t, d in gaps) or "none")
    jsave({"duration": out_dur, "mode": "audio" if audio_only else "video", "audio_only": audio_only},
          os.path.join(vw, "meta.json"))
    if not quick and "--quick" not in sys.argv:
        shutil.rmtree(os.path.join(vw, "windows"), ignore_errors=True)
        transcribe(vw)


def _silences(voiced):
    out, st = [], None
    first = int(np.argmax(voiced)); last = len(voiced) - int(np.argmax(voiced[::-1]))
    for i in range(first, last):
        if not voiced[i] and st is None:
            st = i
        if voiced[i] and st is not None:
            out.append((st, i)); st = None
    return out


# ---------------------------------------------------------------- doctor (first run / when things fail)
# Keep doctor cache in OS temp dir so the skill folder stays 100% clean (instructions + scripts only!)
DOCTOR = os.path.join(tempfile.gettempdir(), "rawcut_doctor_cache.json")


def _ram_gb():
    try:
        if os.name == "nt":
            import ctypes

            class M(ctypes.Structure):
                _fields_ = [("l", ctypes.c_ulong), ("m", ctypes.c_ulong)] + \
                           [(n, ctypes.c_ulonglong) for n in ("t", "a", "tp", "ap", "tv", "av", "e")]
            m = M(); m.l = ctypes.sizeof(M); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            return m.t / 2 ** 30
        return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2 ** 30
    except Exception:
        return 0.0


def doctor(force=False, quiet=False):
    """Check this machine + the transcription API once; cache the verdict for 30 days.
    Re-runs automatically if the model / endpoint changed or the last check FAILed."""
    base, key, _ = api()
    stt = tio.stt_config()
    sig = {"model": model(), "base": base or "", "engine_env": os.environ.get("RAWCUT_ENGINE", ""),
           "stt": [stt[0], stt[2]] if stt else None}
    if not force and os.path.exists(DOCTOR):
        d = jload(DOCTOR)
        if d.get("sig") == sig and d["status"] != "FAIL" and time.time() - d["time"] < 30 * 86400:
            if not quiet:
                print(f"doctor (cached {time.strftime('%Y-%m-%d', time.localtime(d['time']))}): {d['status']}")
                for m in d["notes"]:
                    print("  -", m)
            return d
    notes, fail, warn, info = [], False, False, {}
    # tools
    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            notes.append(f"FAIL {tool} not on PATH -> install ffmpeg 7+ (winget install ffmpeg / brew install ffmpeg)")
            fail = True
    try:
        import PIL  # noqa: F401
    except ImportError:
        notes.append("WARN Pillow missing (needed only for video-mode contact sheets) -> pip install pillow")
        warn = True
    info["tools_ok"] = not fail
    if not fail:
        info["ffmpeg"] = ffmpeg_major()
        if info["ffmpeg"] < 6:
            notes.append(f"WARN ffmpeg {info['ffmpeg']} is old (xfade/acrossfade may misbehave) -> update to 7+")
            warn = True
    # machine
    info["cpus"], info["ram_gb"] = os.cpu_count() or 1, round(_ram_gb(), 1)
    info["disk_free_gb"] = round(shutil.disk_usage(os.getcwd()).free / 2 ** 30, 1)
    if info["disk_free_gb"] < 5:
        notes.append(f"WARN only {info['disk_free_gb']} GB free disk (master video ~2 GB per 5 min)"); warn = True
    if not fail:  # real encode speed: 4 s of vertical 1080p, same settings as prep
        t0 = time.time()
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=1080x1920:r=30:d=4",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-f", "null", "-"])
        info["encode_x_realtime"] = round(4 / max(0.01, time.time() - t0), 2)
        if info["encode_x_realtime"] < 0.5:
            notes.append(f"WARN slow PC: encodes at {info['encode_x_realtime']}x realtime -> expect long waits; "
                         "close other apps, run steps in the background")
            warn = True
    # ---- transcription engine, cheapest good option first: local GPU -> free API -> router/paid API
    try:
        import faster_whisper  # noqa: F401
        has_fw = True
    except Exception:
        has_fw = False
    gpu = cuda_ok()
    info["gpu"] = gpu
    api_ok, api_note = False, None
    if base and key:
        try:
            t0 = time.time()
            gemini({"model": model(), "stream": False, "max_tokens": 5,
                    "messages": [{"role": "user", "content": "Reply OK"}]}, timeout=60)
            info["api_latency_s"] = round(time.time() - t0, 1)
            tmp = tempfile.mkdtemp()
            try:
                mp3 = os.path.join(tmp, "t.mp3")
                ff("-f", "lavfi", "-i", "sine=f=440:d=2", "-ac", "1", "-b:a", "64k", mp3)
                with open(mp3, "rb") as mp3_fh:
                    mp3_b64 = base64.b64encode(mp3_fh.read()).decode("ascii")
                t0 = time.time()
                r = gemini({"model": model(), "stream": False, "messages": [{"role": "user", "content": [
                    {"type": "text", "text": 'What do you hear? Reply only JSON {"heard": "tone|speech|silence"}'},
                    {"type": "input_audio", "input_audio": {"data": mp3_b64, "format": "mp3"}}]}]}, timeout=90)
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
            info["audio_latency_s"] = round(time.time() - t0, 1)
            if "tone" not in r.lower():
                api_note = f"model '{model()}' did not understand audio (said {r[:50]!r}) -> set RAWCUT_MODEL to a Gemini Flash model"
            else:
                api_ok = True
                if info["audio_latency_s"] > 40:
                    notes.append(f"WARN API slow ({info['audio_latency_s']} s per audio call); use a flash/medium model")
                    warn = True
        except Exception as ex:
            m_ = str(ex)
            api_note = ("API key rejected / quota used up" if any(c in m_ for c in ("401", "403", "429"))
                        else "API unreachable / timing out") + f" ({m_[:60]})"
    stt_ok, stt_note = False, None
    if stt:
        try:  # 1 s tone: proves the key + endpoint work (returned text may be empty, that is fine)
            tmp = tempfile.mkdtemp()
            try:
                mp3 = os.path.join(tmp, "t.mp3")
                ff("-f", "lavfi", "-i", "sine=f=440:d=1", "-ac", "1", "-b:a", "48k", mp3)
                tio._stt_request(stt, mp3, None, None, timeout=60)
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
            stt_ok = True
        except Exception as ex:
            m_ = str(ex)
            stt_note = ("STT key rejected / quota used up" if any(c in m_ for c in ("401", "403", "429"))
                        else "STT endpoint unreachable") + f" ({m_[:60]})"
    forced = os.environ.get("RAWCUT_ENGINE") or None
    strong_cpu = info["cpus"] >= 8 and info["ram_gb"] >= 12
    if forced == "local" or (not forced and has_fw and gpu):
        eng = "local"
        notes.append(f"OK engine: LOCAL faster-whisper '{local_model_name(gpu)}' on {'GPU' if gpu else 'CPU'} (free, private)")
        if not gpu:
            notes.append("WARN local on CPU is slow (~4x realtime) and weak on Bangla; an API is better here"); warn = True
        else:
            notes.append("NOTE whisper merges retakes and is weaker on Bangla than Gemini: if the REVIEW groups look "
                         "wrong, set RAWCUT_ENGINE=api")
    elif forced in (None, "api") and api_ok:
        eng = "api"
        notes.append(f"OK engine: API {api()[2]} - model {model()} (understands retakes)")
        if not gpu:
            notes.append("NOTE no NVIDIA GPU here, so local transcription would be too slow/weak -> using the API")
    elif forced in (None, "stt") and stt_ok:
        eng = "stt"
        notes.append(f"OK engine: STT API {stt[3]} - model {stt[2]} (precise word times)")
        notes.append("NOTE Whisper-style STT can merge a retake into one line; check the REVIEW groups. "
                     "A free GEMINI_API_KEY catches retakes better.")
    elif has_fw and not forced:
        eng = "local"
        notes.append(f"WARN no working API ({api_note or stt_note or 'no key set'}) -> falling back to LOCAL whisper on "
                     f"{'GPU' if gpu else 'CPU'}; {'slow and ' if not gpu else ''}weaker on Bangla. Better: a FREE "
                     "GEMINI_API_KEY (aistudio.google.com) or GROQ_API_KEY (console.groq.com)")
        warn = True
    else:
        eng = None
        fail = True
        hw = "NVIDIA GPU PC" if gpu else ("strong CPU-only PC" if strong_cpu else "weak CPU-only PC")
        opts = []
        if gpu or strong_cpu:
            opts.append("`pip install faster-whisper` (local, free, private" + ("" if gpu else "; slow on CPU") + ")")
        opts += ["FREE Gemini key from aistudio.google.com -> GEMINI_API_KEY (best: hears retakes, strong Bangla)",
                 "FREE Groq key from console.groq.com -> GROQ_API_KEY (Whisper large-v3, fast word times)",
                 "OPENAI_API_KEY (paid Whisper) or any OpenAI-compatible endpoint -> RAWCUT_STT_BASE_URL + "
                 "RAWCUT_STT_API_KEY (speech-to-text) or RAWCUT_BASE_URL + RAWCUT_API_KEY (chat-audio)",
                 "no key at all: give a timed transcript (.srt/.vtt/.json/timestamped .txt) and run "
                 "`rawcut.py run <src> <out> --transcript <file>`; an agent that can hear audio can write one"]
        notes.append(f"FAIL no transcription engine on this {hw}. Options, best first: "
                     + "; ".join(f"({n + 1}) {o}" for n, o in enumerate(opts))
                     + (f". API problem: {api_note}" if api_note else "")
                     + (f". STT problem: {stt_note}" if stt_note else ""))
    info["engine"] = eng
    if not fail:
        enc = info.get("encode_x_realtime", 1)
        tr = (60 * 4 if not gpu else 30) if eng == "local" else (8 if eng == "stt" else 25)  # s per raw minute
        sec = 60 / (enc / 3) + tr + 10  # real phone footage encodes ~3x slower than the test pattern
        info["est_min_per_raw_min"] = round(sec / 60, 1)
        notes.append(f"OK estimate ~{info['est_min_per_raw_min']} min of work per 1 min of raw video "
                     f"({info['cpus']} CPUs, {info['ram_gb']} GB RAM, GPU {'yes' if gpu else 'no'}, encode {enc}x realtime)")
    status = "FAIL" if fail else ("WARN" if warn else "OK")
    d = {"status": status, "time": time.time(), "sig": sig, "info": info, "notes": notes, "engine": info.get("engine")}
    jsave(d, DOCTOR)
    print(f"doctor: {status}")
    for m in notes:
        print("  -", m)
    if status == "FAIL":
        print("Tell the user exactly these problems and how to fix them. Do not start cutting.")
    return d


# ---------------------------------------------------------------- run (one command)
def run(src, out, work=None, mode="auto", denoise=False, also_mp3=False, quick=False, transcript=None):
    d = doctor(quiet=True)
    tools_ok = d.get("info", {}).get("tools_ok", d["status"] != "FAIL")
    if d["status"] == "FAIL" and not (transcript and tools_ok):
        for m in d["notes"]:
            print("  -", m)
        sys.exit(2)
    actual_mode = resolve_mode(src, out, mode)
    work = work or os.path.join(os.path.dirname(os.path.abspath(out)), ".work",
                                re.sub(r"\W+", "_", os.path.splitext(os.path.basename(src))[0]))
    print(f"work dir: {work} (mode: {actual_mode})", flush=True)
    t0 = time.time()
    meta_path = os.path.join(work, "meta.json")
    need_prep = not os.path.exists(meta_path)
    if not need_prep:
        prev_mode = "audio" if is_audio_only(work) else "video"
        if prev_mode != actual_mode:
            print(f"[mode switched {prev_mode} -> {actual_mode}; refreshing prep]", flush=True)
            need_prep = True
    if need_prep:
        prep(src, work, mode=actual_mode, out=out)
    print(f"[prep done {time.time() - t0:.0f}s]", flush=True)
    if transcript or not os.path.exists(os.path.join(work, "phrases.json")):
        transcribe(work, source_file=transcript)
    qf = os.path.join(work, "transcribe_quality.json")
    q = jload(qf) if os.path.exists(qf) else {}
    if q.get("uncovered_speech", 0) > 0.12 or q.get("failed_windows"):
        print("STOP: transcript too weak to cut safely (see message above)."); sys.exit(3)
    print(f"[transcribe done {time.time() - t0:.0f}s]", flush=True)
    if not os.path.exists(os.path.join(work, "keep.json")):  # never overwrite an agent's edited choice
        takes(work)
    cut(work, out, denoise=denoise, also_mp3=also_mp3)
    no_engine = not d.get("engine")
    if no_engine and not quick:
        print("[no transcription engine: skipping the transcript re-check of the output; listen to it once]")
    verify(work, out, quick=quick or no_engine)
    tk = jload(os.path.join(work, "takes.json"))
    multi = [g for g in tk if len(g["takes"]) > 1]
    if actual_mode == "audio":
        print(f"\n[done {time.time() - t0:.0f}s] REVIEW {len(multi)} audio retake groups in {os.path.join(work, 'takes.json')} "
              f"(change keep.json only if a default take is worse, then run cut + verify again):")
        for g in multi:
            picked = next((x["text"] for x in g["takes"] if x["id"] == g["pick"]), "")
            print(f"  group {g['group']:02d} default {g['pick']}: {picked}")
    else:
        print(f"\n[done {time.time() - t0:.0f}s] REVIEW {len(multi)} retake groups (open each sheet; change "
              f"W/keep.json only if the default is worse, then run cut + verify again):")
        for g in multi:
            print(f"  group {g['group']:02d} default {g['pick']}: {g['sheet']}")


def _parse_cli(argv):
    pos, mode, flags, opts = [], "auto", set(), {}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--transcript" and i + 1 < len(argv):
            opts["transcript"] = argv[i + 1]; i += 2; continue
        if a.startswith("--transcript="):
            opts["transcript"] = a.split("=", 1)[1]; i += 1; continue
        if a == "--mode" and i + 1 < len(argv):
            mode = argv[i + 1]; i += 2; continue
        if a.startswith("--mode="):
            mode = a.split("=", 1)[1]; i += 1; continue
        if a in ("--audio-only", "--audio"):
            mode = "audio"; i += 1; continue
        if a == "--video":
            mode = "video"; i += 1; continue
        if a.startswith("--"):
            flags.add(a); i += 1; continue
        pos.append(a); i += 1
    return pos, mode, flags, opts


if __name__ == "__main__":
    pos, mode, flags, opts = _parse_cli(sys.argv[1:])
    if not pos or pos[0] in ("help", "-h"):
        print(__doc__)
        sys.exit(0)
    cmd = pos[0]
    {"doctor": lambda: doctor(force="--force" in flags),
     "run": lambda: run(pos[1], pos[2], pos[3] if len(pos) > 3 else None, mode=mode,
                        denoise="--denoise" in flags, also_mp3="--also-mp3" in flags, quick="--quick" in flags,
                        transcript=opts.get("transcript")),
     "prep": lambda: prep(pos[1], pos[2], mode=mode),
     "transcribe": lambda: transcribe(pos[1], source_file=opts.get("transcript")),
     "takes": lambda: takes(pos[1]),
     "cut": lambda: cut(pos[1], pos[2], denoise="--denoise" in flags, also_mp3="--also-mp3" in flags),
     "verify": lambda: verify(pos[1], pos[2], quick="--quick" in flags)}[cmd]()
