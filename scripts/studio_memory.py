"""
studio_memory.py: how the studio remembers, freezes and reuses what worked.

Three ideas, one compiled brief per video:

  RULES     One-sentence preferences, stored as bullets under "## Learned User Preferences" in the file
            that owns their scope. Every rule carries the date it was learned.
              global          AGENTS.md                       every video
              skill:<name>    skills/<name>/SKILL.md          every video made with that skill
              style:<id>      styles/<id>/STYLE.md            every video in that look
              recipe:<id>     recipes/<id>/RECIPE.md          every video made "like" that recipe
              project:<slug>  projects/<slug>/PROJECT.md      this video only (fixes in progress)

  RECIPES   A finished video frozen as a reusable starting point: its code, its settings, the exact rules
            in force when it was finished, and the fixes made on it ("lessons").
              finalize <slug> --recipe <id>       freeze a finished video
              new-project <slug> --like <id>      start the next one from it
                default ("improved")  recipe + its lessons + every rule learned since   -> same, but better
                --exact               the frozen rules only; newer rules are listed, not applied -> same as that one

  BRIEF     projects/<slug>/BRIEF.md: every rule that applies to this video, merged in a fixed order
            (global -> skill -> style -> recipe -> project). Later sections win a conflict; the user's request
            in the current conversation wins over all of it. The agent reads this one file before building.

The user never has to manage any of this:
  - a fix learned for one video that was already made on another video is PROMOTED automatically
    (to the shared style when both videos used it, otherwise to global), so nobody asks twice;
  - a fix that repeats a rule already in force is flagged (the agent missed it; nothing new is stored);
  - every open project's BRIEF.md is refreshed after each learn / forget;
  - --like accepts a recipe id, "last", or the slug of any project (finalized on the fly if needed).
"""
from __future__ import annotations

import datetime
import json
import re
import shutil
from dataclasses import dataclass
from pathlib import Path

HEADING = "## Learned User Preferences"
LESSONS = "## Lessons From The Source Video"
SIGNATURE = "## Signature"
GENERAL_KINDS = ("global", "skill", "style")
DATE_RE = re.compile(r"\s*\((\d{4}-\d{2}-\d{2})\)\s*$")
CODE_EXTS = {".tsx", ".ts", ".jsx", ".js", ".json", ".css", ".md"}
DEFAULT_SKILL_BY_MODE = {"hybrid_screen_tutorial": "raw-clip-motion-editor",
                         "pure_audio_motion_graphics": "raw-clip-motion-editor"}


class StudioError(Exception):
    """A user-facing error (bad scope, unknown recipe, ...)."""


@dataclass
class Rule:
    scope: str
    text: str
    date: str = ""  # YYYY-MM-DD, empty for hand-written rules

    def as_dict(self) -> dict:
        return {"scope": self.scope, "text": self.text, "date": self.date}

    @property
    def kind(self) -> str:
        return self.scope.split(":", 1)[0]


def today() -> str:
    return datetime.date.today().isoformat()


WORD_RE = re.compile(r"\w+", re.U)
STOP = {"the", "a", "an", "and", "or", "of", "to", "in", "on", "at", "for", "with", "is", "are", "be", "it",
        "this", "that", "every", "always", "never", "should", "must", "use", "make", "do", "not", "no"}


def words(text: str) -> set[str]:
    return {w for w in WORD_RE.findall(text.lower()) if w not in STOP and len(w) > 1}


def similar(a: str, b: str) -> bool:
    """Same fix in other words? Word-overlap test that works for English, Bangla and mixed text."""
    wa, wb = words(a), words(b)
    if not wa or not wb:
        return a.strip().lower() == b.strip().lower()
    inter = len(wa & wb)
    contained = min(len(wa), len(wb)) >= 3 and inter / min(len(wa), len(wb)) >= 0.8
    return inter / len(wa | wb) >= 0.5 or contained


@dataclass
class Learned:
    added: bool
    path: Path
    promoted_to: str = ""          # scope the rule was promoted to, if it repeated across videos
    seen_in: tuple = ()            # other videos where the same fix was made
    already: str = ""              # scope of a rule already in force that says the same thing
    refreshed: tuple = ()          # project briefs refreshed


