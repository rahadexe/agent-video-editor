#!/usr/bin/env python3
"""
pipeline.py: Self-maintaining CLI for Agent Video Editor.

Commands:
  python scripts/pipeline.py status
  python scripts/pipeline.py sync-assets
  python scripts/pipeline.py add-asset <file> [--category auto|<category>] [--name <filename>] [--tags a,b] [--move] [--force]
  python scripts/pipeline.py find-asset <query>
  python scripts/pipeline.py ingest-input <file> [--type auto|video|audio] [--move] [--force]
  python scripts/pipeline.py new-project <slug> [--mode hybrid|pure-audio] [--style <id>] [--skill <name>]
  python scripts/pipeline.py new-style <style_id> --name "<Display Name>" [--best-for a,b]
  python scripts/pipeline.py new-project <slug> --like <recipe> [--exact]     # next video like a finished one
  python scripts/pipeline.py learn "<rule>" [--scope global|skill:<n>|style:<id>|recipe:<id>|project:<slug>]
  python scripts/pipeline.py learn --list | learn --forget "<text>" --scope <scope>
  python scripts/pipeline.py finalize <slug> --recipe <id> [--name "..."]      # freeze a finished video
  python scripts/pipeline.py brief <slug>                                     # every rule for this video, merged
  python scripts/pipeline.py recipes
  python scripts/pipeline.py doctor
"""
import argparse
import datetime
import json
import os
import re
import shutil
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

sys.path.insert(0, str(Path(__file__).resolve().parent))
from studio_memory import DEFAULT_SKILL_BY_MODE, Studio, StudioError  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "pipeline.config.json"
STYLES_DIR = ROOT / "styles"
STYLES_REGISTRY = STYLES_DIR / "registry.json"
ASSETS_DIR = ROOT / "engine" / "public" / "assets"
ASSETS_REGISTRY = ASSETS_DIR / "registry.json"
PROJECTS_REGISTRY = ROOT / "projects" / "registry.json"  # local only, gitignored

ASSET_CATEGORIES = ("logos", "characters", "creator", "thumbnails", "sfx", "music", "icons", "fonts", "broll")
ALLOWED_ROOT_ENTRIES = {
    "AGENTS.md",
    "README.md",
    "CHANGELOG.md",
    "pipeline.config.json",
    "CLAUDE.md",
    "SECURITY.md",
    "LICENSE",
    "CONTRIBUTING.md",
    "requirements.txt",
    "requirements-dev.txt",
    "tests",
    ".pytest_cache",
    "docs",
    ".github",
    ".claude-plugin",
    ".git",
    ".gitignore",
    ".gitattributes",
    ".env",
    ".env.example",
    "inputs",
    "skills",
    "styles",
    "scripts",
    "engine",
    "projects",
    "recipes",
    "work",
    "outputs",
}

AUDIO_EXTS = {".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg"}
VIDEO_EXTS = {".mp4", ".mov", ".mkv", ".webm", ".avi"}
IMAGE_EXTS = {".svg", ".png", ".jpg", ".jpeg", ".webp", ".gif"}
FONT_EXTS = {".ttf", ".otf", ".woff", ".woff2"}


def load_json(path: Path, default=None):
    if not path.exists():
        return {} if default is None else default
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def load_projects() -> dict:
    """Projects from projects/registry.json, plus any legacy entries still kept in pipeline.config.json."""
    legacy = load_json(CONFIG_PATH, default={}).get("projects", {}) if CONFIG_PATH.exists() else {}
    current = load_json(PROJECTS_REGISTRY, default={"projects": {}})
    current["projects"] = {**legacy, **current.get("projects", {})}
    return current


def infer_tags(category: str, rel_posix: str) -> list[str]:
    stem = Path(rel_posix).stem.lower()
    tokens = [t for t in re.split(r"[-_\s.]+", stem) if t and len(t) > 1]
    tags = {category}
    tags.update(tokens)
    ext = Path(rel_posix).suffix.lstrip(".").lower()
    if ext:
        tags.add(ext)
    return sorted(tags)


