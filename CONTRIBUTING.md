# Contributing to Agent Video Editor

Thanks for helping improve **Agent Video Editor**.

## Core Rules (Keep the Repository Clean and Asset-Free)
1. **No binary media assets:** Never commit `.mp4`, `.mp3`, `.wav`, `.png`, `.jpg`, `.svg`, `.ttf`, or personal recordings and logos. Keep contributions strictly code, scripts, and markdown documentation.
2. **Keep skills portable:** Every skill inside `skills/<skill-name>/` should include valid `SKILL.md` frontmatter and zero hardcoded personal paths.
3. **Security hygiene:** Never use `shell=True`, never print or log secrets, and validate file paths and URLs safely.
4. **Verify before opening a PR:**
   ```bash
   python scripts/pipeline.py doctor
   python scripts/setup_doctor.py
   cd engine && npm run typecheck
   ```

## Adding a New Visual Style
1. Run:
   ```bash
   python scripts/pipeline.py new-style <style_id> --name "<Display Name>" --best-for "topic1,topic2"
   ```
2. Complete `styles/<style_id>/STYLE.md` (keep it brand-free so any creator can adapt it).
3. Add the matching React theme module in `engine/src/styles/<style_id>.tsx` and register it in `engine/src/styles/index.ts`.

## Adding a New Skill
1. Create `skills/<skill-name>/SKILL.md` with clear YAML frontmatter (`name`, `description`).
2. Put supporting guides under `references/` and executable helpers under `scripts/`.
3. Register the skill in `.claude-plugin/marketplace.json`, `pipeline.config.json`, and `README.md`.