# ----------------------------------------------------------------------------- markdown sections
def heading_end(text: str, heading: str) -> int:
    """Index just after `heading` when it stands on its own line (-1 if absent). A heading quoted in prose,
    like `## Learned User Preferences` inside a sentence, is not a section."""
    m = re.search(rf"^{re.escape(heading)}[ \t]*$", text, re.M)
    return m.end() if m else -1


def section(text: str, heading: str) -> str:
    start = heading_end(text, heading)
    if start < 0:
        return ""
    nxt = re.search(r"^## ", text[start:], re.M)
    return text[start:start + nxt.start()] if nxt else text[start:]


def replace_section(text: str, heading: str, body: str) -> str:
    """Set the body of `heading` (created at the end if missing)."""
    body = body.strip("\n")
    start = heading_end(text, heading)
    if start < 0:
        return text.rstrip("\n") + f"\n\n{heading}\n{body}\n"
    nxt = re.search(r"^## ", text[start:], re.M)
    end = start + nxt.start() if nxt else len(text)
    return text[:start] + "\n" + body + "\n" + ("\n" if nxt else "") + text[end:]


def bullets(text: str, heading: str) -> list[str]:
    return [ln[2:].strip() for ln in section(text, heading).splitlines()
            if ln.startswith("- ") and not ln.startswith("- *(")]


def parse_rule(scope: str, bullet: str) -> Rule:
    m = DATE_RE.search(bullet)
    return Rule(scope, DATE_RE.sub("", bullet).strip(), m.group(1) if m else "")


def append_bullet(path: Path, heading: str, line: str, key: str | None = None) -> bool:
    """Add `- line` under heading unless `key` (default line) is already there (case-insensitive)."""
    text = path.read_text(encoding="utf-8")
    needle = (key or line).strip().lower()
    existing = [b.lower() for b in bullets(text, heading)]
    if any(needle in b for b in existing):
        return False
    kept = [ln for ln in section(text, heading).splitlines() if ln.strip() and not ln.startswith("- *(")]
    path.write_text(replace_section(text, heading, "\n".join(kept + [f"- {line}"])), encoding="utf-8", newline="\n")
    return True