def sync_assets(extra_tags_by_rel: dict[str, list[str]] | None = None) -> dict:
    existing = load_json(ASSETS_REGISTRY, default={})
    prev_map = {item["static_file"]: item for item in existing.get("assets", []) if "static_file" in item}

    items = []
    counts = {cat: 0 for cat in ASSET_CATEGORIES}

    for cat in ASSET_CATEGORIES:
        cat_dir = ASSETS_DIR / cat
        cat_dir.mkdir(parents=True, exist_ok=True)
        for p in sorted(cat_dir.rglob("*")):
            if not p.is_file():
                continue
            if p.name == ".gitkeep" or p.suffix.lower() in {".md", ".json", ".csv", ".txt"}:
                continue
            rel_under_assets = p.relative_to(ASSETS_DIR).as_posix()
            static_path = f"assets/{rel_under_assets}"
            prev = prev_map.get(static_path, {})
            tags = set(prev.get("tags", [])) | set(infer_tags(cat, rel_under_assets))
            if extra_tags_by_rel and static_path in extra_tags_by_rel:
                tags.update(t.strip().lower() for t in extra_tags_by_rel[static_path] if t.strip())
            counts[cat] += 1
            items.append(
                {
                    "id": re.sub(r"[^a-z0-9_]+", "_", f"{cat}_{p.stem.lower()}").strip("_"),
                    "name": p.name,
                    "category": cat,
                    "static_file": static_path,
                    "path": f"engine/public/{static_path}",
                    "ext": p.suffix.lower(),
                    "size_bytes": p.stat().st_size,
                    "tags": sorted(tags),
                }
            )

    registry = {
        "version": "1.0.0",
        "updated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "base_dir": "engine/public/assets",
        "counts": counts,
        "total": len(items),
        "assets": items,
    }
    save_json(ASSETS_REGISTRY, registry)
    return registry


def detect_asset_category(src: Path) -> str:
    name_l = src.name.lower()
    ext = src.suffix.lower()
    if ext in AUDIO_EXTS:
        # Short audio (< 1.5 MB) is usually UI SFX; larger tracks are music/BGM
        return "sfx" if src.stat().st_size < 1_500_000 else "music"
    if ext in FONT_EXTS:
        return "fonts"
    if ext in VIDEO_EXTS:
        return "broll"
    if any(k in name_l for k in ("thumb", "thumbnail", "endscreen", "prev_video")):
        return "thumbnails"
    if any(k in name_l for k in ("creator", "channel", "avatar", "profile", "watermark", "card")):
        return "creator"
    if any(k in name_l for k in ("icon", "badge", "glyph")):
        return "icons"
    if ext in IMAGE_EXTS:
        return "logos"
    return "broll"


def cmd_sync_assets(_args):
    reg = sync_assets()
    print(f"Synced {reg['total']} reusable assets -> {ASSETS_REGISTRY.relative_to(ROOT)}")
    for cat, cnt in reg["counts"].items():
        print(f"  - {cat:12s}: {cnt}")


def cmd_add_asset(args):
    src = Path(args.file).expanduser().resolve()
    if not src.is_file():
        sys.exit(f"ERROR: Source file not found: {src}")

    cat = detect_asset_category(src) if args.category == "auto" else args.category
    if cat not in ASSET_CATEGORIES:
        sys.exit(f"ERROR: Invalid category '{cat}'. Choose from: {', '.join(ASSET_CATEGORIES)}")

    dest_name = args.name if args.name else src.name
    if Path(dest_name).is_absolute() or ".." in Path(dest_name).parts:
        sys.exit("ERROR: Destination --name must be a safe relative path inside the asset category.")
    cat_root = (ASSETS_DIR / cat).resolve()
    dest = (cat_root / dest_name).resolve()
    if not dest.is_relative_to(cat_root):
        sys.exit("ERROR: Destination path escapes the asset vault directory.")
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest != src and not args.force:
        sys.exit(f"ERROR: {dest.relative_to(ROOT)} already exists. Use --name for a new name or --force to replace it.")

    if dest != src:
        if args.move:
            shutil.move(str(src), str(dest))
        else:
            shutil.copy2(str(src), str(dest))

    static_path = f"assets/{dest.relative_to(ASSETS_DIR).as_posix()}"
    extra = {static_path: args.tags.split(",")} if args.tags else None
    sync_assets(extra_tags_by_rel=extra)
    print(f"Stored asset [{cat}]: {dest.relative_to(ROOT)}")
    print(f"Remotion staticFile: staticFile('{static_path}')")


