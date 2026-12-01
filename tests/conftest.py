import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
RAWCUT_DIR = ROOT / "skills" / "raw-cut" / "scripts"
MOTION_DIR = ROOT / "skills" / "raw-clip-motion-editor" / "scripts"
sys.path.insert(0, str(RAWCUT_DIR))

HAS_FFMPEG = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))
needs_ffmpeg = pytest.mark.skipif(not HAS_FFMPEG, reason="ffmpeg/ffprobe not on PATH")

KEY_VARS = ("GEMINI_API_KEY", "GOOGLE_API_KEY", "GROQ_API_KEY", "OPENAI_API_KEY", "RAWCUT_API_KEY",
            "RAWCUT_BASE_URL", "RAWCUT_STT_API_KEY", "RAWCUT_STT_BASE_URL", "RAWCUT_ENGINE", "RAWCUT_MODEL")


@pytest.fixture
def clean_env(monkeypatch, tmp_path):
    """No API keys, no .env discovery outside tmp_path, isolated temp dir (rawcut doctor cache)."""
    for k in KEY_VARS:
        monkeypatch.delenv(k, raising=False)
    monkeypatch.chdir(tmp_path)
    return tmp_path


def run_py(args, cwd=None, env_extra=None, tmp=None, timeout=300):
    env = {k: v for k, v in os.environ.items() if k not in KEY_VARS}
    env["PYTHONIOENCODING"] = "utf-8"
    if tmp is not None:  # keep caches (rawcut doctor) out of the real temp dir
        env["TMP"] = env["TEMP"] = env["TMPDIR"] = str(tmp)
    env.update(env_extra or {})
    return subprocess.run([sys.executable, *map(str, args)], cwd=cwd, env=env, capture_output=True,
                          text=True, encoding="utf-8", timeout=timeout)
