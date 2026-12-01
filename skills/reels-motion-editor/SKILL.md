---
name: reels-motion-editor
description: "Build 9:16 vertical Reels, Shorts and TikToks (1080x1920) in Remotion from a narrated voice-over: picture-first motion graphics locked to the spoken words, minimal on-screen text, pluggable visual styles, and a Remotion Studio preview before any render. Bangla + English. Use for \"reels edit\", \"shorts edit\", \"9:16 video\", \"রিলস বানাও\", \"শর্টস এডিট করো\"."
---

# Reels Motion Editor — Standalone Multi-Style 9:16 Motion Graphics Skill

> **What this skill does:** Turns any narrated voiceover (audio file or audio extracted from a raw video, in Bangla, English, or mixed languages) into a **studio-grade 9:16 vertical motion-graphics Reel / Short (`1080×1920 @ 30 fps`)** built in Remotion — where every second moves with clear visual meaning, unnecessary text is stripped away, and every scene is crafted fresh from the spoken words.
>
> **Portable & Asset-Free:** This skill contains **instructions and craft manuals only** — zero bundled binary assets, zero hardcoded folder paths, and zero lock-in to any external pipeline. Anyone can drop this skill into any AI coding agent and start producing studio-grade 9:16 Reels immediately.

---

## Core Design Philosophy

1. **Multi-Style & Never Locked:**
   - Visual aesthetics live in pluggable style files under `references/styles/` (see `references/styles/INDEX.md`).
   - Currently includes **Style #1: Clean Light Studio Minimal** (`references/styles/clean-light-studio.md`), with clean extensibility for adding new directions anytime (Dark Cinema, Editorial Kinetic, Fintech Emerald, Tech Neon, etc.).
   - Even inside a chosen style, **nothing is a rigid template**. A style defines *light, canvas, color hierarchy, and typography* — NEVER lock hooks or scenes into identical copy-pasted layouts across videos.
2. **Picture First, Minimal-to-Zero Text:**
   - The viewer already hears the voice. Repeating spoken sentences on screen turns motion graphics into noisy slides.
   - Aim for **0 words** whenever motion tells the story clearly, and **1–2 punchy words max** only when a brand name, real price, single-word beat punch, or comment CTA keyword truly adds clarity.
3. **Every Second & Millisecond Moves With Purpose:**
   - Never let a scene sit frozen for `> 1.0 s`. Combine continuous subtle camera push/pull (`1.00 → 1.045`), live audio waveforms, sweeping playheads, drawing Bézier curves, rotating precision dials, and exact millisecond word-synced transitions.
   - Motion must express meaning (cutting, flipping in 3D, collapsing to zero, climbing a chart, streaming layers into a device) — never aimless bouncing or wiggling.

---

## Mandatory Reference Reading Order

Before planning or writing Remotion code, read these references inside this skill:
1. `references/intake-and-assets.md` — **Smart Intake & Autonomous Asset Acquisition**: what to ask the user upfront, and how to source/generate assets autonomously when the user says *"you handle it"*.
2. `references/motion-craft-and-anti-patterns.md` — **Studio Craft & Anti-Pattern Manual**: spacing, hero scale presence, GPU-subpixel `translate3d`, zero SaaS card stacks, zero basic icons, zero top progress bars / bottom captions by default, and pixel-alignment rules.
3. `references/visual-vocabulary.md` — **Non-Locked Visual Building Blocks**: modular 3D, chart, workflow, device, social, and outro ideas to remix freshly per script.
4. `references/styles/INDEX.md` + the active style guide (default: `references/styles/clean-light-studio.md`).

---

## End-to-End 9:16 Production Workflow

### Step 1 — Voice Preparation & Script Inspection
1. **If the user provided a raw video (`.mp4`/`.mov`) or uncut voiceover:**
   - Extract clean `48 kHz` stereo 16-bit PCM WAV audio with `ffmpeg`.
   - If the recording contains long silences, pauses, false starts, or retakes, clean-cut it first (using an installed `raw-cut` audio-only tool if available, or `ffmpeg` loudness/silence trimming).
   - **CRITICAL — Audit the Clean Voiceover by Ear:** If you have audio-reading capability, listen directly to the clean audio (especially for Bangla or mixed-language speech) to guarantee **zero stumbled false starts** and **zero duplicate retakes** remain.
