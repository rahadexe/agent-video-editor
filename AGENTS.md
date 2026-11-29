# AGENTS.md: Agent Video Editor Operating Handbook

Read this file first whenever you open this workspace. For first-time user onboarding, also read [`docs/AGENT_GUIDE.md`](docs/AGENT_GUIDE.md).

This repository is a local, multi-style, self-improving video production pipeline for AI coding agents (Antigravity, Claude Code, Cursor, Codex, and Windsurf). Follow the operating rules below so the workspace stays clean, user assets remain strictly local and private, new visual styles scale cleanly, and user preferences persist across sessions.

---

## 1. First-Time Onboarding and Hardware Check

Whenever a user hands you this repository for the first time (for example after cloning or pasting the GitHub URL):

1. Ask one concise question if their goal is not already clear:
   - Do they want **Motion Graphics / Reels / Ads only** (from clean audio or scripts)?
   - Or do they want the **Full Pipeline** including **Raw Cut** (cleaning pauses, silences, and retakes from raw recordings)?
2. Run the cross-platform diagnostic:
   ```bash
   python scripts/setup_doctor.py
   ```
3. Give the user an honest summary of their machine (OS, CPU/RAM, NVIDIA GPU vs CPU only, FFmpeg, Node.js, Python packages, and Remotion install status).
4. **Adaptive 4-Tier Transcription Check (Required for Raw Cut and Synced Motion Graphics):**
   Accurate timing is required for both raw cutting and voice-synced motion graphics. Never guess timestamps blindly. Always check in this order:
   - **Tier 1 (Native Multimodal Audio First):** Check if you (the running AI agent, such as Antigravity or a multimodal Gemini model) can hear audio directly. If yes, generate transcripts and verify cuts directly with zero Whisper installation and zero extra API keys.
   - **Tier 2 (Local `faster-whisper`):** For text-only agents, check `setup_doctor.py`. On an NVIDIA GPU, `faster-whisper` (`large-v3`) runs fast and accurately offline. On a strong multi-core CPU (8+ cores, 16+ GB RAM), Whisper also works reasonably well for short clips, though it is slower on long videos or Bangla. On low-spec CPUs, warn the user honestly before installing it.
   - **Tier 3 (Free Cloud API Fallback):** When neither native audio nor local Whisper is practical, guide the user to set a free Google AI Studio key (`GEMINI_API_KEY` in `.env`, never printed or committed).
   - **Tier 4 (Last Resort: Any Transcript File or API Key):** If nothing else works (text-only model plus weak PC and no working Whisper), do **not** stall or fake motion graphics timing. Tell the user clearly what the limitation is and ask them either to share **any timed transcript file** (`.srt`, `.vtt`, `.json`, or timestamped `.txt` from any tool) **or** to add a free `GEMINI_API_KEY` so you can immediately sync the edit accurately.
5. Install only the dependencies required for the user's chosen path (`pip install -r requirements.txt` and `cd engine && npm install`), then run `python scripts/pipeline.py doctor`.

---

## 2. Autonomous Operating Rules

1. **Keep the Root Clean:**
   - Raw video or audio goes via `python scripts/pipeline.py ingest-input "<file>"` into `inputs/raw_video/` or `inputs/raw_audio/`.
   - Reusable logos, avatars, thumbnails, SFX, music, icons, fonts, or B-roll go via `python scripts/pipeline.py add-asset "<file>" --category auto --tags "..."` into `engine/public/assets/<category>/`.
   - New projects are scaffolded via `python scripts/pipeline.py new-project <slug> --mode hybrid|pure-audio --style <style_id>`.
   - Outputs are separated strictly into `outputs/video/{clean_cuts,previews,final}/` and `outputs/audio/{clean_cuts,mixes}/`.
   - Never leave loose media or scratch scripts in the repository root.

2. **Reuse-First Local Asset Vault (`engine/public/assets/`):**
   - This repository ships with zero bundled media assets. Every user builds their own local vault (gitignored by default so personal media never leaks to GitHub).
   - Before fetching a logo or asking the user for an asset, search locally first:
     ```bash
     python scripts/pipeline.py find-asset <keyword>
     ```
   - In Remotion code, import helpers from `engine/src/shared/assets.ts` (`brandLogo`, `characterAsset`, `creatorAsset`, `thumbAsset`, `sfxAsset`, `musicAsset`, `iconAsset`, `fontAsset`, `brollAsset`, `projectMedia`).

3. **Multi-Style Design System (`styles/` and `engine/src/styles/`):**
   - Read `styles/registry.json` at project intake and select an active style (`clean_light_studio`, `hybrid_tutorial_studio`, or `warm_editorial_studio`).
   - To add a new style:
     1. Run `python scripts/pipeline.py new-style <style_id> --name "<Display Name>" --best-for "..."`
     2. Document its rules in `styles/<style_id>/STYLE.md`.
     3. Implement its React backdrop and palette tokens in `engine/src/styles/<style_id>.tsx` and register it in `engine/src/styles/index.ts`.

4. **Self-Improvement Loop (Learn Once, Apply Forever):**
   - Whenever the user corrects a visual choice, pacing rule, font, color, audio loudness level, pronunciation fix, or workflow step:
     1. Apply the change to the current video immediately.
     2. Save the permanent rule to the matching canonical file (`styles/<id>/STYLE.md`, the relevant `skills/*/SKILL.md`, `skills/cartesia-bangla-voice/references/word-fixes.md`, or `AGENTS.md`).
     3. Append a concise entry to `CHANGELOG.md`.
   - Over time, the user's local pipeline adapts automatically to their exact creative taste.

