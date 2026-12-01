# Contributing to Agent Video Editor

Thanks for helping improve **Agent Video Editor**.

## Core Rules (Keep the Repository Clean and Asset-Free)
1. **No binary media assets:** Never commit `.mp4`, `.mp3`, `.wav`, `.png`, `.jpg`, `.svg`, `.ttf`, or personal recordings and logos. Keep contributions strictly code, scripts, and markdown documentation.
2. **Keep skills portable:** Every skill inside `skills/<skill-name>/` should include valid `SKILL.md` frontmatter and zero hardcoded personal paths.
3. **Security hygiene:** Never use `shell=True`, never print or log secrets, and validate file paths and URLs safely.
4. **Verify before opening a PR:**
   ```bash
   pip install -r requirements.txt -r requirements-dev.txt
   python scripts/check_repo.py
   python -m pytest -q tests
   python scripts/pipeline.py doctor
   cd engine && npm run typecheck
   ```
5. **Vendored copies:** a few files exist twice so each skill works when installed alone. Edit the canonical file and
   copy it over the others; `check_repo.py` lists the pairs and fails when they drift:
   - `skills/raw-cut/scripts/transcript_io.py` -> `skills/raw-clip-motion-editor/scripts/transcript_io.py`
   - `engine/src/shared/Motion.tsx` -> `skills/raw-clip-motion-editor/assets/motion-primitives.tsx`
   - `engine/src/shared/motion-kit.tsx` -> `skills/raw-clip-motion-editor/assets/motion-kit.tsx`

## Adding a New Visual Style
1. Run:
   ```bash
   python scripts/pipeline.py new-style <style_id> --name "<Display Name>" --best-for "topic1,topic2"
   ```
2. Complete `styles/<style_id>/STYLE.md` (keep it brand-free so any creator can adapt it).
3. Tune the generated engine module in `engine/src/styles/` (it is already registered in `index.ts`).
4. If a skill describes the same look in `references/styles/`, link it under `skill_refs` in `styles/registry.json`.

## Adding a New Skill
1. Create `skills/<skill-name>/SKILL.md` with clear YAML frontmatter (`name`, `description`).
2. Put supporting guides under `references/` and executable helpers under `scripts/`.
3. Keep the frontmatter `description` to one plain sentence or two (under 1024 characters): what it does and when to use it.
4. Register the skill in `.claude-plugin/marketplace.json` (its own plugin and the `video-editing-suite` list),
   `pipeline.config.json` and `README.md`. `check_repo.py` fails if the marketplace misses it.