# ----------------------------------------------------------------------------- the studio
class Studio:
    def __init__(self, root: Path):
        self.root = Path(root)
        self.recipes_dir = self.root / "recipes"
        self.projects_dir = self.root / "projects"
        self.registry_path = self.projects_dir / "registry.json"
        self.config_path = self.root / "pipeline.config.json"
        self.changelog = self.root / "CHANGELOG.md"

    # -- registries
    def _load(self, path: Path, default):
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default

    def _save(self, path: Path, data) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    def projects(self) -> dict:
        legacy = self._load(self.config_path, {}).get("projects", {}) if self.config_path.exists() else {}
        return {**legacy, **self._load(self.registry_path, {"projects": {}}).get("projects", {})}

    def project(self, slug: str) -> dict:
        proj = self.projects().get(slug)
        if proj is None:
            raise StudioError(f"Unknown project '{slug}'. Create it with new-project first.")
        return proj

    def update_project(self, slug: str, **fields) -> None:
        reg = self._load(self.registry_path, {"projects": {}})
        entry = reg.setdefault("projects", {}).get(slug) or dict(self.projects().get(slug, {}))
        entry.update(fields)
        reg["projects"][slug] = entry
        self._save(self.registry_path, reg)

    def recipe(self, rid: str) -> dict:
        path = self.recipes_dir / rid / "recipe.json"
        if not path.exists():
            have = ", ".join(sorted(p.parent.name for p in self.recipes_dir.glob("*/recipe.json"))) or "none yet"
            raise StudioError(f"Unknown recipe '{rid}' (available: {have}). Freeze a finished video with finalize.")
        return json.loads(path.read_text(encoding="utf-8"))

    def recipes(self) -> list[dict]:
        return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(self.recipes_dir.glob("*/recipe.json"))]

    # -- scopes
    def scope_file(self, scope: str, create: bool = False) -> Path:
        if scope == "global":
            return self.root / "AGENTS.md"
        kind, _, name = scope.partition(":")
        name = name.strip()
        files = {"skill": self.root / "skills" / name / "SKILL.md",
                 "style": self.root / "styles" / name / "STYLE.md",
                 "recipe": self.recipes_dir / name / "RECIPE.md",
                 "project": self.projects_dir / name / "PROJECT.md"}
        if kind not in files or not name:
            raise StudioError("--scope must be global, skill:<name>, style:<id>, recipe:<id> or project:<slug>.")
        path = files[kind]
        if kind == "project" and not path.exists() and create:
            self.project(name)  # must be a registered project
            self.write_project_md(name)
        if not path.exists():
            raise StudioError(f"Nothing to attach the rule to: {path.relative_to(self.root).as_posix()} does not exist.")
        return path

    def rules(self, scope: str) -> list[Rule]:
        try:
            path = self.scope_file(scope)
        except StudioError:
            return []
        return [parse_rule(scope, b) for b in bullets(path.read_text(encoding="utf-8"), HEADING)]

    def all_scopes(self) -> list[str]:
        scopes = ["global"]
        scopes += [f"skill:{p.parent.name}" for p in sorted((self.root / "skills").glob("*/SKILL.md"))]
        scopes += [f"style:{p.parent.name}" for p in sorted((self.root / "styles").glob("*/STYLE.md"))
                   if not p.parent.name.startswith("_")]
        scopes += [f"recipe:{p.parent.name}" for p in sorted(self.recipes_dir.glob("*/RECIPE.md"))]
        scopes += [f"project:{p.parent.name}" for p in sorted(self.projects_dir.glob("*/PROJECT.md"))]
        return scopes

    # -- logging
    def log(self, entry: str) -> None:
        if not self.changelog.exists():
            self.changelog.write_text("# Changelog\n", encoding="utf-8", newline="\n")
        text = self.changelog.read_text(encoding="utf-8")
        if "## [Unreleased]" not in text:
            m = re.search(r"^## ", text, re.M)
            idx = m.start() if m else len(text)
            self.changelog.write_text(text[:idx] + "## [Unreleased]\n\n" + text[idx:], encoding="utf-8", newline="\n")
        append_bullet(self.changelog, "## [Unreleased]", entry)

    # -- learn / forget
    def learn(self, rule: str, scope: str, promote: bool = True) -> Learned:
        rule = " ".join(rule.split())
        if not rule:
            raise StudioError("Give the rule in one sentence.")
        path = self.scope_file(scope, create=True)
        kind, _, name = scope.partition(":")
        already, promoted, seen = "", "", ()
        if kind == "project":
            already = self._in_force(rule, name)
            if not already and promote:
                promoted, seen = self._promotion(rule, name)
        added = append_bullet(path, HEADING, f"{rule} ({today()})", key=rule)
        if added:
            self.log(f"{today()} learn({scope}): {rule}")
        if promoted:
            append_bullet(self.scope_file(promoted), HEADING, f"{rule} ({today()})", key=rule)
            self.log(f"{today()} promote({promoted}): {rule} (same fix on {', '.join(seen)})")
        return Learned(added, path, promoted, seen, already, tuple(self.refresh_briefs()))

    def _in_force(self, rule: str, slug: str) -> str:
        """Scope of a general/recipe rule that already says this for `slug` ('' if none)."""
        try:
            sections, _ = self.effective_rules(slug)
        except StudioError:
            return ""
        for _title, rules in sections:
            for r in rules:
                if r.scope != f"project:{slug}" and similar(rule, r.text):
                    return r.scope
        return ""

    def _promotion(self, rule: str, slug: str) -> tuple[str, tuple]:
        """If other videos got the same fix, return (wider scope, those videos)."""
        hits: dict[str, str] = {}  # other project -> its style
        projects = self.projects()
        for p in self.projects_dir.glob("*/PROJECT.md"):
            other = p.parent.name
            if other != slug and any(similar(rule, r.text) for r in self.rules(f"project:{other}")):
                hits[other] = projects.get(other, {}).get("style", "")
        for rec in self.recipes():
            src = rec.get("source_project", "")
            if src and src != slug and any(similar(rule, r["text"]) for r in rec.get("lessons", [])):
                hits.setdefault(src, rec.get("style", ""))
        if not hits:
            return "", ()
        styles = set(hits.values()) | {projects.get(slug, {}).get("style", "")}
        style = styles.pop() if len(styles) == 1 else ""
        target = f"style:{style}" if style and (self.root / "styles" / style / "STYLE.md").exists() else "global"
        return target, tuple(sorted(hits))

    def refresh_briefs(self) -> list[str]:
        """Re-compile BRIEF.md for every project that has one and is still being worked on."""
        done = []
        for slug, proj in self.projects().items():
            if (self.projects_dir / slug / "BRIEF.md").exists() and not proj.get("finalized"):
                try:
                    self.brief(slug)
                    done.append(slug)
                except StudioError:
                    pass
        return done

    def resolve_like(self, name: str) -> tuple[str, str]:
        """--like target -> (recipe id, note). Accepts a recipe id, 'last', or any project slug."""
        name = name.strip()
        if name.lower() in ("last", "latest"):
            recs = sorted(self.recipes(), key=lambda r: (r.get("created", ""),
                          (self.recipes_dir / r["id"] / "recipe.json").stat().st_mtime))
            if not recs:
                raise StudioError("No recipes yet. Finish a video and run finalize first.")
            return recs[-1]["id"], f"'last' = recipe '{recs[-1]['id']}'"
        if (self.recipes_dir / name / "recipe.json").exists():
            return name, ""
        proj = self.projects().get(name)
        done = proj.get("finalized_as") if proj else ""
        if done and (self.recipes_dir / done / "recipe.json").exists():
            return done, f"project '{name}' was finalized as recipe '{done}'"
        if proj:
            rid = re.sub(r"[^a-z0-9_]+", "_", name.lower()).strip("_")
            self.finalize(name, rid, force=(self.recipes_dir / rid / "recipe.json").exists())
            return rid, f"project '{name}' was not finalized yet, so it was frozen now as recipe '{rid}'"
        self.recipe(name)  # raises the friendly "unknown recipe" error
        return name, ""

    def forget(self, needle: str, scope: str) -> list[str]:
        path = self.scope_file(scope)
        text = path.read_text(encoding="utf-8")
        keep, gone = [], []
        for ln in section(text, HEADING).splitlines():
            if ln.startswith("- ") and needle.lower() in ln.lower():
                gone.append(ln[2:].strip())
            elif ln.strip():
                keep.append(ln)
        if gone:
            path.write_text(replace_section(text, HEADING, "\n".join(keep) or "- *(none yet)*"),
                            encoding="utf-8", newline="\n")
            for g in gone:
                self.log(f"{today()} forget({scope}): {DATE_RE.sub('', g)}")
            self.refresh_briefs()
        return gone

    # -- projects
    def write_project_md(self, slug: str) -> Path:
        proj = self.project(slug)
        path = self.projects_dir / slug / "PROJECT.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            return path
        like = proj.get("recipe")
        lines = [f"# Project: {slug}", "",
                 f"- Mode: `{proj.get('mode', '')}`  Skill: `{proj.get('skill', '')}`  Style: `{proj.get('style', '')}`",
                 f"- Started from recipe: `{like}` ({proj.get('recipe_mode', 'improved')})" if like else
                 "- Started from scratch", "",
                 "Fixes for THIS video go below (`learn \"...\" --scope project:" + slug + "`). When the video is",
                 "final, `finalize` keeps them as the recipe's lessons; promote any that should apply to every video",
                 "with a wider scope (`--scope global`, `style:<id>`, `skill:<name>`).", "",
                 HEADING, "- *(none yet)*", ""]
        path.write_text("\n".join(lines), encoding="utf-8", newline="\n")
        return path

    def start_from_recipe(self, slug: str, rid: str, exact: bool) -> list[str]:
        """Copy the recipe's code into the new project. Returns copied paths (existing files are kept)."""
        rec = self.recipe(rid)
        src = self.recipes_dir / rid / "src"
        dst = self.root / "engine" / "src" / "projects" / slug
        copied = []
        for f in sorted(src.rglob("*")) if src.exists() else []:
            if f.is_file():
                target = dst / f.relative_to(src)
                if not target.exists():
                    target.parent.mkdir(parents=True, exist_ok=True)
                    text = f.read_text(encoding="utf-8")
                    old = rec.get("source_project", "")
                    if old:  # point media paths at the new project's folder
                        text = text.replace(f"media/{old}/", f"media/{slug}/")
                    target.write_text(text, encoding="utf-8", newline="\n")
                    copied.append(target.relative_to(self.root).as_posix())
        self.update_project(slug, recipe=rid, recipe_mode="exact" if exact else "improved",
                            recipe_files=copied)
        return copied

    # -- recipes
    def effective_rules(self, slug: str) -> tuple[list[tuple[str, list[Rule]]], list[Rule]]:
        """Ordered (title, rules) sections for a project, plus rules deliberately NOT applied (exact mode)."""
        proj = self.project(slug)
        skill = proj.get("skill") or DEFAULT_SKILL_BY_MODE.get(proj.get("mode", ""), "")
        style, rid = proj.get("style"), proj.get("recipe")
        exact = proj.get("recipe_mode") == "exact"
        general = [("Global", "global")]
        if skill:
            general.append((f"Skill `{skill}`", f"skill:{skill}"))
        if style:
            general.append((f"Style `{style}`", f"style:{style}"))
        sections: list[tuple[str, list[Rule]]] = []
        skipped: list[Rule] = []
        rec = self.recipe(rid) if rid else None
        snapshot = [Rule(**r) for r in rec.get("rules_snapshot", [])] if rec else []
        if rec and exact:
            frozen = [r for r in snapshot if r.kind in GENERAL_KINDS]
            sections.append((f"Rules frozen with recipe `{rid}` on {rec['created']} (exact mode)", frozen))
            seen = {r.text.lower() for r in frozen}
            for _title, scope in general:
                skipped += [r for r in self.rules(scope) if r.text.lower() not in seen]
        else:
            for title, scope in general:
                sections.append((title, self.rules(scope)))
        if rec:
            inherited = [r for r in snapshot if r.kind not in GENERAL_KINDS]
            sections.append((f"Recipe `{rid}` (its own rules and the lessons it carries)",
                             self.rules(f"recipe:{rid}") + inherited))
        sections.append((f"This project `{slug}`", self.rules(f"project:{slug}")))
        # one rule appears once, in its most specific (latest) section
        seen: set[str] = set()
        out = []
        for title, rules in reversed(sections):
            uniq = []
            for r in rules:
                if r.text.lower() not in seen:
                    seen.add(r.text.lower())
                    uniq.append(r)
            out.append((title, uniq))
        return list(reversed(out)), skipped

    def finalize(self, slug: str, rid: str, name: str | None = None, force: bool = False) -> Path:
        proj = self.project(slug)
        rid = re.sub(r"[^a-z0-9_]+", "_", rid.strip().lower()).strip("_")
        if not rid:
            raise StudioError("Give the recipe a snake_case id, e.g. --recipe calm_ai_explainer.")
        rdir = self.recipes_dir / rid
        if (rdir / "recipe.json").exists() and not force:
            raise StudioError(f"Recipe '{rid}' already exists. Pick another id, or --force to refresh it "
                              "(its RECIPE.md rules are kept).")
        sections, _ = self.effective_rules(slug)
        snapshot = [r for _t, rules in sections for r in rules]
        lessons = self.rules(f"project:{slug}")
        src_dir = self.root / "engine" / "src" / "projects" / slug
        if (rdir / "src").exists():
            shutil.rmtree(rdir / "src")
        files = []
        for f in sorted(src_dir.rglob("*")) if src_dir.exists() else []:
            if f.is_file() and f.suffix.lower() in CODE_EXTS:
                target = rdir / "src" / f.relative_to(src_dir)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, target)
                files.append(f.relative_to(src_dir).as_posix())
        rec = {
            "id": rid,
            "name": name or rid.replace("_", " ").title(),
            "created": today(),
            "source_project": slug,
            "mode": proj.get("mode", ""),
            "skill": proj.get("skill", ""),
            "style": proj.get("style", ""),
            "composition_id": proj.get("composition_id", ""),
            "parent_recipe": proj.get("recipe", ""),
            "files": files,
            "lessons": [r.as_dict() for r in lessons],
            "rules_snapshot": [r.as_dict() for r in snapshot],
        }
        self._save(rdir / "recipe.json", rec)
        md = rdir / "RECIPE.md"
        old = md.read_text(encoding="utf-8") if md.exists() else ""
        kept_rules = section(old, HEADING).strip("\n") or "- *(none yet)*"
        kept_sig = section(old, SIGNATURE).strip("\n") or (
            "- *(Agent: describe in 3-6 bullets what makes this video work, so the next one can repeat it: "
            "hook, pacing, scene types, type and colour choices, transitions, sound.)*")
        lesson_lines = "\n".join(f"- {r.text}" for r in lessons) or "- *(no project-specific fixes were recorded)*"
        text = "\n".join([
            f"# Recipe: {rec['name']} (`{rid}`)", "",
            f"Frozen from `{slug}` on {rec['created']}. Style `{rec['style']}`, skill `{rec['skill'] or '-'}`, "
            f"mode `{rec['mode']}`. Code snapshot in `src/` ({len(files)} files).", "",
            "Start a new video from it:", "",
            f"- same look, with everything learned since: `pipeline.py new-project <slug> --like {rid}`",
            f"- exactly as it was: `pipeline.py new-project <slug> --like {rid} --exact`", "",
            SIGNATURE, kept_sig, "",
            LESSONS, lesson_lines, "",
            HEADING, kept_rules, ""])
        md.write_text(text, encoding="utf-8", newline="\n")
        self.update_project(slug, finalized=today(), finalized_as=rid)
        self.log(f"{today()} finalize: `{slug}` frozen as recipe `{rid}` ({len(files)} files, "
                 f"{len(lessons)} lessons, {len(snapshot)} rules)")
        return rdir

    # -- brief
    def brief(self, slug: str) -> Path:
        proj = self.project(slug)
        sections, skipped = self.effective_rules(slug)
        rid = proj.get("recipe")
        out = [f"# Brief: {slug}", "",
               f"Mode `{proj.get('mode', '')}` - skill `{proj.get('skill', '') or '-'}` - style `{proj.get('style', '')}`"
               + (f" - recipe `{rid}` ({proj.get('recipe_mode', 'improved')})" if rid else ""), "",
               "> Generated by `pipeline.py brief`. Do not edit; edit the source files and regenerate.",
               "> Read top to bottom. When two rules conflict, the LATER section wins. What the user asks in the",
               "> current conversation wins over everything here.", ""]
        if rid:
            rec = self.recipe(rid)
            sig = section((self.recipes_dir / rid / "RECIPE.md").read_text(encoding="utf-8"), SIGNATURE).strip()
            out += [f"## What to repeat from recipe `{rid}`", sig or "- *(no signature written)*", ""]
            if proj.get("recipe_files"):
                out += ["Starting code copied from the recipe (replace the old content, keep the craft):"]
                out += [f"- `{p}`" for p in proj["recipe_files"]] + [""]
            out += [f"Source video: `{rec['source_project']}` (frozen {rec['created']}).", ""]
        n = 0
        for title, rules in sections:
            out.append(f"## {title}")
            if rules:
                for r in rules:
                    n += 1
                    out.append(f"{n}. {r.text}" + (f"  _({r.date})_" if r.date else ""))
            else:
                out.append("- *(none)*")
            out.append("")
        if skipped:
            out += ["## Not applied (exact mode: learned after the recipe was frozen)",
                    "Mention these to the user once; apply one only if they ask."]
            out += [f"- [{r.scope}] {r.text}  _({r.date or 'undated'})_" for r in skipped] + [""]
        path = self.projects_dir / slug / "BRIEF.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(out), encoding="utf-8", newline="\n")
        return path
