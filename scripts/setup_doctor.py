#!/usr/bin/env python3
"""
setup_doctor.py: Cross-platform hardware and environment diagnostic for Agent Video Editor.

Inspects installed tools (Python, FFmpeg, FFprobe, Node.js, npm, Chrome),
hardware capabilities (CPU cores, RAM, NVIDIA GPU / CUDA), Python packages,
and API key presence (NEVER prints or stores any secret characters).

Gives both the user and the AI agent a plain, honest status report for:
  1. Motion Graphics / Reels / Ads Only
  2. Full Raw Cut + Motion Graphics (4-Tier Transcription and SRT Fallback)

Usage:
  python scripts/setup_doctor.py
  python scripts/setup_doctor.py --json
"""
from __future__ import annotations

import argparse
import ctypes
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parent.parent


def get_ram_gb() -> float:
    try:
        if sys.platform == "win32":
            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]
            stat = MEMORYSTATUSEX()
            stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))
            return round(stat.ullTotalPhys / (1024 ** 3), 1)
        if sys.platform == "darwin":
            out = subprocess.check_output(["sysctl", "-n", "hw.memsize"], timeout=5).decode().strip()
            return round(int(out) / (1024 ** 3), 1)
        with open("/proc/meminfo", encoding="utf-8") as fh:
            for line in fh:
                if line.startswith("MemTotal:"):
                    return round(int(line.split()[1]) / (1024 ** 2), 1)
    except Exception:
        pass
    return 0.0


def detect_nvidia_gpu() -> tuple[bool, str]:
    try:
        import torch  # type: ignore
        if torch.cuda.is_available():
            return True, f"NVIDIA CUDA GPU ({torch.cuda.get_device_name(0)})"
    except Exception:
        pass

    try:
        import ctranslate2  # type: ignore
        if ctranslate2.get_supported_compute_types("cuda"):
            return True, "NVIDIA CUDA GPU (ctranslate2)"
    except Exception:
        pass

    if shutil.which("nvidia-smi"):
        try:
            out = subprocess.check_output(
                ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"],
                stderr=subprocess.DEVNULL,
                timeout=5,
            ).decode("utf-8", errors="ignore").strip()
            if out:
                return True, f"NVIDIA GPU ({out.splitlines()[0]})"
        except Exception:
            pass

    return False, "No NVIDIA CUDA GPU detected (CPU only)"


def check_cmd_version(cmd: list[str]) -> tuple[bool, str]:
    resolved = shutil.which(cmd[0])
    if not resolved:
        return False, "not found on PATH"
    try:
        out = subprocess.check_output([resolved, *cmd[1:]], stderr=subprocess.STDOUT, timeout=8).decode("utf-8", errors="ignore")
        first = out.strip().splitlines()[0] if out.strip() else "installed"
        return True, first
    except Exception as exc:
        return True, f"found (version check failed: {exc})"


def check_python_pkg(mod: str) -> bool:
    try:
        __import__(mod)
        return True
    except ImportError:
        return False


def load_dotenv_presence() -> dict[str, bool]:
    """Check whether API keys exist in env or local .env without ever exposing their values."""
    keys = {"GEMINI_API_KEY": False, "RAWCUT_API_KEY": False}
    for k in list(keys):
        if os.environ.get(k, "").strip():
            keys[k] = True
    if os.environ.get("GOOGLE_API_KEY", "").strip():
        keys["GEMINI_API_KEY"] = True

    env_path = ROOT / ".env"
    if env_path.is_file():
        with open(env_path, encoding="utf-8") as fh:
            for line in fh:
                s = line.strip()
                if not s or s.startswith("#") or "=" not in s:
                    continue
                k, v = s.split("=", 1)
                k = k.strip()
                v = v.strip().strip('"').strip("'")
                if k in ("GEMINI_API_KEY", "GOOGLE_API_KEY") and v:
                    keys["GEMINI_API_KEY"] = True
                if k == "RAWCUT_API_KEY" and v:
                    keys["RAWCUT_API_KEY"] = True
    return keys