def cmd_find_asset(args):
    if not ASSETS_REGISTRY.exists():
        sync_assets()
    reg = load_json(ASSETS_REGISTRY, default={"assets": []})
    q = args.query.strip().lower()
    hits = []
    for item in reg.get("assets", []):
        hay = " ".join([item["name"], item["category"], item["static_file"], " ".join(item.get("tags", []))]).lower()
        if q in hay:
            hits.append(item)
    if not hits:
        print(f"No saved assets match '{args.query}'.")
        return
    print(f"Found {len(hits)} asset(s) matching '{args.query}':")
    for h in hits:
        print(f"  [{h['category']:10s}] {h['name']:32s} -> staticFile('{h['static_file']}')")


def cmd_ingest_input(args):
    src = Path(args.file).expanduser().resolve()
    if not src.is_file():
        sys.exit(f"ERROR: Input file not found: {src}")
    ext = src.suffix.lower()
    kind = args.type
    if kind == "auto":
        if ext in VIDEO_EXTS:
            kind = "video"
        elif ext in AUDIO_EXTS:
            kind = "audio"
        else:
            sys.exit(f"ERROR: Could not auto-detect media type for '{src.name}'. Use --type video|audio.")
    dest_dir = ROOT / "inputs" / ("raw_video" if kind == "video" else "raw_audio")
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / src.name
    if dest.exists() and dest != src and not args.force:
        sys.exit(f"ERROR: {dest.relative_to(ROOT)} already exists. Rename the file or use --force to replace it.")
    if dest == src:
        print(f"Already in place: {dest.relative_to(ROOT)}")
        return
    if args.move:
        shutil.move(str(src), str(dest))
    else:
        shutil.copy2(str(src), str(dest))
    print(f"Ingested raw {kind} -> {dest.relative_to(ROOT)}")


def cmd_new_project(args):
    slug = re.sub(r"[^a-z0-9_]+", "_", args.slug.strip().lower()).strip("_")
    if not slug:
        sys.exit("ERROR: Provide a valid project slug (e.g., my_new_video).")
    st = Studio(ROOT)
    like, note = _run(lambda: st.resolve_like(args.like)) if args.like else ("", "")
    if note:
        print(f"--like: {note}")
    rec = st.recipe(like) if like else {}
    if args.exact and not rec:
        sys.exit("ERROR: --exact only makes sense with --like <recipe>.")

    if args.mode:
        mode = "hybrid_screen_tutorial" if args.mode == "hybrid" else "pure_audio_motion_graphics"
    else:
        mode = rec.get("mode") or "hybrid_screen_tutorial"
    styles_reg = load_json(STYLES_REGISTRY, default={})
    style_id = args.style or rec.get("style") or styles_reg.get("default_by_mode", {}).get(mode, "clean_light_studio")
    if style_id not in styles_reg.get("styles", {}):
        sys.exit(f"ERROR: Unknown style '{style_id}'. Registered styles: {', '.join(styles_reg.get('styles', {}).keys())}")
    skill = args.skill or rec.get("skill") or DEFAULT_SKILL_BY_MODE.get(mode, "")
    if skill and not (ROOT / "skills" / skill / "SKILL.md").exists():
        sys.exit(f"ERROR: Unknown skill '{skill}'.")
    if slug in st.projects() and not args.force:
        sys.exit(f"ERROR: Project '{slug}' already exists. Pick another slug or use --force to re-scaffold.")

    proj_dir = ROOT / "projects" / slug
    (proj_dir / "qa_stills").mkdir(parents=True, exist_ok=True)
    engine_src = ROOT / "engine" / "src" / "projects" / slug
    engine_src.mkdir(parents=True, exist_ok=True)
    engine_media = ROOT / "engine" / "public" / "media" / slug
    engine_media.mkdir(parents=True, exist_ok=True)

    comp_id = "".join(w.capitalize() for w in slug.split("_")) + "Video"
    cfg = load_json(PROJECTS_REGISTRY, default={"projects": {}})
    cfg.setdefault("projects", {})[slug] = {
        "mode": mode,
        "skill": skill,
        "style": style_id,
        "composition_id": comp_id,
        "created": datetime.date.today().isoformat(),
        "raw_input": "",
        "work_dir": f"work/{slug}",
        "project_dir": f"projects/{slug}",
        "engine_src": f"engine/src/projects/{slug}",
        "engine_media": f"engine/public/media/{slug}",
        "outputs": {
            "final_videos": [],
            "previews": [],
            "audio_mixes": [],
        },
    }
    save_json(PROJECTS_REGISTRY, cfg)
    copied = _run(lambda: st.start_from_recipe(slug, like, args.exact)) if rec else []
    st.write_project_md(slug)
    brief = st.brief(slug)
    print(f"Scaffolded project '{slug}' (mode={mode}, skill={skill or '-'}, style={style_id}, composition={comp_id}):")
    print(f"  - projects/{slug}/  (PROJECT.md for this video's fixes, BRIEF.md = every rule that applies)")
    print(f"  - engine/src/projects/{slug}/" + (f"  ({len(copied)} files copied from recipe '{like}')" if rec else ""))
    print(f"  - engine/public/media/{slug}/")
    if rec:
        how = "exact: frozen rules only" if args.exact else "improved: recipe + everything learned since"
        print(f"  - Like recipe '{like}' ({how})")
    print(f"Read {brief.relative_to(ROOT).as_posix()} before building.")


