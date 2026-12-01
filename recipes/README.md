# recipes/

Finished videos, frozen so the next video can start from them. Your recipes stay local (gitignored), like
`projects/`.

```bash
python scripts/pipeline.py finalize my_video --recipe calm_explainer     # freeze a finished video
python scripts/pipeline.py new-project next_video --like calm_explainer  # same look + everything learned since
python scripts/pipeline.py new-project next_video --like calm_explainer --exact   # exactly as it was
python scripts/pipeline.py recipes                                       # list them
```

Each recipe folder holds:

- `recipe.json`: source video, style, skill, mode, the code file list, the fixes made on that video
  ("lessons") and a snapshot of every rule in force when it was frozen.
- `RECIPE.md`: the **Signature** (what makes it work, written by the agent), the lessons, and rules that apply
  to every video made like this one (`learn "..." --scope recipe:<id>`).
- `src/`: a copy of the video's Remotion code, used as the starting point for the next one.
