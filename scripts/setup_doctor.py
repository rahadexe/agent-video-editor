#!/usr/bin/env python3
"""
setup_doctor.py: first-run check for Agent Video Editor.

Answers three questions for the user and their AI agent, honestly:
  1. Is this machine ready?        tools, versions, CPU/RAM/GPU, engine install
  2. How will speech get timed?    a ranked transcription plan for THIS machine
                                   and THIS agent (can the agent's model hear audio?)
  3. What exactly do I do next?    copy-paste commands, nothing more

Key values are never printed or stored; only "set / not set" is reported.

Usage:
  python scripts/setup_doctor.py                         # human report
  python scripts/setup_doctor.py --agent-hears no        # agent says its model cannot take audio
  python scripts/setup_doctor.py --json                  # machine-readable for agents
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
sys.path.insert(0, str(ROOT / "skills" / "raw-cut" / "scripts"))
import transcript_io as tio  # noqa: E402

MIN_PYTHON = (3, 10)
MIN_NODE = 18
MIN_FFMPEG = 6


# ----------------------------------------------------------------------------- probes
def get_ram_gb() -> float:
    try:
        if sys.platform == "win32":
            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong)] + [
                    (n, ctypes.c_ulonglong) for n in ("total", "avail", "tpf", "apf", "tv", "av", "aev")]
            stat = MEMORYSTATUSEX()
            stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))
            return round(stat.total / (1024 ** 3), 1)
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


def detect_gpu() -> tuple[str, str]:
    """('nvidia'|'apple'|'none', detail)."""
    if shutil.which("nvidia-smi"):
        try:
            out = subprocess.check_output(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"],
                                          stderr=subprocess.DEVNULL, timeout=5).decode("utf-8", "ignore").strip()
            if out:
                return "nvidia", out.splitlines()[0]
        except Exception:
            pass
    try:
        import ctranslate2  # type: ignore
        if ctranslate2.get_cuda_device_count() > 0:
            return "nvidia", "CUDA device (ctranslate2)"
    except Exception:
        pass
    if sys.platform == "darwin" and platform.machine() == "arm64":
        return "apple", "Apple Silicon (fast CPU; faster-whisper runs on CPU here)"
    return "none", "no NVIDIA GPU (CPU only)"


def tool_version(cmd: list[str]) -> tuple[bool, str, int]:
    path = shutil.which(cmd[0])
    if not path:
        return False, "not found on PATH", 0
    try:
        out = subprocess.check_output([path, *cmd[1:]], stderr=subprocess.STDOUT, timeout=10).decode("utf-8", "ignore")
        first = out.strip().splitlines()[0] if out.strip() else "installed"
    except Exception as exc:
        return True, f"found (version check failed: {exc})", 0
    m = re.search(r"(\d+)\.", first.replace("ffmpeg version n", "ffmpeg version ")) or re.search(r"(\d+)", first)
    return True, first, int(m.group(1)) if m else 0


def has_module(name: str) -> bool:
    try:
        __import__(name)
        return True
    except Exception:
        return False


# ----------------------------------------------------------------------------- plan
def transcription_plan(hw: str, strong_cpu: bool, has_fw: bool, keys: dict, agent_hears: str) -> list[dict]:
    """Ranked options. status: ready | install | key | ask"""
    plan = []
    if agent_hears != "no":
        plan.append({
            "id": "agent", "status": "ready" if agent_hears == "yes" else "ask",
            "what": "Your agent's own model listens to the audio and writes a timed transcript",
            "how": "Agent writes sentences.json / .srt, then: rawcut.py run <src> <out> --transcript <file>",
            "cost": "free", "note": "Only if the agent's model really accepts audio input (e.g. Gemini-based agents).",
        })
    if hw == "nvidia":
        plan.append({"id": "local_gpu", "status": "ready" if has_fw else "install",
                     "what": "faster-whisper large-v3 on your NVIDIA GPU", "how": "pip install faster-whisper",
                     "cost": "free, offline, private", "note": "Fast. Can merge retakes; review groups."})
    plan.append({"id": "gemini", "status": "ready" if keys["GEMINI_API_KEY"] else "key",
                 "what": "Gemini (Google AI Studio) chat-audio: hears retakes, strong Bangla",
                 "how": "Free key at https://aistudio.google.com -> GEMINI_API_KEY in .env",
                 "cost": "free tier", "note": "Best quality for raw-cut retake detection."})
    plan.append({"id": "groq", "status": "ready" if keys["GROQ_API_KEY"] else "key",
                 "what": "Groq Whisper large-v3 speech-to-text with word times",
                 "how": "Free key at https://console.groq.com -> GROQ_API_KEY in .env",
                 "cost": "free tier", "note": "Very fast; good when the PC is weak."})
    if hw != "nvidia" and strong_cpu:
        plan.append({"id": "local_cpu", "status": "ready" if has_fw else "install",
                     "what": "faster-whisper on CPU", "how": "pip install faster-whisper",
                     "cost": "free, offline, private", "note": "Works for short clips; slow (~4x realtime) and weaker on Bangla."})
    if keys["OPENAI_API_KEY"] or keys["RAWCUT_API_KEY"] or keys["RAWCUT_STT_API_KEY"]:
        plan.append({"id": "custom", "status": "ready", "what": "Your configured OpenAI / custom endpoint",
                     "how": "already set in .env", "cost": "depends", "note": ""})
    else:
        plan.append({"id": "paid", "status": "key", "what": "OpenAI Whisper or any OpenAI-compatible endpoint",
                     "how": "OPENAI_API_KEY, or RAWCUT_STT_BASE_URL + RAWCUT_STT_API_KEY", "cost": "paid", "note": ""})
    plan.append({"id": "file", "status": "ready",
                 "what": "Bring a timed transcript (.srt/.vtt/.json/timestamped .txt) from any tool",
                 "how": "rawcut.py run <src> <out> --transcript subs.srt  |  transcript_io.py import subs.srt --out transcript.json",
                 "cost": "free", "note": "Always works, even on a weak PC with no key."})
    rank = ["agent", "gemini", "local_gpu", "groq", "custom", "local_cpu", "paid", "file"]
    return sorted(plan, key=lambda p: rank.index(p["id"]))  # best quality first; status says what is missing


def collect_report(agent_hears: str = "unknown") -> dict:
    ff_ok, ff_ver, ff_major = tool_version(["ffmpeg", "-version"])
    fp_ok, _, _ = tool_version(["ffprobe", "-version"])
    node_ok, node_ver, node_major = tool_version(["node", "-v"])
    npm_ok, npm_ver, _ = tool_version(["npm", "-v"])
    hw, hw_detail = detect_gpu()
    cpu = os.cpu_count() or 0
    ram = get_ram_gb()
    strong_cpu = hw == "apple" or (cpu >= 8 and ram >= 12)
    pkgs = {"numpy": has_module("numpy"), "Pillow": has_module("PIL"), "faster_whisper": has_module("faster_whisper")}

    tio.load_env([str(ROOT)])
    env = os.environ.get
    keys = {k: bool((env(k) or "").strip()) for k in
            ("GEMINI_API_KEY", "GROQ_API_KEY", "OPENAI_API_KEY", "RAWCUT_API_KEY", "RAWCUT_STT_API_KEY")}
    keys["GEMINI_API_KEY"] = keys["GEMINI_API_KEY"] or bool((env("GOOGLE_API_KEY") or "").strip())
    engine_installed = (ROOT / "engine" / "node_modules").is_dir()
    py_ok = sys.version_info[:2] >= MIN_PYTHON

    problems, steps = [], []
    if not py_ok:
        problems.append(f"Python {platform.python_version()} is too old (need {MIN_PYTHON[0]}.{MIN_PYTHON[1]}+).")
    if not (ff_ok and fp_ok):
        problems.append("ffmpeg/ffprobe missing.")
        steps.append({"win32": "winget install Gyan.FFmpeg", "darwin": "brew install ffmpeg"}.get(
            sys.platform, "sudo apt install ffmpeg"))
    elif ff_major and ff_major < MIN_FFMPEG:
        problems.append(f"ffmpeg {ff_major} is old (need {MIN_FFMPEG}+; 7+ recommended).")
    if not node_ok or (node_major and node_major < MIN_NODE):
        problems.append(f"Node.js {MIN_NODE}+ missing (needed for Remotion motion graphics).")
        steps.append("Install Node.js LTS from https://nodejs.org")
    if not pkgs["numpy"] or not pkgs["Pillow"]:
        steps.append("pip install -r requirements.txt")
    if node_ok and not engine_installed:
        steps.append("cd engine && npm install")

    plan = transcription_plan(hw, strong_cpu, pkgs["faster_whisper"], keys, agent_hears)
    ready = [s for s in plan if s["status"] == "ready" and s["id"] != "file"]
    best = ready[0] if ready else next((s for s in plan if s["status"] == "install"), plan[0])
    can_time_speech = bool(ready)
    base_ok = py_ok and ff_ok and fp_ok and pkgs["numpy"]
    readiness = {
        "skills_only": True,
        "motion_graphics": bool(node_ok and npm_ok and ff_ok and engine_installed),
        "raw_cut_audio": base_ok,
        "raw_cut_video": base_ok and pkgs["Pillow"],
        "speech_timing": best["id"] if can_time_speech else None,
    }
    if not can_time_speech:
        if best["status"] == "install":
            steps.append(best["how"])
        steps.append("Pick one transcription option below (a free key takes 1 minute), or bring a timed transcript file.")
    elif best["id"] == "local_cpu":
        steps.append("Optional upgrade: a FREE GEMINI_API_KEY or GROQ_API_KEY is faster and better on Bangla than CPU Whisper.")

    if not can_time_speech:
        hw_word = {"nvidia": "this PC has an NVIDIA GPU", "apple": "this Mac is fast enough"}.get(
            hw, "this PC is CPU-only" + ("" if strong_cpu else " and modest, so local Whisper would be very slow"))
        message = (f"I can edit your video, but I need timed speech first. {hw_word.capitalize()}"
                   + (", and my own model cannot listen to audio" if agent_hears == "no" else "")
                   + ". The easiest fix: get a FREE Gemini key (aistudio.google.com) or a FREE Groq key "
                     "(console.groq.com) and put it in .env. Or give me any subtitle/transcript file with times "
                     "(.srt, .vtt, .json, timestamped .txt) and I will use that.")
    else:
        message = f"Speech timing will use: {best['what']} ({best['cost']})."
        if best["id"] == "local_cpu":
            message += " It works but is slow on long or Bangla recordings; a free Gemini or Groq key is the faster upgrade."

    return {
        "os": f"{platform.system()} {platform.release()}",
        "python": platform.python_version(),
        "cpu_cores": cpu,
        "ram_gb": ram,
        "gpu": {"kind": hw, "detail": hw_detail},
        "hardware_class": "gpu" if hw == "nvidia" else ("strong_cpu" if strong_cpu else "weak_cpu"),
        "tools": {
            "ffmpeg": {"installed": ff_ok, "major": ff_major, "detail": ff_ver},
            "ffprobe": {"installed": fp_ok},
            "node": {"installed": node_ok, "major": node_major, "detail": node_ver},
            "npm": {"installed": npm_ok, "detail": npm_ver},
        },
        "python_packages": pkgs,
        "remotion_engine_installed": engine_installed,
        "api_keys_configured": keys,
        "agent_hears_audio": agent_hears,
        "readiness": readiness,
        "transcription_plan": plan,
        "problems": problems,
        "next_steps": steps,
        "message_for_user": message,
    }


# ----------------------------------------------------------------------------- output
def print_human_report(r: dict) -> None:
    ok = lambda b: "OK " if b else "-- "
    t = r["tools"]
    print("=== Agent Video Editor: Setup Doctor ===")
    print(f"Machine : {r['os']} | Python {r['python']} | {r['cpu_cores']} cores | {r['ram_gb']} GB RAM | {r['gpu']['detail']}")
    print(f"Class   : {r['hardware_class']}")
    print("")
    print("Tools")
    print(f"  {ok(t['ffmpeg']['installed'])} ffmpeg {t['ffmpeg']['major'] or ''}   {ok(t['ffprobe']['installed'])} ffprobe   "
          f"{ok(t['node']['installed'])} node {t['node']['major'] or ''}   {ok(t['npm']['installed'])} npm   "
          f"{ok(r['remotion_engine_installed'])} engine/node_modules")
    p = r["python_packages"]
    print(f"  {ok(p['numpy'])} numpy   {ok(p['Pillow'])} Pillow (video mode)   {ok(p['faster_whisper'])} faster-whisper (optional)")
    print("Keys (set / not set only)")
    print("  " + "   ".join(f"{ok(v)} {k}" for k, v in r["api_keys_configured"].items()))
    print("")
    rd = r["readiness"]
    print("Ready for")
    print(f"  {ok(rd['skills_only'])} using the skills in any agent")
    print(f"  {ok(rd['motion_graphics'])} motion graphics / reels / ads (Remotion)")
    print(f"  {ok(rd['raw_cut_audio'])} raw-cut audio mode   {ok(rd['raw_cut_video'])} raw-cut video mode")
    print(f"  {ok(bool(rd['speech_timing']))} speech timing" + (f" via {rd['speech_timing']}" if rd["speech_timing"] else ""))
    print("")
    print(f"Transcription plan (agent can hear audio: {r['agent_hears_audio']})")
    for i, s in enumerate(r["transcription_plan"], 1):
        print(f"  {i}. [{s['status']:<7}] {s['what']} ({s['cost']})")
        print(f"       {s['how']}" + (f"  - {s['note']}" if s["note"] else ""))
    if r["problems"]:
        print("")
        print("Problems")
        for x in r["problems"]:
            print(f"  ! {x}")
    if r["next_steps"]:
        print("")
        print("Next steps")
        for x in r["next_steps"]:
            print(f"  > {x}")
    print("")
    print("Tell the user: " + r["message_for_user"])


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Check machine readiness and pick a transcription plan.")
    p.add_argument("--json", action="store_true", help="structured output for AI agents")
    p.add_argument("--agent-hears", choices=("yes", "no", "unknown"), default="unknown",
                   help="can the running agent's model take audio input directly?")
    a = p.parse_args(argv)
    report = collect_report(a.agent_hears)
    if a.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print_human_report(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