def cmd_new_style(args):
    style_id = re.sub(r"[^a-z0-9_]+", "_", args.style_id.strip().lower()).strip("_")
    if not style_id:
        sys.exit("ERROR: Provide a valid snake_case style_id.")

    style_dir = STYLES_DIR / style_id
    style_dir.mkdir(parents=True, exist_ok=True)
    spec_path = style_dir / "STYLE.md"
    if not spec_path.exists():
        tpl = (STYLES_DIR / "_template" / "STYLE.md").read_text(encoding="utf-8")
        spec_path.write_text(
            tpl.replace("<Display Name>", args.name).replace("<style_id>", style_id),
            encoding="utf-8",
        )

    module_name = scaffold_style_module(style_id, args.name)

    reg = load_json(STYLES_REGISTRY, default={"version": "1.0.0", "styles": {}})
    best_for = [s.strip() for s in args.best_for.split(",") if s.strip()] if args.best_for else ["general"]
    reg.setdefault("styles", {})[style_id] = {
        "id": style_id,
        "name": args.name,
        "status": "draft",
        "best_for": best_for,
        "spec": f"styles/{style_id}/STYLE.md",
        "engine_module": f"engine/src/styles/{module_name}.tsx",
        "reference_project": "",
    }
    save_json(STYLES_REGISTRY, reg)
    print(f"Created style '{style_id}' -> styles/{style_id}/STYLE.md")
    print(f"Engine module   -> engine/src/styles/{module_name}.tsx (registered in engine/src/styles/index.ts)")
    print("Next: fill the STYLE.md spec, then tune the palette and Backdrop in the engine module.")


def _camel(style_id: str) -> str:
    parts = style_id.split("_")
    return parts[0] + "".join(w.capitalize() for w in parts[1:])


STYLE_MODULE_TEMPLATE = """import React from 'react';
import {{AbsoluteFill}} from 'remotion';
import type {{VideoStyleDefinition}} from './types';

// {name}: starter tokens generated by `pipeline.py new-style`. Tune them to match styles/{style_id}/STYLE.md.
export const {pascal}Backdrop: React.FC<{{frame: number; variant?: 'intro' | 'body'}}> = ({{variant = 'body'}}) => (
  <AbsoluteFill
    style={{{{
      background:
        variant === 'intro'
          ? 'linear-gradient(155deg, #FAFAFA 0%, #F1F3F6 100%)'
          : 'linear-gradient(145deg, #F7F8FA 0%, #ECEFF3 100%)',
    }}}}
  />
);

export const {camel}: VideoStyleDefinition = {{
  id: '{style_id}',
  name: '{name}',
  palette: {{
    canvasPrimary: '#F7F8FA',
    canvasSecondary: '#ECEFF3',
    ink: '#0F172A',
    muted: '#64748B',
    primary: '#2563EB',
    accent: '#F97316',
    positive: '#10B981',
    negative: '#E11D48',
  }},
  Backdrop: {pascal}Backdrop,
}};
"""