2. **Transcribe & Lock Word Timings:**
   - Produce an accurate sentence & word transcript, best option first: listen directly if your model takes audio; else a speech-to-text key (`transcript_io.py stt`, free Groq tier is ideal on weak PCs) or Whisper `medium`/`large-v3` with the right language code (never `tiny`/`base` for Bangla); else ask the user for any timed subtitle file and convert it with `transcript_io.py import`. `transcript_io.py` ships in the `raw-cut` and `raw-clip-motion-editor` skills. Never invent timings.
   - Measure the **50 ms RMS audio envelope** (via Python `wave` + `numpy`) around every rapid list, punch word, or platform switch so visual hits land on the **exact millisecond** of the spoken syllable.
3. **Identify Every Asset Implied by the Script:**
   - Scan the transcript for every brand, app, tool, website, social platform, creator channel, product, or real price mentioned.

### Step 2 — Smart Single-Batch Asset Intake & Collaboration (Ask Once, Never Block)
Follow `references/intake-and-assets.md`:
- Real brand/creator assets always elevate quality. If the user simply says *"edit this video for me"* (without saying *"don't ask anything"*), ask **ONCE** in a single concise message for what is needed — AND explicitly tell them both options (*"provide what you have for the most authentic result; anything you don't have, just let me know and I will source official assets online or generate/craft them myself"*):
  1. **Specific brand/creator assets mentioned in the script** (e.g., official logo/favicon, YouTube/social channel screenshot or profile photo, custom product images).
  2. **Audio preference:** Untouched clean raw voiceover only (no music/SFX) OR subtle UI SFX / background music?
  3. **Visual direction:** Default style (`Clean Light Studio Minimal`) or a custom visual direction/palette?
  4. **Exact factual details** if ambiguous (e.g., exact subscription price, exact comment keyword, exact channel handle).
- **Autonomous Fallback (If the user says "don't ask / you handle it" or skips assets):**
  - **NEVER stall.** Automatically source crisp official vector SVGs from trusted online sources (e.g., Simple Icons, official brand pages, Wikimedia SVG), generate custom editorial artwork with an image-generation model if available, or craft pure bespoke vector SVG motion visuals directly in Remotion!

### Step 3 — Scene Architecture & Beat Planning
1. Divide the voiceover into distinct **1.5–4.5 s beats** (or continuous multi-phase scenes where one stage transforms smoothly without unmounting/blinking).
2. **Pre-Code Quality Gate (Fix Before Coding):**
   - Is the opening hook structure genuinely fresh (not recycled from an earlier video)?
   - Does every consecutive beat use a different composition and hero object?
   - Are there **zero** repeated top header banners, **zero** stacked white SaaS card decks, **zero** tag-pill spam, and **zero** basic/elementary icons?
   - Is every number/price/handle 100% truthful (never fabricated)?
3. Prepare the audio track (`48 kHz` stereo 16-bit PCM WAV, padded cleanly by ~`150–200 ms` at the tail so the final animation settles without abrupt cut-off):
   - **Pure Raw Voiceover (default when user asks for no music/SFX):** untouched clean cut WAV, zero SFX, zero music.
   - **Voice + Subtle UI SFX (only when requested):** normalize voice to `-16 LUFS`, layer subtle UI SFX (`-18 to -20 dB`, `>= 0.50 s` spacing).

### Step 4 — Build the Remotion Composition (`1080×1920 @ 30 fps`)
1. If no Remotion workspace exists yet, scaffold a clean minimal Remotion project (`npx create-video@latest --blank`) or add a dedicated project folder inside the existing Remotion engine.
2. **Explicit Typography Loading:**
   - For Bangla + English: load `@remotion/google-fonts/HindSiliguri` (`weights: ['500', '600', '700']`, `subsets: ['bengali', 'latin']`) + `@remotion/google-fonts/Inter` (`weights: ['600', '700', '800']`, `subsets: ['latin']`).
   - For other scripts: load the matching clean Google Font explicitly so Chrome renders every ligature/conjunct cleanly.