5. **Preview Before Final Render and End-of-Task Hygiene Gate:**
   - Never run a heavy 1080p or 4K MP4 render before showing the user a live **Remotion Studio** preview (`cd engine && npm run studio`) or QA spot stills (`engine/scripts/render_still.mjs`).
   - Before finishing any task, run:
     ```bash
     python scripts/pipeline.py sync-assets
     python scripts/pipeline.py doctor
     ```
     and when TypeScript files changed, `npm run typecheck` inside `engine/`. All checks must pass with 0 errors.

---

## 3. Pipeline Architecture

```text
inputs/
  raw_video/<recording>.mp4
  raw_audio/<voiceover>.mp3/.wav
        |
        v
[Stage 1: skills/raw-cut] (Optional if audio is already clean)
  scripts/rawcut.py (Python + FFmpeg)
  Resumable cache -> work/<job_slug>/
        |
        +------------------------------+
        v                              v
outputs/video/clean_cuts/     outputs/audio/clean_cuts/
  <name>_clean.mp4 (Video)      <name>_clean.wav / .mp3 (Audio)
        |                              |
        +--------------+---------------+
                       v
[Stage 2: Motion Editor Skills]
  * 16:9 Tutorials / Explainers : skills/raw-clip-motion-editor/
  * 9:16 Reels / Shorts         : skills/reels-motion-editor/
  * Commercial Promo Ads        : skills/digital-product-ad-editor/
  * Bangla TTS Script Prep      : skills/cartesia-bangla-voice/
  Project metadata -> projects/<project_slug>/
                       |
                       v
[Stage 3: engine/ (Remotion 4)]
  Code   : engine/src/projects/<project_slug>/
  Shared : engine/src/shared/ (Motion.tsx, motion-kit.tsx, assets.ts)
  Styles : engine/src/styles/ (backdrops and palettes)
  Vault  : engine/public/assets/ (local, gitignored)
  Media  : engine/public/media/<project_slug>/ (local, gitignored)
                       |
        +--------------+---------------+
        v                              v
outputs/video/                outputs/audio/
  previews/ (QA drafts)         clean_cuts/ (Stage 1)
  final/    (1080p / 4K)        mixes/      (normalized / SFX / BGM)
```

---

## 4. Command Reference

### Stage 0: Orient and Scaffold
```bash
python scripts/setup_doctor.py
python scripts/pipeline.py status
python scripts/pipeline.py ingest-input "path/to/recording.mp4"
python scripts/pipeline.py new-project my_video --mode pure-audio --style clean_light_studio
```

### Stage 1: Dual-Mode Raw Cut (`skills/raw-cut`)
On Windows PowerShell, set `$env:PYTHONIOENCODING="utf8"` first.
```bash
python skills/raw-cut/scripts/rawcut.py doctor

# Video mode (frame-locked A/V):
python skills/raw-cut/scripts/rawcut.py run "inputs/raw_video/<raw>.mp4" "outputs/video/clean_cuts/<slug>_clean.mp4" "work/<slug>" --mode video

# Audio-only mode (zero video processing, works on .mp3/.wav/.mp4):
python skills/raw-cut/scripts/rawcut.py run "inputs/raw_audio/<raw>.mp3" "outputs/audio/clean_cuts/<slug>_clean.wav" "work/<slug>" --mode audio --also-mp3
```

### Stage 2: Transcript, Activity, and Beat EDL (`skills/raw-clip-motion-editor`)
```bash
python skills/raw-clip-motion-editor/scripts/align_words.py projects/<slug>/sentences.json --out projects/<slug>/transcript.json
python skills/raw-clip-motion-editor/scripts/check_transcript.py projects/<slug>/transcript.json --duration <seconds>

# Screen recordings only (skip for pure audio):
python skills/raw-clip-motion-editor/scripts/analyze_activity.py "outputs/video/clean_cuts/<slug>_clean.mp4" --out projects/<slug>/activity.json
python skills/raw-clip-motion-editor/scripts/segment.py --activity projects/<slug>/activity.json --transcript projects/<slug>/transcript.json --out projects/<slug>/edl.json

# Beat generation and strict validation (must pass with 0 errors, 0 warnings):
python skills/raw-clip-motion-editor/scripts/make_beats.py --edl projects/<slug>/edl.json --transcript projects/<slug>/transcript.json --out projects/<slug>/edl.json
python skills/raw-clip-motion-editor/scripts/make_beats.py --edl projects/<slug>/edl.json --validate --strict
```

### Stage 3 and 4: Remotion Studio, QA Stills, and Final Render (`engine/`)
```bash
cd engine
npm run typecheck
npm run studio
node scripts/render_still.mjs --comp <CompositionId> --frames 15,60,120 --out ../projects/<slug>/qa_stills --scale 0.5

# 1080p master render:
npx remotion render src/index.ts <CompositionId> "../outputs/video/final/<Name>_1080p.mp4" --codec=h264 --crf=16 --pixel-format=yuv420p --image-format=png --audio-bitrate=320k --concurrency=5
```