def scaffold_style_module(style_id: str, name: str) -> str:
    """Create engine/src/styles/<camel>.tsx and register it in index.ts (idempotent)."""
    camel = _camel(style_id)
    pascal = camel[0].upper() + camel[1:]
    styles_src = ROOT / "engine" / "src" / "styles"
    module = styles_src / f"{camel}.tsx"
    if not module.exists():
        safe_name = name.replace("'", "\\'")
        module.write_text(STYLE_MODULE_TEMPLATE.format(name=safe_name, style_id=style_id, camel=camel, pascal=pascal),
                          encoding="utf-8", newline="\n")
    index = styles_src / "index.ts"
    if index.exists():
        src = index.read_text(encoding="utf-8")
        if f"from './{camel}'" not in src:
            imports = list(re.finditer(r"^import \{[^}]+\} from '\./[^']+';\n", src, re.M))
            exports = list(re.finditer(r"^export \{[^}]+\} from '\./[^']+';\n", src, re.M))
            reg = re.search(r"(export const STYLE_REGISTRY[^=]*= \{\n)(.*?)(^\};)", src, re.M | re.S)
            if imports and exports and reg:
                src = (src[:reg.end(2)] + f"  {style_id}: {camel},\n" + src[reg.end(2):])
                src = (src[:exports[-1].end()] + f"export {{{camel}, {pascal}Backdrop}} from './{camel}';\n"
                       + src[exports[-1].end():])
                src = src[:imports[-1].end()] + f"import {{{camel}}} from './{camel}';\n" + src[imports[-1].end():]
                index.write_text(src, encoding="utf-8", newline="\n")
            else:
                print(f"NOTE: could not auto-register in {index.relative_to(ROOT)}; add '{style_id}: {camel}' to STYLE_REGISTRY.")
    return camel


# ----------------------------------------------------------------------------- memory, recipes, briefs
def _studio() -> Studio:
    return Studio(ROOT)


def _run(fn):
    try:
        return fn()
    except StudioError as exc:
        sys.exit(f"ERROR: {exc}")


def cmd_learn(args):
    st = _studio()
    if args.list:
        total = 0
        for scope in st.all_scopes():
            rules = st.rules(scope)
            if rules:
                print(f"{scope}:")
                for r in rules:
                    print(f"  - {r.text}" + (f" ({r.date})" if r.date else ""))
                total += len(rules)
        print(f"{total} learned rule(s).")
        return
    if args.forget:
        gone = _run(lambda: st.forget(args.forget, args.scope))
        print(f"Forgot {len(gone)} rule(s) in {args.scope}." if gone
              else f"No rule in {args.scope} matches '{args.forget}'.")
        return
    res = _run(lambda: st.learn(args.rule or "", args.scope, promote=not args.no_promote))
    rel = res.path.relative_to(ROOT).as_posix()
    print(f"Learned -> {rel} (logged in CHANGELOG.md). Future agents will follow it." if res.added
          else f"Already recorded in {rel}.")
    if res.already:
        print(f"NOTE: a rule in {res.already} already says this. It was in the brief but was not followed: "
              "re-read BRIEF.md and check the work against it.")
    if res.promoted_to:
        print(f"PROMOTED -> {res.promoted_to}: the same fix was made on {', '.join(res.seen_in)}, "
              "so it now applies to every future video there. Tell the user in one line "
              f"(undo: learn --forget \"<text>\" --scope {res.promoted_to}).")
    if res.refreshed:
        print(f"Briefs refreshed: {', '.join(res.refreshed)}")


def cmd_finalize(args):
    st = _studio()
    rdir = _run(lambda: st.finalize(args.slug, args.recipe, name=args.name, force=args.force))
    rec = st.recipe(rdir.name)
    rel = rdir.relative_to(ROOT).as_posix()
    print(f"Froze '{args.slug}' as recipe '{rec['id']}' -> {rel}/")
    print(f"  {len(rec['files'])} code files, {len(rec['lessons'])} lessons, "
          f"{len(rec['rules_snapshot'])} rules snapshotted")
    print(f"  Next: write its '## Signature' in {rel}/RECIPE.md (what makes it work).")
    if rec["lessons"]:
        print("  Lessons that may deserve a wider scope (promote with learn --scope global|style:<id>|skill:<name>):")
        for r in rec["lessons"]:
            print(f"    - {r['text']}")


def cmd_brief(args):
    path = _run(lambda: _studio().brief(args.slug))
    print(f"Brief -> {path.relative_to(ROOT).as_posix()} (read it before building)")


def cmd_recipes(_args):
    recs = _studio().recipes()
    if not recs:
        print("No recipes yet. Freeze a finished video with: pipeline.py finalize <slug> --recipe <id>")
        return
    for r in recs:
        print(f"  {r['id']:28s} {r['name']}  [style {r['style']}, from {r['source_project']}, {r['created']}, "
              f"{len(r.get('lessons', []))} lessons]")


