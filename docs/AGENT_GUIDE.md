# Agent Setup and Self-Improvement Guide

This guide is written specifically for AI coding agents (Antigravity, Claude Code, Cursor, Codex, Windsurf) when a user shares this GitHub repository and asks you to set up or run Agent Video Editor.

---

## 1. Zero-Friction Onboarding Flow

When a user pastes the repository URL and asks you to set up the pipeline, execute these steps cleanly without overwhelming them:

### Step 1: Identify What the User Actually Needs
Ask briefly (or infer from their prompt) which mode they want:
- **Skills Only:** They just want one or more editing skills installed globally into their agent (`npx skills add <owner>/agent-video-editor` or copying `skills/<name>/`).
- **Motion Graphics / Reels / Ads Only:** They already have clean voiceovers, scripts, or product copy and only want Remotion motion graphics. They do **not** need Whisper or extra transcription API keys if you can read audio directly or they provide a script.
- **Full End-to-End Studio:** They want raw take/silence cutting (`raw-cut`), transcript and beat EDLs, Remotion 1080p/4K rendering, multi-style templates, and a local Asset Vault.

### Step 2: Run the Environment Diagnostic
Clone or open the repository and run:
```bash
python scripts/setup_doctor.py
```
(Or pass `--json` for structured machine-readable output.)

### Step 3: Report Honest Machine Status to the User
Tell the user plainly what you found in 4 to 6 short lines:
- Core tools present vs missing (`Node.js 18+`, `Python 3.10+`, `FFmpeg/FFprobe`).
- Whether `engine/node_modules` is installed yet.
- Hardware status: **NVIDIA GPU available** vs **CPU only**.
- **Transcription readiness based on the 3-tier hierarchy below.**

### Step 4: Apply the 4-Tier Transcription and Flexible Transcript Fallback Chain
Both Raw Cut and voice-synced Motion Graphics need accurate timing. Never guess timestamps blindly, and always check in this exact order:

1. **Tier 1 (Your Own Multimodal Audio Capability First):**
   If you (for example Antigravity or another agent with native audio comprehension) can listen to audio directly, tell the user: *"My model can hear your voiceover directly, so you do not need Whisper or an extra API key for transcription or retake verification."*
2. **Tier 2 (Local `faster-whisper` on GPU or Strong PC):**
   If your agent is text-only, check the hardware report from `setup_doctor.py`:
   - **NVIDIA CUDA GPU:** Recommend `pip install faster-whisper` (fast, free, offline).
   - **Strong Multi-Core CPU (8+ cores, 16+ GB RAM):** Let the user know `faster-whisper` works well on short clips (especially English), though it runs slower on long videos or Bangla.
   - **Low-Spec CPU:** Inform the user honestly that local Whisper will be too slow on their machine.
3. **Tier 3 (Free Cloud API Fallback):**
   If your agent cannot hear audio and local Whisper is unavailable or weak on the user's language, explain how to set a free `GEMINI_API_KEY` from Google AI Studio (`aistudio.google.com`) in `.env` (copied from `.env.example`). Never echo or print any API key to logs.
4. **Tier 4 (Last Resort: Any Transcript File or API Key):**
   If nothing above works (your model cannot process audio AND the user's PC cannot run Whisper reliably), tell the user plainly and helpfully:
   *"I need a timed transcript to sync motion graphics accurately, and right now neither my model nor local transcription can generate it on this setup. You can give me any timed transcript file (`.srt`, `.vtt`, `.json`, or timestamped `.txt` from any tool) or add a free `GEMINI_API_KEY` in `.env`, and I will immediately build the beat-synced edit for you."*

### Step 5: Install Only What Is Needed and Verify
```bash
pip install -r requirements.txt
cd engine && npm install && npm run typecheck
cd ..
python scripts/pipeline.py doctor
```
Confirm `Errors: 0 | Warnings: 0`, then tell the user they can preview the included zero-asset starter demo with `cd engine && npm run studio` or drop their first recording into `inputs/`.

---

## 2. How to Route Each Video Request

| User Request | Primary Skill to Load | Mode / Aspect |
|---|---|---|
| Clean pauses, silences, retakes, or background voices from raw video or audio | `skills/raw-cut/SKILL.md` | `--mode audio` or `--mode video` |
| Edit a 16:9 screen recording tutorial or faceless explainer | `skills/raw-clip-motion-editor/SKILL.md` | 16:9 Hybrid or Pure Audio |
| Create a 9:16 vertical Reel, YouTube Short, or TikTok | `skills/reels-motion-editor/SKILL.md` | 9:16 Vertical (1080x1920) |
| Build a commercial promo ad for a SaaS, app, course, or digital product | `skills/digital-product-ad-editor/SKILL.md` | 9:16 or 16:9 Ad |
| Prepare a Bangla script for Cartesia or AI voice TTS | `skills/cartesia-bangla-voice/SKILL.md` | Text Script Prep |

Always read the target skill's `SKILL.md` and its `references/` files before writing code.

---

## 3. Built-In Self-Improvement Protocol

This pipeline is designed to get better with every project the user creates. Follow this loop automatically:

1. **Capture Style and Craft Preferences:**
   When a user says things like *"do not use bottom captions"*, *"keep voiceover pure with zero BGM"*, *"use Hind Siliguri bold"*, or *"always preview before rendering"*, apply it immediately AND write that rule under `Learned User Preferences` in the active `styles/<style_id>/STYLE.md` (or `AGENTS.md` for global rules).
2. **Capture Pronunciation Fixes:**
   When a TTS voice mispronounces a word, fix it and record it in `skills/cartesia-bangla-voice/references/word-fixes.md`.
3. **Grow the Local Asset Vault Automatically:**
   Whenever the user provides or approves a reusable logo, SFX, font, BGM track, or creator graphic, save it via `python scripts/pipeline.py add-asset "<file>" --category auto --tags "..."` so future projects find it immediately via `find-asset`.
4. **Record Permanent Changes:**
   Append a one-line summary to `CHANGELOG.md` whenever you upgrade a style, skill rule, or pipeline behavior.
5. **Respect Privacy and Git Hygiene:**
   Never remove or bypass `.gitignore` protections for `engine/public/assets/`, `engine/public/media/`, `inputs/`, `outputs/`, `projects/`, `work/`, or `.env`.