def collect_report() -> dict:
    ff_ok, ff_ver = check_cmd_version(["ffmpeg", "-version"])
    fp_ok, _ = check_cmd_version(["ffprobe", "-version"])
    node_ok, node_ver = check_cmd_version(["node", "-v"])
    npm_ok, npm_ver = check_cmd_version(["npm", "-v"])
    gpu_ok, gpu_desc = detect_nvidia_gpu()

    ff_major = 0
    m = re.search(r"ffmpeg version n?(\d+)", ff_ver)
    if m:
        ff_major = int(m.group(1))

    pkgs = {
        "numpy": check_python_pkg("numpy"),
        "Pillow": check_python_pkg("PIL"),
        "faster_whisper": check_python_pkg("faster_whisper"),
    }
    api_presence = load_dotenv_presence()
    engine_ready = (ROOT / "engine" / "node_modules").is_dir()

    cpu_cores = os.cpu_count() or 0
    ram_gb = get_ram_gb()
    strong_cpu = cpu_cores >= 8 and ram_gb >= 15.0

    if gpu_ok and pkgs["faster_whisper"]:
        rec_rawcut = (
            "Multimodal agents with native audio can transcribe directly (zero extra setup). "
            "Local faster-whisper on NVIDIA GPU is also ready (free, offline), or use Gemini API / any timed transcript file (.srt, .vtt, .json, .txt)."
        )
    elif api_presence["GEMINI_API_KEY"] or api_presence["RAWCUT_API_KEY"]:
        rec_rawcut = (
            "Multimodal agents with native audio work directly, and an API transcription key is also detected. "
            "Any timed transcript file (.srt, .vtt, .json, .txt) is also supported."
        )
    elif gpu_ok:
        rec_rawcut = (
            "Tier 1: if your running AI agent natively understands audio (such as Antigravity or a multimodal Gemini model), transcribe directly with zero extra setup. "
            "Tier 2: NVIDIA GPU detected, so pip install faster-whisper runs fast locally for text-only agents. "
            "Tier 3: set a free GEMINI_API_KEY in .env. "
            "Tier 4: if nothing else works, provide any timed transcript file (.srt, .vtt, .json, or timestamped .txt) or an API key."
        )
    elif strong_cpu:
        rec_rawcut = (
            "Tier 1: if your running AI agent natively understands audio (such as Antigravity or a multimodal Gemini model), transcribe directly with zero Whisper and zero API key. "
            "Tier 2: no NVIDIA GPU detected, but your CPU/RAM is strong enough that faster-whisper works reasonably on short clips (slower on long videos or Bangla). "
            "Tier 3: set a free GEMINI_API_KEY in .env for fast multilingual accuracy. "
            "Tier 4: if neither your model nor local tools can transcribe, provide any timed transcript file (.srt, .vtt, .json, or timestamped .txt) or a free API key."
        )
    else:
        rec_rawcut = (
            "Tier 1: if your running AI agent natively understands audio, transcribe directly with zero Whisper and zero API key. "
            "Tier 2: this PC has limited CPU/RAM and no NVIDIA GPU, so local Whisper will be very slow. "
            "Tier 3: set a free GEMINI_API_KEY in .env (from aistudio.google.com). "
            "Tier 4: if neither your model nor your PC can transcribe, provide any timed transcript file (.srt, .vtt, .json, or timestamped .txt) or an API key."
        )

    motion_ready = node_ok and npm_ok and ff_ok and engine_ready

    return {
        "os": f"{platform.system()} {platform.release()}",
        "python": platform.python_version(),
        "cpu_cores": cpu_cores,
        "ram_gb": ram_gb,
        "gpu": {"available": gpu_ok, "detail": gpu_desc},
        "tools": {
            "ffmpeg": {"installed": ff_ok, "major": ff_major, "detail": ff_ver},
            "ffprobe": {"installed": fp_ok},
            "node": {"installed": node_ok, "detail": node_ver},
            "npm": {"installed": npm_ok, "detail": npm_ver},
        },
        "python_packages": pkgs,
        "remotion_engine_installed": engine_ready,
        "api_keys_configured": api_presence,
        "readiness": {
            "motion_graphics_only": motion_ready,
            "raw_cut_local_gpu": ff_ok and fp_ok and pkgs["numpy"] and gpu_ok and pkgs["faster_whisper"],
            "raw_cut_api": ff_ok and fp_ok and pkgs["numpy"] and (api_presence["GEMINI_API_KEY"] or api_presence["RAWCUT_API_KEY"]),
            "transcription_guidance": rec_rawcut,
        },
    }


def print_human_report(r: dict) -> None:
    print("=== Agent Video Editor: System Setup Doctor ===")
    print(f"OS / Hardware : {r['os']} | Python {r['python']} | {r['cpu_cores']} CPU cores | {r['ram_gb']} GB RAM")
    print(f"GPU           : {r['gpu']['detail']}")
    print("")
    print("Core Tools:")
    print(f"  ffmpeg      : {'OK' if r['tools']['ffmpeg']['installed'] else 'MISSING'} ({r['tools']['ffmpeg']['detail']})")
    print(f"  ffprobe     : {'OK' if r['tools']['ffprobe']['installed'] else 'MISSING'}")
    print(f"  node        : {'OK' if r['tools']['node']['installed'] else 'MISSING'} ({r['tools']['node']['detail']})")
    print(f"  npm         : {'OK' if r['tools']['npm']['installed'] else 'MISSING'} ({r['tools']['npm']['detail']})")
    print(f"  engine deps : {'OK (engine/node_modules installed)' if r['remotion_engine_installed'] else 'NOT INSTALLED (run: cd engine && npm install)'}")
    print("")
    print("Python Packages:")
    print(f"  numpy       : {'OK' if r['python_packages']['numpy'] else 'MISSING (pip install -r requirements.txt)'}")
    print(f"  Pillow      : {'OK' if r['python_packages']['Pillow'] else 'MISSING (optional for audio-only, required for video raw-cut)'}")
    print(f"  whisper     : {'OK' if r['python_packages']['faster_whisper'] else 'NOT INSTALLED (optional, only recommended with NVIDIA GPU)'}")
    print("")
    print("API Keys (presence only, never printed):")
    print(f"  GEMINI_API_KEY : {'CONFIGURED' if r['api_keys_configured']['GEMINI_API_KEY'] else 'NOT SET'}")
    print(f"  RAWCUT_API_KEY : {'CONFIGURED' if r['api_keys_configured']['RAWCUT_API_KEY'] else 'NOT SET'}")
    print("")
    print("Workflow Readiness:")
    print(f"  Motion Graphics / Reels / Ads Only : {'READY' if r['readiness']['motion_graphics_only'] else 'NEEDS SETUP (Node + FFmpeg + engine npm install)'}")
    print(f"  Transcription Guidance             : {r['readiness']['transcription_guidance']}")


def main() -> None:
    p = argparse.ArgumentParser(description="Diagnose hardware and tool readiness for Agent Video Editor.")
    p.add_argument("--json", action="store_true", help="Output structured JSON for AI agents")
    args = p.parse_args()
    report = collect_report()
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print_human_report(report)


if __name__ == "__main__":
    main()