def cmd_status(_args):
    cfg = load_projects()
    styles = load_json(STYLES_REGISTRY).get("styles", {})
    assets = load_json(ASSETS_REGISTRY)
    if not assets:
        assets = sync_assets()

    raw_vids = [p for p in (ROOT / "inputs" / "raw_video").glob("*") if p.name != ".gitkeep"] if (ROOT / "inputs" / "raw_video").exists() else []
    raw_auds = [p for p in (ROOT / "inputs" / "raw_audio").glob("*") if p.name != ".gitkeep"] if (ROOT / "inputs" / "raw_audio").exists() else []
    finals = [p for p in (ROOT / "outputs" / "video" / "final").glob("*") if p.name != ".gitkeep"] if (ROOT / "outputs" / "video" / "final").exists() else []

    print("=== Agent Video Editor Status ===")
    print(f"Styles ({len(styles)}): {', '.join(styles.keys())}")
    print(f"Projects ({len(cfg.get('projects', {}))}): {', '.join(cfg.get('projects', {}).keys())}")
    recs = Studio(ROOT).recipes()
    print(f"Recipes ({len(recs)}): {', '.join(r['id'] for r in recs)}")
    print(f"Reusable Assets ({assets.get('total', 0)}): " + ", ".join(f"{k}={v}" for k, v in assets.get("counts", {}).items()))
    print(f"Inputs queued: {len(raw_vids)} video, {len(raw_auds)} audio")
    print(f"Final videos in outputs/video/final/: {len(finals)}")


def cmd_doctor(_args):
    errors = []
    warnings = []

    # 1. Check root cleanliness
    for entry in ROOT.iterdir():
        if entry.name not in ALLOWED_ROOT_ENTRIES:
            warnings.append(f"Unexpected root entry (should live in inputs/projects/outputs/assets): {entry.name}")

    # 2. Validate pipeline.config.json
    if not CONFIG_PATH.exists():
        errors.append("Missing pipeline.config.json")
    else:
        cfg = load_projects()
        for slug, proj in cfg.get("projects", {}).items():
            for key in ("project_dir", "engine_src", "engine_media"):
                rel = proj.get(key)
                if rel and not (ROOT / rel).exists():
                    errors.append(f"Project '{slug}' missing {key}: {rel}")

    # 3. Validate styles registry
    if not STYLES_REGISTRY.exists():
        errors.append("Missing styles/registry.json")
    else:
        sreg = load_json(STYLES_REGISTRY)
        for sid, sdata in sreg.get("styles", {}).items():
            spec = sdata.get("spec")
            if spec and not (ROOT / spec).exists():
                errors.append(f"Style '{sid}' missing spec: {spec}")

    # 4. Validate assets registry
    if not ASSETS_REGISTRY.exists():
        sync_assets()
    if ASSETS_REGISTRY.exists():
        areg = load_json(ASSETS_REGISTRY)
        for item in areg.get("assets", []):
            if not (ROOT / item["path"]).exists():
                errors.append(f"Stale asset in registry (run sync-assets): {item['path']}")

    # 4b. Every registered style needs its spec and engine module
    if STYLES_REGISTRY.exists():
        for sid, sdata in load_json(STYLES_REGISTRY).get("styles", {}).items():
            mod = sdata.get("engine_module")
            if mod and not (ROOT / mod).exists():
                warnings.append(f"Style '{sid}' engine module missing: {mod}")

    # 5. Check essential tools (ffmpeg for every workflow; Node only for Remotion motion graphics)
    for tool in ("ffmpeg", "ffprobe"):
        if shutil.which(tool) is None:
            errors.append(f"Required CLI tool not on PATH: {tool}")
    for tool in ("node", "npm"):
        if shutil.which(tool) is None:
            warnings.append(f"{tool} not on PATH (needed only for Remotion motion graphics)")

    chrome_env = os.environ.get("CHROME_PATH", "").strip()
    if chrome_env and not Path(chrome_env).exists():
        warnings.append(f"CHROME_PATH does not exist: {chrome_env}")

    print("=== Pipeline Doctor ===")
    print(f"Errors: {len(errors)} | Warnings: {len(warnings)}")
    for e in errors:
        print(f"  [ERROR] {e}")
    for w in warnings:
        print(f"  [WARN]  {w}")
    if not errors and not warnings:
        print("  [OK] Workspace structure, registries, assets, styles, and tools are all healthy!")
    sys.exit(1 if errors else 0)


