#!/usr/bin/env python3
"""
check_repo.py: consistency gate for contributors and CI.

Catches the drift that breaks an agent toolkit quietly:
  - vendored copies that must stay identical (each skill ships its own copy so it
    works when installed alone, and the engine has the canonical version)
  - SKILL.md frontmatter (name matches folder, description present and short)
  - marketplace.json points at skills that exist
  - every registered style has a spec, an engine module and an engine registry entry
  - no binary media committed

Usage: python scripts/check_repo.py      (exit 1 on any error)
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parent.parent

# canonical file -> copies that must match byte for byte
VENDORED = {
    "skills/raw-cut/scripts/transcript_io.py": ["skills/raw-clip-motion-editor/scripts/transcript_io.py"],
    "engine/src/shared/Motion.tsx": ["skills/raw-clip-motion-editor/assets/motion-primitives.tsx"],
    "engine/src/shared/motion-kit.tsx": ["skills/raw-clip-motion-editor/assets/motion-kit.tsx"],
}
MEDIA_EXTS = {".mp4", ".mov", ".mkv", ".avi", ".webm", ".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg",
              ".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg", ".ico", ".ttf", ".otf", ".woff", ".woff2",
              ".zip", ".7z", ".rar"}
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".pytest_cache"}
# ignored local folders (gitignored), never part of the published repo
LOCAL_DIRS = ("inputs", "outputs", "work", "projects", "recipes", "engine/public/assets", "engine/public/media")
MAX_DESCRIPTION = 1024


TEXT_EXTS = {".md", ".py", ".ts", ".tsx", ".js", ".mjs", ".json", ".yml", ".yaml", ".txt", ".toml", ".cfg",
             ".example", ".html", ".css", ".sh", ".ps1"}
# Generic personal-data patterns: anything that would tie the public repo to one person's machine or account.
PERSONAL = [
    ("a home-folder path", re.compile(r"[A-Za-z]:[\\/]Users[\\/](?!<|\{|\$|USER|you|name)[A-Za-z0-9._-]+|"
                                      r"/(?:Users|home)/(?!<|\{|\$|runner|user\b|you\b|name\b)[a-z0-9._-]{2,}/")),
    ("an email address", re.compile(r"\b[A-Za-z0-9._%+-]+@(?!example\.|users\.noreply\.github\.com|anthropic\.com)"
                                    r"[A-Za-z0-9-]+\.[A-Za-z0-9.-]*[a-z]{2,}\b")),
    ("an API key", re.compile(r"\b(?:AIza[0-9A-Za-z_-]{30,}|sk-[A-Za-z0-9_-]{32,}|gsk_[A-Za-z0-9]{32,})")),
]


def frontmatter(text: str) -> dict:
    m = re.match(r"---\n(.*?)\n---\n", text.replace("\r\n", "\n"), re.S)
    if not m:
        return {}
    out = {}
    for line in m.group(1).splitlines():
        if ":" in line and not line.startswith(" "):
            k, v = line.split(":", 1)
            v = v.strip()
            if v.startswith('"') and v.endswith('"'):
                v = json.loads(v)
            out[k.strip()] = v
    return out


def check() -> list[str]:
    errors: list[str] = []

    for canon, copies in VENDORED.items():
        src = ROOT / canon
        if not src.exists():
            errors.append(f"missing canonical file {canon}")
            continue
        for c in copies:
            dst = ROOT / c
            if not dst.exists() or dst.read_bytes().replace(b"\r\n", b"\n") != src.read_bytes().replace(b"\r\n", b"\n"):
                errors.append(f"{c} differs from {canon} (copy the canonical file over it)")

    skills = sorted(p.parent.name for p in (ROOT / "skills").glob("*/SKILL.md"))
    for name in skills:
        fm = frontmatter((ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8"))
        if fm.get("name") != name:
            errors.append(f"skills/{name}/SKILL.md: frontmatter name '{fm.get('name')}' must equal folder name")
        desc = fm.get("description", "")
        if not desc or desc in (">", ">-", "|"):
            errors.append(f"skills/{name}/SKILL.md: description must be a single-line string")
        elif len(desc) > MAX_DESCRIPTION:
            errors.append(f"skills/{name}/SKILL.md: description is {len(desc)} chars (max {MAX_DESCRIPTION})")

    mp = ROOT / ".claude-plugin" / "marketplace.json"
    if mp.exists():
        data = json.loads(mp.read_text(encoding="utf-8"))
        listed = set()
        for plugin in data.get("plugins", []):
            for s in plugin.get("skills", []):
                path = (ROOT / s).resolve()
                listed.add(path.name)
                if not (path / "SKILL.md").exists():
                    errors.append(f"marketplace plugin '{plugin.get('name')}' points at missing skill {s}")
        for name in skills:
            if name not in listed:
                errors.append(f"skill '{name}' is not listed in .claude-plugin/marketplace.json")

    reg = json.loads((ROOT / "styles" / "registry.json").read_text(encoding="utf-8"))
    index = (ROOT / "engine" / "src" / "styles" / "index.ts").read_text(encoding="utf-8")
    for sid, s in reg.get("styles", {}).items():
        for key in ("spec", "engine_module"):
            if not s.get(key) or not (ROOT / s[key]).exists():
                errors.append(f"style '{sid}': {key} missing ({s.get(key)})")
        if not re.search(rf"^\s*{re.escape(sid)}\s*:", index, re.M):
            errors.append(f"style '{sid}' is not registered in engine/src/styles/index.ts STYLE_REGISTRY")
        for ref in s.get("skill_refs", []):
            if not (ROOT / ref).exists():
                errors.append(f"style '{sid}': skill_refs entry missing ({ref})")

    linked = {ref for s in reg.get("styles", {}).values() for ref in s.get("skill_refs", [])}
    linked |= {d.get("file") for d in reg.get("skill_only_directions", [])}
    for f in sorted((ROOT / "skills").glob("*/references/styles/*.md")):
        rel = f.relative_to(ROOT).as_posix()
        if f.name != "INDEX.md" and rel not in linked:
            errors.append(f"{rel} is not linked in styles/registry.json (skill_refs or skill_only_directions)")
    for d in reg.get("skill_only_directions", []):
        if not (ROOT / d.get("file", "")).exists():
            errors.append(f"skill_only_directions entry missing: {d.get('file')}")

    for name in skills:
        if not re.search(r"^## Memory: ", (ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8"), re.M):
            errors.append(f"skills/{name}/SKILL.md: missing the '## Memory: Record Fixes Without Being Asked' "
                          "section (copy it from another skill)")

    for p in ROOT.rglob("*"):
        rel = p.relative_to(ROOT).as_posix()
        if SKIP_DIRS & set(p.parts) or any(rel == d or rel.startswith(d + "/") for d in LOCAL_DIRS):
            continue
        if not p.is_file():
            continue
        if p.suffix.lower() in MEDIA_EXTS:
            errors.append(f"binary media must not be committed: {rel}")
        elif p.suffix.lower() in TEXT_EXTS and not (p.name.startswith(".env") and p.name != ".env.example"):
            text = p.read_text(encoding="utf-8", errors="ignore")
            for label, rx in PERSONAL:
                m = rx.search(text)
                if m:
                    errors.append(f"{rel}: looks like {label} ({m.group(0)[:40]}). Keep personal data out of the repo.")
    return errors


def main() -> int:
    errors = check()
    if errors:
        print(f"check_repo: {len(errors)} problem(s)")
        for e in errors:
            print(f"  - {e}")
        return 1
    print("check_repo: OK (vendored copies, skills, marketplace, styles, no media, no personal data)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
