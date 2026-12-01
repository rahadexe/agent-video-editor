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

### Step 2: Run the Diagnostic
```bash
python scripts/setup_doctor.py --agent-hears yes   # or: no, if your model cannot take audio input
```
Be honest about `--agent-hears`: claiming audio input you do not have produces invented timings.

### Step 3: Report Honestly, in 4 to 6 Short Lines
Machine class (GPU / strong CPU / weak CPU), what is missing, which workflows are ready, and the doctor's
`Tell the user:` line. Do not paste the whole report.

### Step 4: Follow the Transcription Plan
The doctor ranks the options for this machine and this agent (full order in [`AGENTS.md`](../AGENTS.md), section 1).
If the top option needs a key, offer the free ones first: **Groq** (console.groq.com, best for weak PCs) or
**Gemini** (aistudio.google.com, best for retakes and Bangla). If the user has no key and you cannot hear audio, ask
for any subtitle file with times. Never invent timestamps.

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

Every correction the user gives becomes a rule at the narrowest true scope, so the next video starts smarter:

```bash
python scripts/pipeline.py learn "<rule>" --scope global|skill:<name>|style:<id>|recipe:<id>|project:<slug>
python scripts/pipeline.py brief <slug>      # read projects/<slug>/BRIEF.md before building
```

Finished videos become recipes: `finalize <slug> --recipe <id>`. The next video starts with
`new-project <slug> --like <id>` (recipe plus newer rules) or `--like <id> --exact` (frozen rules only).
The table that maps what the user says to the right command is in [`AGENTS.md`](../AGENTS.md), rule 4.

Also: pronunciation fixes go in `skills/cartesia-bangla-voice/references/word-fixes.md`; reusable media goes in the
vault with `add-asset`; never weaken the `.gitignore` protections for `engine/public/assets/`, `engine/public/media/`,
`inputs/`, `outputs/`, `projects/`, `work/` or `.env`. Full rules: [`AGENTS.md`](../AGENTS.md).