def main(argv=None):
    p = argparse.ArgumentParser(description="Agent Video Editor Automation CLI")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("status", help="Show workspace overview").set_defaults(func=cmd_status)
    sub.add_parser("sync-assets", help="Rescan engine/public/assets and update registry.json").set_defaults(func=cmd_sync_assets)
    sub.add_parser("doctor", help="Check workspace hygiene, registries, and tools").set_defaults(func=cmd_doctor)

    pa = sub.add_parser("add-asset", help="Auto-file a reusable asset into engine/public/assets and index it")
    pa.add_argument("file", help="Path to the asset file")
    pa.add_argument("--category", default="auto", choices=["auto", *ASSET_CATEGORIES])
    pa.add_argument("--name", help="Optional normalized destination filename")
    pa.add_argument("--tags", help="Comma-separated searchable tags")
    pa.add_argument("--move", action="store_true", help="Move instead of copy")
    pa.add_argument("--force", action="store_true", help="Replace an existing asset with the same name")
    pa.set_defaults(func=cmd_add_asset)

    pf = sub.add_parser("find-asset", help="Search saved reusable assets")
    pf.add_argument("query", help="Search keyword or tag")
    pf.set_defaults(func=cmd_find_asset)

    pi = sub.add_parser("ingest-input", help="Place raw video/audio recording into inputs/")
    pi.add_argument("file", help="Path to raw video or audio recording")
    pi.add_argument("--type", default="auto", choices=["auto", "video", "audio"])
    pi.add_argument("--move", action="store_true", help="Move instead of copy")
    pi.add_argument("--force", action="store_true", help="Replace an existing input with the same name")
    pi.set_defaults(func=cmd_ingest_input)

    pp = sub.add_parser("new-project", help="Scaffold folders and register a new video project")
    pp.add_argument("slug", help="snake_case project slug")
    pp.add_argument("--mode", choices=["hybrid", "pure-audio"], help="default: from --like recipe, else hybrid")
    pp.add_argument("--style", help="Registered style ID from styles/registry.json")
    pp.add_argument("--skill", help="Skill that builds it (default by mode)")
    pp.add_argument("--like", metavar="RECIPE",
                    help="Start from a recipe id, 'last', or a project slug (frozen on the fly if needed)")
    pp.add_argument("--exact", action="store_true", help="With --like: use the frozen rules only, not newer ones")
    pp.add_argument("--force", action="store_true", help="Re-scaffold an existing project")
    pp.set_defaults(func=cmd_new_project)

    ps = sub.add_parser("new-style", help="Scaffold and register a new reusable video style")
    ps.add_argument("style_id", help="snake_case style ID")
    ps.add_argument("--name", required=True, help="Human display name")
    ps.add_argument("--best-for", help="Comma-separated use-cases")
    ps.set_defaults(func=cmd_new_style)

    pl = sub.add_parser("learn", help="Record a preference so future videos follow it")
    pl.add_argument("rule", nargs="?", help="The rule, in one sentence")
    pl.add_argument("--scope", default="global",
                    help="global | skill:<name> | style:<id> | recipe:<id> | project:<slug>")
    pl.add_argument("--list", action="store_true", help="Show every learned rule")
    pl.add_argument("--forget", metavar="TEXT", help="Remove rules in --scope that contain TEXT")
    pl.add_argument("--no-promote", action="store_true",
                    help="Keep a project fix on this video even if the same fix was made on another video")
    pl.set_defaults(func=cmd_learn)

    pz = sub.add_parser("finalize", help="Freeze a finished video as a reusable recipe")
    pz.add_argument("slug")
    pz.add_argument("--recipe", required=True, help="snake_case recipe id")
    pz.add_argument("--name", help="Display name")
    pz.add_argument("--force", action="store_true", help="Refresh an existing recipe")
    pz.set_defaults(func=cmd_finalize)

    pb = sub.add_parser("brief", help="Compile projects/<slug>/BRIEF.md: every rule that applies to this video")
    pb.add_argument("slug")
    pb.set_defaults(func=cmd_brief)

    sub.add_parser("recipes", help="List frozen recipes").set_defaults(func=cmd_recipes)

    args = p.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
