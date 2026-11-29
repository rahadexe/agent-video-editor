# Agent Video Editor

[![CI](https://github.com/rahadexe/agent-video-editor/actions/workflows/ci.yml/badge.svg)](https://github.com/rahadexe/agent-video-editor/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Agent Skills](https://img.shields.io/badge/Skills-4_Video_%2B_1_Voice_Helper-10B981.svg)](#included-agent-skills)
[![Remotion](https://img.shields.io/badge/Remotion-4.0.547-1E6FB8.svg)](engine/package.json)
[![Asset Free](https://img.shields.io/badge/Bundled_Media-0_Files_(BYO)-0F172A.svg)](#security-and-privacy)

Turn any AI coding agent (Antigravity, Claude Code, Cursor, Codex, or Windsurf) into a local, self-improving video editing studio.

Agent Video Editor combines dual-mode raw take cutting (Python + FFmpeg), beat-synced motion graphics editing, a multi-style Remotion 4 render engine, and a local Asset Vault into one lightweight, asset-free repository.

---

## Easiest Way to Start: Hand This Repo to Your AI Agent

You do not need to configure everything manually. Copy this repository URL and paste the prompt below into **Antigravity**, **Claude Code**, **Cursor**, **Codex**, or **Windsurf**:

```text
Clone https://github.com/rahadexe/agent-video-editor and read docs/AGENT_GUIDE.md and AGENTS.md.
Run scripts/setup_doctor.py, tell me honestly what my machine supports (including whether your own model can handle audio transcription directly without Whisper), and set up only what I need for my video editing workflow.
```

Your agent will inspect your machine (OS, FFmpeg, Node.js, Python, GPU vs CPU, and native audio capability), explain your options clearly, and finish the setup automatically.

---

## Choose Your Setup Path

### Path 1: Install Skills Only (Recommended if you only want the editing skills)

Every skill in `skills/` works standalone without cloning the full studio.

#### Universal 1-Command Install (Claude Code, Antigravity, Cursor, Codex, Windsurf)
```bash
# Interactive installer: choose all 5 skills or pick specific ones
npx skills add rahadexe/agent-video-editor

# Or install a single skill directly
npx skills add rahadexe/agent-video-editor --skill raw-cut
npx skills add rahadexe/agent-video-editor --skill reels-motion-editor
npx skills add rahadexe/agent-video-editor --skill raw-clip-motion-editor
npx skills add rahadexe/agent-video-editor --skill digital-product-ad-editor
npx skills add rahadexe/agent-video-editor --skill cartesia-bangla-voice
```

#### Claude Code Plugin Marketplace
Inside Claude Code, add this repository as a marketplace:
```text
/plugin marketplace add rahadexe/agent-video-editor
```

#### Manual Copy (Zero CLI Required)
Copy any folder from [`skills/`](skills/) directly into your agent's skills directory:
- **Claude Code:** `~/.claude/skills/<skill-name>/`
- **Antigravity:** `~/.gemini/config/skills/<skill-name>/`
- **Cursor / Universal:** `.agents/skills/<skill-name>/` or `~/.cursor/skills/<skill-name>/`

---

### Path 2: Motion Graphics, Reels, and Ads Only

If you already have clean voiceovers and only want Remotion motion graphics (no raw take cutting):
- **Required:** Node.js 18+, FFmpeg, Remotion (`cd engine && npm install`), and a timed transcript (handled natively by multimodal agents, or via Whisper, free Gemini API, or any timed transcript file like `.srt`, `.vtt`, `.json`, or timestamped `.txt`).
- Load `reels-motion-editor`, `digital-product-ad-editor`, or `raw-clip-motion-editor` (Pure Audio mode) and preview live in Remotion Studio.

---

### Path 3: Full Local Studio Pipeline (Raw Cut + Motion Graphics + Asset Vault)

Clone or fork the full workspace for end-to-end production:

```bash
git clone https://github.com/rahadexe/agent-video-editor.git
cd agent-video-editor

# 1. Inspect hardware and tool readiness first
python scripts/setup_doctor.py

# 2. Install Python dependencies (raw-cut, screen activity, beat validation)
pip install -r requirements.txt

# 3. Install Remotion 4 engine dependencies
cd engine && npm install && cd ..

# 4. Optional: configure environment variables (only if needed for API transcription)
cp .env.example .env

# 5. Verify workspace health and launch the zero-asset Starter Demo
python scripts/pipeline.py doctor
cd engine
npm run typecheck
npm run studio
```

Remotion Studio opens with two built-in zero-asset demo compositions (`StarterDemo16x9` and `StarterDemo9x16`) so you can verify rendering immediately.

---

## Smart 4-Tier Transcription Strategy

Both raw cutting and voice-synced motion graphics rely on accurate word timing. Your agent checks your setup in this exact order and tells you honestly what works best on your machine:

| Priority | Option | When to Use | Extra Cost / Install |
|---|---|---|---|
| **Tier 1** | **Native Multimodal Audio Model** | Running inside an agent with native audio comprehension (such as Antigravity with Gemini) | Zero install, zero API key |
| **Tier 2** | **Local `faster-whisper`** | Text-only agent on a PC with an NVIDIA GPU (fast offline) or a strong multi-core CPU for short clips | `pip install faster-whisper` (free, local) |
| **Tier 3** | **Free Google AI Studio API** | Text-only agent + CPU-only PC (or when high Bangla/multilingual accuracy is needed) | Free `GEMINI_API_KEY` in `.env` |
| **Tier 4 (Fallback)** | **Any Transcript File or API Key** | Last resort when neither your model nor your PC can transcribe: share any timed transcript (`.srt`, `.vtt`, `.json`, or timestamped `.txt`) or add an API key | Zero extra tools required |

If your agent cannot transcribe the voiceover on its own and your machine cannot run Whisper, it will never guess blindly. It will clearly explain the limitation and ask you for any timed transcript file (`.srt`, `.vtt`, `.json`, or timestamped `.txt`) or a free API key so it can still build frame-accurate motion graphics.

Run `python scripts/setup_doctor.py` anytime to see an honest breakdown of your hardware and the best option for your machine.

---

## Included Agent Skills

### Core Video Editing Skills (4)

| Skill | What It Does | Single-Skill Install |
|---|---|---|
| [`raw-cut`](skills/raw-cut/SKILL.md) | Removes silences, long pauses, false starts, retakes, and background voices via Python and FFmpeg (`rawcut.py`). Supports **Audio-Only Mode** (zero video decoding) and **Video Mode** (frame-locked lip-sync). | `npx skills add rahadexe/agent-video-editor --skill raw-cut` |
| [`raw-clip-motion-editor`](skills/raw-clip-motion-editor/SKILL.md) | 16:9 screen tutorials and faceless explainers. Measures on-screen activity (`analyze_activity.py`), aligns word timing, validates beat EDLs (`make_beats.py`), and mixes real screen footage with Remotion motion graphics. | `npx skills add rahadexe/agent-video-editor --skill raw-clip-motion-editor` |
| [`reels-motion-editor`](skills/reels-motion-editor/SKILL.md) | 9:16 vertical Reels, Shorts, and TikToks. Builds floating, text-minimal motion graphics locked to spoken voiceovers with waveform sync and zero repetitive card stacks. | `npx skills add rahadexe/agent-video-editor --skill reels-motion-editor` |
| [`digital-product-ad-editor`](skills/digital-product-ad-editor/SKILL.md) | Commercial 9:16 and 16:9 promo ads for SaaS tools, apps, courses, and digital stores. Enforces frame-0 action hooks, continuous purposeful motion, and boxless official logos. | `npx skills add rahadexe/agent-video-editor --skill digital-product-ad-editor` |

### Bonus Voice Script Helper (1)

| Skill | What It Does | Single-Skill Install |
|---|---|---|
| [`cartesia-bangla-voice`](skills/cartesia-bangla-voice/SKILL.md) | Not a video editing skill: prepares and optimizes Bangla voiceover scripts specifically for Cartesia and AI TTS engines so English brand names, verb endings, numbers, and punctuation pronounce cleanly without glitches. | `npx skills add rahadexe/agent-video-editor --skill cartesia-bangla-voice` |

---

## Starter Visual Styles

The pipeline is not locked to a single look. Three brand-free starter styles are included in [`styles/`](styles/), paired with typed React backdrops in [`engine/src/styles/`](engine/src/styles/):

| Style ID | Visual Direction | Best For |
|---|---|---|
| [`clean_light_studio`](styles/clean_light_studio/STYLE.md) | Luminous ice-white studio canvas, 65% to 85% negative space, floating hero graphics, critically damped glides | Faceless explainers, AI workflows, 9:16 Reels |
| [`hybrid_tutorial_studio`](styles/hybrid_tutorial_studio/STYLE.md) | Real screen recording priority with 12-frame rounded card transitions into clean motion graphics explainers | Software walkthroughs, coding demos, 16:9 tutorials |
| [`warm_editorial_studio`](styles/warm_editorial_studio/STYLE.md) | Warm alabaster paper, subtle drifting dot matrix, boxless logos, diagonal architectural wipes | Commercial ads, product launches, editorial reels |

Create unlimited custom styles with:
```bash
python scripts/pipeline.py new-style dark_cinema --name "Dark Cinema" --best-for "tech,documentary"
```

---

## Self-Improving Workflow

Your fork gets smarter with every video you make:

1. **Persistent Creative Memory:** Whenever you tell your agent *"skip bottom captions"*, *"use pure voiceover without music"*, or *"switch font weight to 700"*, the agent applies it now and records the rule in `styles/<id>/STYLE.md`, `AGENTS.md`, or `CHANGELOG.md`.
2. **Local Reusable Asset Vault:** Every logo, SFX, font, or music track you add via `scripts/pipeline.py add-asset` is auto-categorized and indexed in `engine/public/assets/registry.json` for instant reuse across future videos, while staying gitignored and private.
3. **Preview Before Render:** Agents launch Remotion Studio (`npm run studio`) or render fast QA spot stills (`engine/scripts/render_still.mjs`) so you review frames before exporting final 1080p or 4K MP4 masters.

---

## Example Prompts

- *"Clean-cut my raw voiceover in `inputs/raw_audio/recording.mp3` using `raw-cut` audio mode."*
- *"Clean-cut my talking-head video `inputs/raw_video/demo.mp4` using `raw-cut` video mode."*
- *"Turn `outputs/audio/clean_cuts/recording_clean.wav` into a 9:16 Reel using `reels-motion-editor` and open Remotion Studio."*
- *"Edit my screen recording in `inputs/raw_video/tutorial.mp4` using `raw-clip-motion-editor`."*
- *"Create a 9:16 commercial ad for my SaaS product using `digital-product-ad-editor` in Warm Editorial style."*

---

## Pipeline Flow and CLI Commands

```text
inputs/ (Raw Video or Voiceover)
   |
   v
Stage 1: raw-cut (Optional if audio is already clean)
   |  Removes silences, pauses, false starts, retakes, and background voices
   v
Stage 2: Motion Editor Skills (Transcript, Activity Analysis, Beat EDL)
   |  Builds strictly validated scene plans in projects/<slug>/
   v
Stage 3: Remotion 4 Studio & Render (engine/)
   |  Live preview at localhost:3000 -> QA stills -> 1080p / 4K MP4 in outputs/video/final/
```

Everyday workspace commands:
```bash
python scripts/setup_doctor.py
python scripts/pipeline.py status
python scripts/pipeline.py doctor
python scripts/pipeline.py ingest-input "path/to/recording.mp4"
python scripts/pipeline.py add-asset "path/to/logo.svg" --category auto --tags "brand,ai"
python scripts/pipeline.py find-asset logo
python scripts/pipeline.py sync-assets
python scripts/pipeline.py new-project my_first_video --mode pure-audio --style clean_light_studio
python scripts/pipeline.py new-style my_style --name "My Style" --best-for "explainer,reels"
```

---

## Repository Structure

```text
agent-video-editor/
├── AGENTS.md                  # Autonomous operating handbook (Antigravity, Cursor, Codex)
├── CLAUDE.md                  # Claude Code entry point
├── README.md                  # Complete A-to-Z documentation
├── SECURITY.md                # Security architecture and vulnerability reporting policy
├── CONTRIBUTING.md            # Guidelines for contributing skills and styles
├── LICENSE                    # MIT License
├── pipeline.config.json       # Canonical paths, CLI commands, and render presets
├── requirements.txt           # Python dependencies
├── .env.example               # Optional environment variable template
├── .claude-plugin/
│   └── marketplace.json       # Plugin marketplace manifest for Claude Code and Skills CLI
├── docs/
│   └── AGENT_GUIDE.md         # Zero-friction agent onboarding and self-improvement manual
├── scripts/
│   ├── pipeline.py            # Workspace automation CLI
│   └── setup_doctor.py        # Hardware, tool, and 4-tier transcription diagnostic
├── skills/                    # 5 standalone, portable agent skills
│   ├── raw-cut/
│   ├── raw-clip-motion-editor/
│   ├── reels-motion-editor/
│   ├── digital-product-ad-editor/
│   └── cartesia-bangla-voice/
├── styles/                    # Brand-free multi-style design specs
│   ├── registry.json
│   ├── clean_light_studio/STYLE.md
│   ├── hybrid_tutorial_studio/STYLE.md
│   ├── warm_editorial_studio/STYLE.md
│   └── _template/STYLE.md
├── engine/                    # Shared Remotion 4 render engine (patched 4.0.547)
│   ├── src/
│   │   ├── Root.tsx
│   │   ├── shared/            # Motion.tsx, motion-kit.tsx, assets.ts
│   │   ├── styles/            # React backdrops and palette tokens
│   │   └── projects/starter_demo/
│   ├── public/
│   │   ├── assets/            # Local Reusable Asset Vault (gitignored)
│   │   └── media/             # Active per-project media (gitignored)
│   └── scripts/render_still.mjs
├── inputs/                    # Raw video and audio recordings (gitignored)
├── projects/                  # Per-project transcripts, EDLs, and QA stills (gitignored)
├── work/                      # Stage 1 raw-cut resumable cache (gitignored)
└── outputs/                   # Clean cuts, previews, and final renders (gitignored)
```

---

## Security and Privacy

- **Zero bundled assets:** No personal videos, logos, audio files, fonts, or copyrighted stock are shipped in this repository.
- **Strict `.gitignore` isolation:** User assets, raw inputs, rendered outputs, project workspaces, browser profiles, and `.env` secrets are ignored by default.
- **Hardened scripts:** Safe argument-list subprocess calls (no `shell=True`), path traversal guards in `pipeline.py`, HTTPS-only API URL validation in `rawcut.py`, zero secret logging in `setup_doctor.py`, and patched Remotion dependencies (`4.0.547`).

See [`SECURITY.md`](SECURITY.md) for full details and vulnerability reporting.

## Contributing and License

Contributions for new skills, brand-free visual styles, and reusable motion primitives are welcome. See [`CONTRIBUTING.md`](CONTRIBUTING.md).

Licensed under the [MIT License](LICENSE).
