# AGENTS.md: Agent Video Editor Operating Handbook

Read this file first whenever you open this workspace. For first-time user onboarding, also read [`docs/AGENT_GUIDE.md`](docs/AGENT_GUIDE.md).

This repository is a local, multi-style, self-improving video production pipeline for AI coding agents (Antigravity, Claude Code, Cursor, Codex, and Windsurf). Follow the operating rules below so the workspace stays clean, user assets remain strictly local and private, new visual styles scale cleanly, and user preferences persist across sessions.

---

## 1. First-Time Onboarding and Hardware Check

Whenever a user hands you this repository for the first time (for example after cloning or pasting the GitHub URL):

1. Ask one concise question if their goal is not already clear:
   - Do they want **Motion Graphics / Reels / Ads only** (from clean audio or scripts)?
   - Or do they want the **Full Pipeline** including **Raw Cut** (cleaning pauses, silences, and retakes from raw recordings)?
2. Run the diagnostic and say honestly whether **your own model can take audio input**:
   ```bash
   python scripts/setup_doctor.py --agent-hears yes|no
   ```
   (`--json` gives the same report as structured data.)
3. Relay the doctor's `Tell the user:` line and its ranked **transcription plan** in the user's language. The plan is
   computed for this machine and this agent, best quality first:
   1. **Your own audio input** (if your model hears audio): write the timed transcript yourself, then pass it on with
      `--transcript` (raw-cut) or `align_words.py` (motion editors).
   2. **Free Gemini key** (`GEMINI_API_KEY`, aistudio.google.com): hears retakes, strongest on Bangla.
   3. **Local faster-whisper on an NVIDIA GPU**: free and offline.
   4. **Free Groq key** (`GROQ_API_KEY`, console.groq.com): Whisper large-v3 with word times. The right answer for
      weak or CPU-only PCs.
   5. **faster-whisper on a strong CPU**: works for short clips, slow on long Bangla recordings.
   6. **Paid / custom**: `OPENAI_API_KEY`, or any OpenAI-compatible endpoint (`RAWCUT_STT_*` or `RAWCUT_*`).
   7. **Any timed transcript file** (`.srt`, `.vtt`, `.json`, timestamped `.txt`) from YouTube Studio, CapCut, a phone
      app or anything else. Always works.
4. **Never stall and never invent timings.** If nothing is ready (text-only model, weak PC, no key), say so in one or
   two plain lines and offer the two one-minute fixes: a free Groq or Gemini key in `.env`, or a subtitle file. Keys
   are never printed, logged or committed.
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
   - Styles live in two layers, linked in `styles/registry.json`:
     - **Skill directions** (`skills/<skill>/references/styles/*.md`): portable look-and-feel docs that travel with a skill.
     - **Workspace styles** (`styles/<id>/STYLE.md` + `engine/src/styles/<module>.tsx`): the runnable tokens and backdrop.
     `skill_refs` says which direction a workspace style implements; `skill_only_directions` lists docs-only looks.
   - To add a new style, run `python scripts/pipeline.py new-style <style_id> --name "<Display Name>" --best-for "..."`.
     It writes the spec from the template, scaffolds the engine module, registers it in `engine/src/styles/index.ts`
     and in the registry. Then fill in the spec and tune the palette and backdrop.

