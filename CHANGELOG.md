# Changelog

All notable changes to **Agent Video Editor** are documented in this file.

## [1.0.0] Initial Public Release
- Open-sourced the complete asset-free AI agent video editing pipeline.
- Included 5 standalone agent skills: `raw-cut` (dual-mode audio and video), `raw-clip-motion-editor`, `reels-motion-editor`, `digital-product-ad-editor`, and `cartesia-bangla-voice`.
- Added `.claude-plugin/marketplace.json` and full `npx skills add` compatibility for one-command skill installation.
- Added `docs/AGENT_GUIDE.md`, `AGENTS.md`, `CLAUDE.md`, `SECURITY.md`, and cross-platform `scripts/setup_doctor.py` with 4-tier transcription and SRT fallback guidance.
- Shipped 3 brand-free starter visual styles (`clean_light_studio`, `hybrid_tutorial_studio`, `warm_editorial_studio`) plus `_template/STYLE.md`.
- Upgraded Remotion engine dependencies to patched `4.0.547` with zero high or critical vulnerabilities, typed Asset Vault helpers (`assets.ts`), sanitized `Motion.tsx`, cross-platform `render_still.mjs`, and zero-asset `StarterDemo` compositions (`16:9` and `9:16`).
- Hardened `scripts/pipeline.py` against path traversal and `skills/raw-cut/scripts/rawcut.py` with strict HTTPS URL validation and guaranteed temp cleanup.
