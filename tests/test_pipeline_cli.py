"""pipeline.py, setup_doctor.py and check_repo.py on a throwaway copy of the workspace."""
import json
import shutil

import pytest

from conftest import ROOT, run_py

COPY = ["scripts", "styles", "skills", "AGENTS.md", "CHANGELOG.md", "pipeline.config.json", ".claude-plugin",
        "engine/src", "engine/public"]


@pytest.fixture
def ws(tmp_path):
    for item in COPY:
        src, dst = ROOT / item, tmp_path / item
        if src.is_dir():
            shutil.copytree(src, dst, ignore=shutil.ignore_patterns("node_modules", "__pycache__"))
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
    for d in ("inputs/raw_video", "inputs/raw_audio", "projects", "work", "outputs/video/final"):
        (tmp_path / d).mkdir(parents=True, exist_ok=True)
    return tmp_path


def cli(ws, *args):
    return run_py([ws / "scripts" / "pipeline.py", *args], cwd=ws, tmp=ws)


def test_new_style_scaffolds_and_registers(ws):
    r = cli(ws, "new-style", "dark_cinema", "--name", "Dark Cinema", "--best-for", "doc,tech")
    assert r.returncode == 0, r.stderr
    assert (ws / "styles/dark_cinema/STYLE.md").read_text(encoding="utf-8").startswith("# Style: Dark Cinema")
    module = (ws / "engine/src/styles/darkCinema.tsx").read_text(encoding="utf-8")
    assert "export const darkCinema: VideoStyleDefinition" in module
    index = (ws / "engine/src/styles/index.ts").read_text(encoding="utf-8")
    assert "import {darkCinema} from './darkCinema';" in index
    assert "dark_cinema: darkCinema," in index
    reg = json.loads((ws / "styles/registry.json").read_text(encoding="utf-8"))
    assert reg["styles"]["dark_cinema"]["engine_module"] == "engine/src/styles/darkCinema.tsx"
    cli(ws, "new-style", "dark_cinema", "--name", "Dark Cinema")  # idempotent
    assert (ws / "engine/src/styles/index.ts").read_text(encoding="utf-8").count("dark_cinema: darkCinema") == 1
    chk = run_py([ws / "scripts" / "check_repo.py"], cwd=ws)
    assert chk.returncode == 0, chk.stdout