4. **Memory: Rules, Recipes and the Brief (Learn Once, Reuse What Worked):**
   The studio remembers in three ways. Pick the one that matches what the user means.

   - **Rules** are one-sentence preferences. Each lives at the narrowest scope that is true:

     | Scope | File | Applies to |
     |---|---|---|
     | `global` | `AGENTS.md` | every video |
     | `skill:<name>` | `skills/<name>/SKILL.md` | every video made with that skill |
     | `style:<id>` | `styles/<id>/STYLE.md` | every video in that look |
     | `recipe:<id>` | `recipes/<id>/RECIPE.md` | every video made like that recipe |
     | `project:<slug>` | `projects/<slug>/PROJECT.md` | this video only |

   - **Recipes** are finished videos frozen for reuse: code snapshot, settings, the exact rules in force, and the
     fixes made on that video ("lessons"). `finalize <slug> --recipe <id>` creates one. Then write its
     `## Signature` in `RECIPE.md`: 3-6 bullets on what makes it work.
   - **The brief** (`projects/<slug>/BRIEF.md`, from `pipeline.py brief <slug>`) merges every rule that applies to
     one video in a fixed order: global, skill, style, recipe, project. **Later sections win a conflict; the user's
     words in the current conversation win over everything.** Read it before building; regenerate it after any
     `learn`.

   **The user never manages memory. You do, without being asked:**
   - Every correction is recorded in the same turn (`learn ... --scope project:<slug>` by default). Never ask
     "should I remember this?"; just say "Saved: ..." in one line.
   - A fix the user already made on another video is **promoted automatically** by `learn`: to the shared style
     when both videos used it, otherwise to `global`. Relay the `PROMOTED` line to the user in one sentence.
   - If `learn` prints `NOTE: a rule ... already says this`, the rule was in the brief and you missed it.
     Re-read `BRIEF.md` and check the rest of the video against it before going on.
   - Briefs refresh themselves after every `learn` and `forget`.
   - `--like` takes a recipe id, `last`, or a project slug. A project that was never finalized is frozen on the
     fly, so "make it like the one from last week" never needs a separate step.

   **What the user says, and what to do:**

   | The user says | Do this |
   |---|---|
   | "Fix this" (about the current video) | Fix it, then `learn "<rule>" --scope project:<slug>` |
   | "Always do it this way" / "never do that again" | Fix it, then `learn` at `global`, or the `style:`/`skill:` it belongs to. Ask once if the scope is unclear. |
   | "This one is final" / "perfect, done" | `finalize <slug> --recipe <id>`, write the Signature, then ask which lessons should apply to every video and promote them with `learn --scope global|style:|skill:` |
   | "Make the next one like that one" | `new-project <slug> --like <id>` (recipe + its lessons + everything learned since) |
   | "Exactly like that one, don't change anything" | `new-project <slug> --like <id> --exact` (frozen rules; newer ones are listed as "Not applied") |
   | "Like that one, but in a different look" | `new-project <slug> --like <id> --style <other>` |
   | "A new look" | `new-style ...` (see rule 3), or reuse a skill direction linked in `styles/registry.json` |
   | "Forget that rule" / changed their mind | `learn --forget "<text>" --scope <scope>` |
   | "Make it like video X" (X never finalized) | `new-project <slug> --like X` (freezes X on the fly) |
   | "Like the last one" | `new-project <slug> --like last` |

   Pronunciation fixes go in `skills/cartesia-bangla-voice/references/word-fixes.md`.
   At the start of every task: `pipeline.py status`, then `pipeline.py brief <slug>` and follow it.

5. **Preview Before Final Render and End-of-Task Hygiene Gate:**
   - Never run a heavy 1080p or 4K MP4 render before showing the user a live **Remotion Studio** preview (`cd engine && npm run studio`) or QA spot stills (`engine/scripts/render_still.mjs`).
   - Before finishing any task, run:
     ```bash
     python scripts/pipeline.py sync-assets
     python scripts/pipeline.py doctor
     ```
     and when TypeScript files changed, `npm run typecheck` inside `engine/`. When you changed code in `scripts/` or
     `skills/`, also run `python scripts/check_repo.py` and `python -m pytest -q tests`. All checks must pass.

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

# No key / no GPU: use a timed transcript (yours or the user's)
python skills/raw-cut/scripts/rawcut.py run "inputs/raw_audio/<raw>.mp3" "outputs/audio/clean_cuts/<slug>_clean.wav" "work/<slug>" --mode audio --transcript "inputs/raw_audio/<raw>.srt"
```

### Stage 2: Transcript, Activity, and Beat EDL (`skills/raw-clip-motion-editor`)
```bash
# Get word timings one of three ways:
python skills/raw-clip-motion-editor/scripts/transcript_io.py stt <voice.wav> --out projects/<slug>/transcript.json --lang bn   # Groq / OpenAI / custom key
python skills/raw-clip-motion-editor/scripts/transcript_io.py import <subs.srt> --out projects/<slug>/transcript.json           # any subtitle file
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
