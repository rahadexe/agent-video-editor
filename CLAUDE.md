# CLAUDE.md: Agent Video Editor

Read [`AGENTS.md`](AGENTS.md) first: it holds every operating rule. First-run onboarding is in
[`docs/AGENT_GUIDE.md`](docs/AGENT_GUIDE.md).

- First setup: `python scripts/setup_doctor.py --agent-hears yes|no` and report the result honestly.
- Every task: `python scripts/pipeline.py status`, then `python scripts/pipeline.py brief <slug>` and follow it.
- When the user corrects something: apply it and, without being asked, `learn "<rule>" --scope project:<slug>`
  (or `global`, `style:<id>`, `skill:<name>` when they say "always"). Repeated fixes promote themselves.
- "This one is final" -> `finalize <slug> --recipe <id>`. "Next one like that" -> `new-project <slug> --like <id>`
  (add `--exact` for "exactly the same"). Full table: AGENTS.md, rule 4.
- Preview in Remotion Studio or QA stills before any full render.