def test_learn_records_once_and_logs(ws):
    r = cli(ws, "learn", "Keep intro music under -24 LUFS", "--scope", "global")
    assert r.returncode == 0, r.stderr
    agents = (ws / "AGENTS.md").read_text(encoding="utf-8")
    assert "## Learned User Preferences" in agents and "Keep intro music under -24 LUFS" in agents
    log = (ws / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "## [Unreleased]" in log and "learn(global): Keep intro music under -24 LUFS" in log
    again = cli(ws, "learn", "keep intro music under -24 LUFS", "--scope", "global")  # case-insensitive
    assert "Already recorded" in again.stdout
    assert (ws / "AGENTS.md").read_text(encoding="utf-8").count("Keep intro music under -24 LUFS") == 1


def test_learn_style_replaces_placeholder(ws):
    r = cli(ws, "learn", "Headlines use weight 800", "--scope", "style:clean_light_studio")
    assert r.returncode == 0, r.stderr
    spec = (ws / "styles/clean_light_studio/STYLE.md").read_text(encoding="utf-8")
    section = spec.split("## Learned User Preferences", 1)[1]
    assert "Headlines use weight 800" in section and "*(" not in section
    cli(ws, "learn", "Bangla captions use Hind Siliguri", "--scope", "skill:reels-motion-editor")
    listed = cli(ws, "learn", "--list").stdout
    assert "Headlines use weight 800" in listed and "Hind Siliguri" in listed


def test_learn_rejects_unknown_scope(ws):
    assert cli(ws, "learn", "x", "--scope", "style:nope").returncode != 0
    assert cli(ws, "learn", "x", "--scope", "weird").returncode != 0


def test_add_asset_guards(ws, tmp_path_factory):
    src = tmp_path_factory.mktemp("src") / "claude_logo.svg"
    src.write_text("<svg/>", encoding="utf-8")
    assert cli(ws, "add-asset", src, "--tags", "ai").returncode == 0
    assert (ws / "engine/public/assets/logos/claude_logo.svg").exists()
    assert "claude_logo.svg" in cli(ws, "find-asset", "ai").stdout
    assert cli(ws, "add-asset", src).returncode != 0  # no silent overwrite
    assert cli(ws, "add-asset", src, "--force").returncode == 0
    bad = cli(ws, "add-asset", src, "--name", "../../escape.svg")
    assert bad.returncode != 0 and not (ws / "engine/public/escape.svg").exists()


def test_ingest_and_project(ws, tmp_path_factory):
    vid = tmp_path_factory.mktemp("in") / "talk.mp4"
    vid.write_bytes(b"\x00")
    assert cli(ws, "ingest-input", vid).returncode == 0
    assert (ws / "inputs/raw_video/talk.mp4").exists()
    assert cli(ws, "ingest-input", vid).returncode != 0
    r = cli(ws, "new-project", "My Demo", "--mode", "pure-audio")
    assert r.returncode == 0 and (ws / "engine/src/projects/my_demo").is_dir()
    reg = json.loads((ws / "projects/registry.json").read_text(encoding="utf-8"))
    assert reg["projects"]["my_demo"]["composition_id"] == "MyDemoVideo"
    assert "my_demo" in cli(ws, "status").stdout


def test_setup_doctor_json_contract():
    r = run_py([ROOT / "scripts" / "setup_doctor.py", "--json", "--agent-hears", "no"], cwd=ROOT)
    assert r.returncode == 0, r.stderr
    rep = json.loads(r.stdout)
    for key in ("hardware_class", "readiness", "transcription_plan", "next_steps", "message_for_user"):
        assert key in rep
    ids = [p["id"] for p in rep["transcription_plan"]]
    assert "agent" not in ids and ids[-1] == "file"
    assert all(p["status"] in ("ready", "install", "key", "ask") for p in rep["transcription_plan"])
    assert "sk-" not in r.stdout and "AIza" not in r.stdout


def test_repo_is_consistent():
    r = run_py([ROOT / "scripts" / "check_repo.py"], cwd=ROOT)
    assert r.returncode == 0, r.stdout


@pytest.mark.parametrize("script", [
    "skills/raw-clip-motion-editor/scripts/make_beats.py",
    "skills/raw-clip-motion-editor/scripts/check_transcript.py",
    "skills/raw-clip-motion-editor/scripts/segment.py",
    "skills/raw-clip-motion-editor/scripts/analyze_activity.py",
    "skills/raw-clip-motion-editor/scripts/check_idle.py",
    "skills/raw-clip-motion-editor/scripts/align_words.py",
    "skills/raw-clip-motion-editor/scripts/transcript_io.py",
])
def test_scripts_have_working_help(script):
    r = run_py([ROOT / script, "--help"])
    assert r.returncode == 0, r.stderr


def test_align_words_and_beats_chain(tmp_path):
    sentences = tmp_path / "sentences.json"
    sentences.write_text(json.dumps([{"text": "আজকে আমরা Claude Code দিয়ে একটা ভিডিও বানাবো।", "start": 0.0, "end": 4.0},
                                     {"text": "প্রথমে সেটআপ, তারপর এডিট।", "start": 4.5, "end": 7.5}], ensure_ascii=False),
                         encoding="utf-8")
    tr = tmp_path / "transcript.json"
    r = run_py([ROOT / "skills/raw-clip-motion-editor/scripts/align_words.py", sentences, "--out", tr])
    assert r.returncode == 0, r.stderr
    words = json.loads(tr.read_text(encoding="utf-8"))
    assert len(words) == 12 and words[0]["start"] == 0.0
    check = run_py([ROOT / "skills/raw-clip-motion-editor/scripts/check_transcript.py", tr, "--duration", "8"])
    assert "Traceback" not in check.stderr
    edl = tmp_path / "edl.json"
    edl.write_text(json.dumps({"segments": [{"type": "MG", "start": 0.0, "end": 7.5}]}), encoding="utf-8")
    gen = run_py([ROOT / "skills/raw-clip-motion-editor/scripts/make_beats.py", "--edl", edl, "--transcript", tr, "--out", edl])
    assert gen.returncode == 0, gen.stdout + gen.stderr
    beats = json.loads(edl.read_text(encoding="utf-8"))["segments"][0]["beats"]
    assert beats and beats[0]["start"] == pytest.approx(0.0, abs=0.5)
    val = run_py([ROOT / "skills/raw-clip-motion-editor/scripts/make_beats.py", "--edl", edl, "--validate"])
    assert "Traceback" not in val.stderr


def test_check_repo_blocks_personal_data(ws):
    leak = ws / "skills" / "raw-cut" / "references" / "notes.md"
    leak.parent.mkdir(parents=True, exist_ok=True)
    for bad in ("C:" + "/Users/" + "someone/Videos/a.mp4", "write to jane.doe" + "@" + "mail.com",
                "key AIza" + "x" * 35):
        leak.write_text(bad, encoding="utf-8")
        r = run_py([ws / "scripts" / "check_repo.py"], cwd=ws)
        assert r.returncode != 0 and "personal data" in r.stdout, bad
    leak.write_text("C:/" + "Users/<you>/Videos and you" + "@" + "example.com are fine", encoding="utf-8")
    assert run_py([ws / "scripts" / "check_repo.py"], cwd=ws).returncode == 0


def test_heading_quoted_in_prose_is_not_a_section(ws):
    agents = ws / "AGENTS.md"
    agents.write_text("# Rules\n\nRules land under `## Learned User Preferences` in this file.\n\n## Other\n- x\n",
                      encoding="utf-8")
    cli(ws, "learn", "Keep the hook under 3 seconds", "--scope", "global")
    text = agents.read_text(encoding="utf-8")
    assert text.startswith("# Rules\n\nRules land under `## Learned User Preferences` in this file.\n\n## Other\n- x\n")
    assert text.rstrip().endswith("- Keep the hook under 3 seconds (" + text.rstrip()[-11:])
