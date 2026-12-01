"""raw-cut end to end on synthetic audio: no API key, no GPU, no network.

The "speech" is three pink-noise bursts separated by long silences. A subtitle
file says burst 1 is an abandoned first attempt of burst 2 (a retake). The cut
must drop the retake, shrink the silences, and keep sample-exact timing.
"""
import json
import subprocess

import pytest

from conftest import RAWCUT_DIR, needs_ffmpeg, run_py

RAWCUT = RAWCUT_DIR / "rawcut.py"

SRT = """1
00:00:00,500 --> 00:00:02,000
আমি আজকে একটা জিনিস

2
00:00:04,000 --> 00:00:05,500
আমি আজকে একটা জিনিস দেখাবো

3
00:00:08,500 --> 00:00:10,000
এটা খুব কাজের
"""


def duration(path):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)])
    return float(out.decode().strip())


@pytest.fixture
def raw_audio(tmp_path):
    raw = tmp_path / "raw.wav"
    graph = ("[0]aresample=48000,asplit=3[a][b][c];[1]atrim=0:0.5[s0];[1]atrim=0:2[s1];[1]atrim=0:3[s2];"
             "[s0][a][s1][b][s2][c]concat=n=6:v=0:a=1")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anoisesrc=d=1.5:c=pink:a=0.3",
                    "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-filter_complex", graph, str(raw)], check=True)
    srt = tmp_path / "raw.srt"
    srt.write_text(SRT, encoding="utf-8")
    return raw, srt


@needs_ffmpeg
def test_audio_mode_with_transcript_file(tmp_path, raw_audio):
    raw, srt = raw_audio
    out, work = tmp_path / "clean.wav", tmp_path / "work"
    r = run_py([RAWCUT, "run", raw, out, work, "--mode", "audio", "--transcript", srt, "--quick"], tmp=tmp_path)
    assert r.returncode == 0, r.stdout + r.stderr
    assert json.loads((work / "keep.json").read_text(encoding="utf-8")) == [1, 2]  # retake 0 dropped
    assert duration(raw) > 9.5
    assert 2.6 < duration(out) < 3.8  # two 1.5 s lines + one short gap
    assert "joins inside speech: none" in r.stdout
    assert "pauses > 0.4 s (clear speech): none" in r.stdout
    quality = json.loads((work / "transcribe_quality.json").read_text(encoding="utf-8"))
    assert quality["model"] == "file:raw.srt" and quality["uncovered_speech"] == 0


@needs_ffmpeg
def test_also_mp3_companion(tmp_path, raw_audio):
    raw, srt = raw_audio
    out = tmp_path / "clean.wav"
    r = run_py([RAWCUT, "run", raw, out, tmp_path / "w", "--audio-only", "--transcript", srt, "--quick", "--also-mp3"],
               tmp=tmp_path)
    assert r.returncode == 0, r.stdout + r.stderr
    assert (tmp_path / "clean.mp3").exists()


def test_doctor_lists_options_when_no_engine(tmp_path):
    # no keys, faster-whisper hidden: doctor must FAIL with concrete options, never just "failed"
    r = run_py(["-c", (
        "import sys, builtins; real = builtins.__import__\n"
        "def fake(name, *a, **k):\n"
        "    if name.startswith('faster_whisper'): raise ImportError(name)\n"
        "    return real(name, *a, **k)\n"
        "builtins.__import__ = fake\n"
        "import runpy\n"
        "sys.argv = ['rawcut.py', 'doctor', '--force']\n"
        f"runpy.run_path(r'{RAWCUT}', run_name='__main__')\n")],
        cwd=tmp_path, tmp=tmp_path, timeout=600)
    text = r.stdout
    assert "Traceback" not in r.stderr, r.stderr
    if "OK engine" in text:  # a GPU runner or a key in the environment: nothing to assert here
        pytest.skip("an engine is available on this machine")
    assert "FAIL no transcription engine" in text
    for needle in ("GEMINI_API_KEY", "GROQ_API_KEY", "--transcript"):
        assert needle in text


def test_cli_help_lists_engines():
    r = run_py([RAWCUT, "help"])
    assert r.returncode == 0
    for needle in ("--transcript", "GROQ_API_KEY", "RAWCUT_ENGINE"):
        assert needle in r.stdout
