# Changelog

All notable changes to **Agent Video Editor** are documented in this file.

## [1.1.0] Smarter setup, tests and self-improvement

### Added
- `raw-cut` works on any machine: new `stt` engine (Groq free tier, OpenAI, or any OpenAI-compatible
  `/audio/transcriptions` endpoint, chunked with word times) and `--transcript FILE` to cut from any
  `.srt` / `.vtt` / `.json` / timestamped `.txt` with no key and no GPU.
- `transcript_io.py` (stdlib only): import any timed transcript, run speech-to-text, list configured providers.
- `setup_doctor.py --agent-hears yes|no`: hardware class, ranked transcription plan for this machine and agent,
  copy-paste next steps and a plain message for the user.
- `pipeline.py learn`: one command records a preference, deduplicated and logged here, at one of five scopes:
  `global`, `skill:`, `style:`, `recipe:`, `project:`. `learn --list` shows every rule, `learn --forget` removes one.
- Recipes (`scripts/studio_memory.py`): `finalize <slug> --recipe <id>` freezes a finished video (code, settings,
  its fixes as lessons, a snapshot of the rules in force). `new-project <slug> --like <id>` starts the next video
  from it with everything learned since; `--exact` uses the frozen rules only and lists the newer ones it skipped.
- `projects/<slug>/BRIEF.md` (`pipeline.py brief`): every rule that applies to one video, merged in a fixed
  override order. Agents read it before building.
- Memory runs itself: a fix made on a second video is promoted automatically (shared style, else global); a fix
  that repeats a rule already in force is flagged as missed; briefs refresh after every learn/forget;
  `--like` accepts `last` or any project slug (frozen on the fly). Every skill has a "Memory" section so agents
  record fixes without being asked, also outside this workspace.
- `engine/remotion.config.ts` uses an installed Chrome when one exists (fixes `spawn EFTYPE` from a damaged
  headless-shell download on Windows; `CHROME_PATH` overrides). `engine/package-lock.json` is committed and CI
  installs with `npm ci`, so everyone gets the same Remotion version.
- `check_repo.py` blocks personal data (home-folder paths, email addresses, API keys) and a skill without the
  Memory section. Section headings are matched on their own line, so a heading quoted in prose is never edited.
- `pipeline.py new-style` now scaffolds a typed engine module and registers it in `engine/src/styles/index.ts`.
- `scripts/check_repo.py`: vendored copies in sync, skill frontmatter, marketplace, style links, no media.
- Test suite (49 tests: raw-cut end to end on synthetic audio, transcript formats, STT chunk stitching, CLI,
  doctor contract). CI runs it on Linux and Windows and renders a starter still.

### Changed
- Claude Code marketplace uses the documented `skills` layout and adds a `video-editing-suite` bundle.
- Skill descriptions shortened to what each skill does and when to use it.
- Styles: `styles/registry.json` links workspace styles to the skill directions they implement.
- `add-asset` and `ingest-input` refuse to overwrite an existing file unless `--force`.
- `pipeline.py doctor` treats Node.js as optional (only needed for Remotion) and checks style engine modules.
- README, AGENTS.md and AGENT_GUIDE.md rewritten around the actual decision flow, without duplication.

### Fixed
- Windows: every JSON read/write in the motion-editor scripts now uses UTF-8 (Bangla transcripts crashed
  `check_transcript.py`, `make_beats.py`, `segment.py` with the default code page).
- `motion-primitives.tsx` in the skill was an older copy of `Motion.tsx` that loaded missing `thumbs/` images.
- raw-cut no longer requires Pillow in audio mode.

## [1.0.0] Initial Public Release
- Open-sourced the complete asset-free AI agent video editing pipeline.
- Included 5 standalone agent skills: `raw-cut` (dual-mode audio and video), `raw-clip-motion-editor`, `reels-motion-editor`, `digital-product-ad-editor`, and `cartesia-bangla-voice`.
- Added `.claude-plugin/marketplace.json` and full `npx skills add` compatibility for one-command skill installation.
- Added `docs/AGENT_GUIDE.md`, `AGENTS.md`, `CLAUDE.md`, `SECURITY.md`, and cross-platform `scripts/setup_doctor.py` with 4-tier transcription and SRT fallback guidance.
- Shipped 3 brand-free starter visual styles (`clean_light_studio`, `hybrid_tutorial_studio`, `warm_editorial_studio`) plus `_template/STYLE.md`.
- Upgraded Remotion engine dependencies to patched `4.0.547` with zero high or critical vulnerabilities, typed Asset Vault helpers (`assets.ts`), sanitized `Motion.tsx`, cross-platform `render_still.mjs`, and zero-asset `StarterDemo` compositions (`16:9` and `9:16`).
- Hardened `scripts/pipeline.py` against path traversal and `skills/raw-cut/scripts/rawcut.py` with strict HTTPS URL validation and guaranteed temp cleanup.
