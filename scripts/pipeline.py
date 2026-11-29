#!/usr/bin/env python3
"""
pipeline.py: Self-maintaining CLI for Agent Video Editor.

Commands:
  python scripts/pipeline.py status
  python scripts/pipeline.py sync-assets
  python scripts/pipeline.py add-asset <file> [--category auto|logos|creator|thumbnails|sfx|music|icons|broll] [--name <filename>] [--tags a,b] [--move]
  python scripts/pipeline.py find-asset <query>
  python scripts/pipeline.py ingest-input <file> [--type auto|video|audio] [--move]
  python scripts/pipeline.py new-project <slug> [--mode hybrid|pure-audio] [--style <style_id>]
  python scripts/pipeline.py new-style <style_id> --name "<Display Name>" [--best-for a,b]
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
    if args.move:
        shutil.move(str(src), str(dest))
    else:
        shutil.copy2(str(src), str(dest))
    print(f"Ingested raw {kind} -> {dest.relative_to(ROOT)}")


def cmd_new_project(args):
    slug = re.sub(r"[^a-z0-9_]+", "_", args.slug.strip().lower()).strip("_")
    if not slug:
        sys.exit("ERROR: Provide a valid project slug (e.g., my_new_video).")

    mode = "hybrid_screen_tutorial" if args.mode == "hybrid" else "pure_audio_motion_graphics"
    styles_reg = load_json(STYLES_REGISTRY, default={})
    style_id = args.style or styles_reg.get("default_by_mode", {}).get(mode, "clean_light_studio")
    if style_id not in styles_reg.get("styles", {}):
        sys.exit(f"ERROR: Unknown style '{style_id}'. Registered styles: {', '.join(styles_reg.get('styles', {}).keys())}")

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
        "style": style_id,
        "composition_id": comp_id,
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
    print(f"Scaffolded project '{slug}' (mode={mode}, style={style_id}, composition={comp_id}):")
    print(f"  - projects/{slug}/")
    print(f"  - engine/src/projects/{slug}/")
    print(f"  - engine/public/media/{slug}/")
    print("  - Registered in projects/registry.json (local, gitignored)")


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

    reg = load_json(STYLES_REGISTRY, default={"version": "1.0.0", "styles": {}})
    best_for = [s.strip() for s in args.best_for.split(",") if s.strip()] if args.best_for else ["general"]
    reg.setdefault("styles", {})[style_id] = {
        "id": style_id,
        "name": args.name,
        "status": "draft",
        "best_for": best_for,
        "spec": f"styles/{style_id}/STYLE.md",
        "engine_module": f"engine/src/styles/{style_id}.tsx",
        "reference_project": "",
    }
    save_json(STYLES_REGISTRY, reg)
    print(f"Created style '{style_id}' -> styles/{style_id}/STYLE.md")
    print("Registered in styles/registry.json (next: add its React tokens/backdrop in engine/src/styles/).")


def cmd_status(_args):
    cfg = load_json(PROJECTS_REGISTRY, default={"projects": {}})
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
        cfg = load_json(PROJECTS_REGISTRY, default={"projects": {}})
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

    # 5. Check essential tools
    for tool in ("python", "ffmpeg", "node", "npm"):
        if shutil.which(tool) is None:
            errors.append(f"Required CLI tool not on PATH: {tool}")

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


def main():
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
    pa.set_defaults(func=cmd_add_asset)

    pf = sub.add_parser("find-asset", help="Search saved reusable assets")
    pf.add_argument("query", help="Search keyword or tag")
    pf.set_defaults(func=cmd_find_asset)

    pi = sub.add_parser("ingest-input", help="Place raw video/audio recording into inputs/")
    pi.add_argument("file", help="Path to raw video or audio recording")
    pi.add_argument("--type", default="auto", choices=["auto", "video", "audio"])
    pi.add_argument("--move", action="store_true", help="Move instead of copy")
    pi.set_defaults(func=cmd_ingest_input)

    pp = sub.add_parser("new-project", help="Scaffold folders and register a new video project")
    pp.add_argument("slug", help="snake_case project slug")
    pp.add_argument("--mode", default="hybrid", choices=["hybrid", "pure-audio"])
    pp.add_argument("--style", help="Registered style ID from styles/registry.json")
    pp.set_defaults(func=cmd_new_project)

    ps = sub.add_parser("new-style", help="Scaffold and register a new reusable video style")
    ps.add_argument("style_id", help="snake_case style ID")
    ps.add_argument("--name", required=True, help="Human display name")
    ps.add_argument("--best-for", help="Comma-separated use-cases")
    ps.set_defaults(func=cmd_new_style)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