3. **Motion & Frame Discipline:**
   - **NO top progress bar** and **NO bottom captions** unless explicitly requested.
   - **Clean transitions:** sweep outgoing scene to exact `0.0` opacity over final `5` frames before incoming scene glides in over `7` frames (zero ghosting).
   - **Continuous camera life:** wrap every scene in subtle alternating push-in / pull-back (`1.00 → 1.045`).
   - **GPU-subpixel motion:** animate sliding objects exclusively with `transform: translate3d(...)` (never CSS layout `left`/`top`), and always set `gradientUnits="userSpaceOnUse"` on straight SVG gradient strokes.
4. Run TypeScript check (`npx tsc --noEmit`) — must pass with **0 errors**.

### Step 5 — Visual QA Stills + Environment-Smart Preview & Delivery (NEVER Auto-Render!)
1. Render fast `--scale=0.5` spot stills across every scene and inspect EVERY image visually for:
   - Hero scale presence (no tiny elements floating in empty gaps)
   - Zero collisions, zero lines poking over device screens/bezels, exact Bézier tip lock
   - Crisp typography/conjuncts and truthful numbers
   - Exact cursor click coordinates on interactive buttons
2. **Deliver for Review Based on Environment (Do NOT auto-render final MP4 before approval):**
   - **Local / CLI Agent (Antigravity, Claude Code, Cursor, Codex):** Launch **Live Remotion Studio (`npx remotion studio src/index.ts`)** so the user can scrub frame-by-frame and request instant HMR tweaks before rendering.
   - **Web / Cloud Chat Agent (Claude Web, ChatGPT Web, etc. with no live localhost):** Do **NOT** render a heavy MP4 inside the cloud sandbox; package the complete ready-to-run **Remotion project as a `.zip` file** (with `npm install && npx remotion studio src/index.ts` quick-start) so the user can preview, tweak, and render on their own machine.

### Step 6 — Final Master Render & Verification
1. **Stop any running Remotion Studio server first** so all CPU cores are free.
2. Render the final `1080×1920 @ 30 fps` master MP4 (on Windows pass `--browser-executable` if needed):
   - **1080p Master (Zero Gradient Banding):**
     `npx remotion render src/index.ts <CompositionId> "<output>_9x16_1080p.mp4" --codec=h264 --crf=16 --pixel-format=yuv420p --image-format=png --audio-bitrate=320k --concurrency=5`
   - **4K Vertical UHD (`2160×3840`):** add `--scale=2 --concurrency=4`.
3. Verify the final MP4 with `ffprobe` (resolution `1080×1920`, `30 fps`, clean H.264 + 48 kHz stereo AAC audio, exact duration) and deliver a concise summary with the output file path.

## Memory: Record Fixes Without Being Asked

- **Before you start**, read the rules that already apply. In an Agent Video Editor workspace
  (`scripts/pipeline.py` exists): `python scripts/pipeline.py brief <slug>`, then follow
  `projects/<slug>/BRIEF.md`. Anywhere else: the "Learned User Preferences" list in the project's `AGENTS.md`
  or `CLAUDE.md`.
- **Every time the user corrects something**, fix it and record it in the same turn. Never ask "should I
  remember this?" and never wait to be told to.
  - Workspace: `python scripts/pipeline.py learn "<rule>" --scope project:<slug>`. Use `global`,
    `style:<id>` or `skill:reels-motion-editor` instead when the user says "always" or "never". A fix the user already made
    on another video is promoted to a wider scope automatically, so they never have to ask twice.
  - Anywhere else: add `- <rule> (YYYY-MM-DD)` under a `Learned User Preferences` heading in the project's
    `AGENTS.md` (create the heading if it is missing).
- Write each rule as one sentence that says what to do, with the concrete value (`-16 LUFS`, `weight 800`,
  `frame 0`), so the next video can be checked against it. Tell the user in one line: "Saved: ...".
