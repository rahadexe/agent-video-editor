# CLAUDE.md: Agent Video Editor

Read [`AGENTS.md`](AGENTS.md) and [`docs/AGENT_GUIDE.md`](docs/AGENT_GUIDE.md) first for the complete autonomous workflow, 4-tier transcription and SRT fallback, and self-improvement rules.

- On first setup, run `python scripts/setup_doctor.py` and report machine readiness honestly before installing heavy tools.
- On existing workspaces, start with `python scripts/pipeline.py status`.
- Available standalone skills live in `skills/`: `raw-cut`, `raw-clip-motion-editor`, `reels-motion-editor`, `digital-product-ad-editor`, and `cartesia-bangla-voice`.
- Always launch Remotion Studio (`cd engine && npm run studio`) or review QA spot stills before running a final 1080p or 4K MP4 render.
