"""The memory layer end to end: fix a video, freeze it, make the next one 'like it' (improved or exact)."""
import json

import pytest

from test_pipeline_cli import cli, ws  # noqa: F401  (fixture)


def brief(ws, slug):
    r = cli(ws, "brief", slug)
    assert r.returncode == 0, r.stderr
    return (ws / "projects" / slug / "BRIEF.md").read_text(encoding="utf-8")


@pytest.fixture
def finished(ws):  # noqa: F811
    """v1 made, fixed and frozen as recipe 'calm'; then the user learns one more global rule."""
    ok = lambda r: r.returncode == 0 or pytest.fail(r.stdout + r.stderr)  # noqa: E731
    ok(cli(ws, "learn", "Voice-over is normalized to -16 LUFS", "--scope", "global"))
    ok(cli(ws, "new-project", "v1", "--mode", "pure-audio", "--style", "clean_light_studio"))
    scene = ws / "engine/src/projects/v1/Main.tsx"
    scene.write_text("export const src = staticFile('media/v1/voice.wav');\n", encoding="utf-8")
    ok(cli(ws, "learn", "The hook word lands on frame 0", "--scope", "project:v1"))
    ok(cli(ws, "learn", "Headlines use weight 800", "--scope", "style:clean_light_studio"))
    ok(cli(ws, "finalize", "v1", "--recipe", "calm", "--name", "Calm Explainer"))
    ok(cli(ws, "learn", "Add a soft whoosh on every scene change", "--scope", "global"))
    return ws


def test_project_md_and_brief_order(finished):
    text = brief(finished, "v1")
    order = [text.index(s) for s in ("## Global", "## Skill", "## Style `clean_light_studio`", "## This project `v1`")]
    assert order == sorted(order)
    assert "The hook word lands on frame 0" in text.split("## This project `v1`")[1]
    assert (finished / "projects/v1/PROJECT.md").exists()


def test_finalize_freezes_code_rules_and_lessons(finished):
    rdir = finished / "recipes/calm"
    rec = json.loads((rdir / "recipe.json").read_text(encoding="utf-8"))
    assert rec["source_project"] == "v1" and rec["style"] == "clean_light_studio" and rec["files"] == ["Main.tsx"]
    assert [r["text"] for r in rec["lessons"]] == ["The hook word lands on frame 0"]
    frozen = {r["text"] for r in rec["rules_snapshot"]}
    assert {"Voice-over is normalized to -16 LUFS", "Headlines use weight 800"} <= frozen
    assert "Add a soft whoosh on every scene change" not in frozen  # learned after the freeze
    md = (rdir / "RECIPE.md").read_text(encoding="utf-8")
    assert "## Signature" in md and "The hook word lands on frame 0" in md
    assert cli(finished, "finalize", "v1", "--recipe", "calm").returncode != 0  # no silent overwrite
    assert "calm" in cli(finished, "recipes").stdout
    reg = json.loads((finished / "projects/registry.json").read_text(encoding="utf-8"))
    assert reg["projects"]["v1"]["finalized_as"] == "calm"


def test_like_improved_gets_everything(finished):
    r = cli(finished, "new-project", "v2", "--like", "calm")
    assert r.returncode == 0, r.stderr
    code = (finished / "engine/src/projects/v2/Main.tsx").read_text(encoding="utf-8")
    assert "media/v2/voice.wav" in code  # media path re-pointed at the new project
    text = (finished / "projects/v2/BRIEF.md").read_text(encoding="utf-8")
    for rule in ("-16 LUFS", "weight 800", "hook word lands on frame 0", "soft whoosh"):
        assert rule in text
    assert "Not applied" not in text
    reg = json.loads((finished / "projects/registry.json").read_text(encoding="utf-8"))
    assert reg["projects"]["v2"]["style"] == "clean_light_studio"  # inherited from the recipe
    assert reg["projects"]["v2"]["mode"] == "pure_audio_motion_graphics"


def test_like_exact_freezes_rules(finished):
    assert cli(finished, "new-project", "v3", "--like", "calm", "--exact").returncode == 0
    text = (finished / "projects/v3/BRIEF.md").read_text(encoding="utf-8")
    applied, skipped = text.split("## Not applied")
    for rule in ("-16 LUFS", "weight 800", "hook word lands on frame 0"):
        assert rule in applied
    assert "soft whoosh" not in applied and "soft whoosh" in skipped


def test_recipe_rules_and_override_order(finished):
    cli(finished, "new-project", "v2", "--like", "calm")
    assert cli(finished, "learn", "Keep this series under 45 seconds", "--scope", "recipe:calm").returncode == 0
    assert cli(finished, "learn", "This one may run 60 seconds", "--scope", "project:v2").returncode == 0
    text = brief(finished, "v2")
    assert text.index("under 45 seconds") < text.index("may run 60 seconds")  # project (later) wins
    assert text.count("Headlines use weight 800") == 1


def test_forget(finished):
    r = cli(finished, "learn", "--forget", "soft whoosh", "--scope", "global")
    assert "Forgot 1" in r.stdout
    assert "soft whoosh" not in (finished / "AGENTS.md").read_text(encoding="utf-8").split("## Learned User Preferences")[1]
    assert "forget(global)" in (finished / "CHANGELOG.md").read_text(encoding="utf-8")


def test_errors_are_friendly(finished):
    for args in (("new-project", "x", "--like", "nope"), ("new-project", "x", "--exact"),
                 ("learn", "r", "--scope", "project:ghost"), ("brief", "ghost"), ("new-project", "v1")):
        r = cli(finished, *args)
        assert r.returncode != 0 and "Traceback" not in r.stderr and "ERROR" in r.stderr


# ----------------------------------------------------------------------------- the user never repeats a fix
def test_same_fix_on_two_videos_is_promoted(finished):
    """A fix made on a 2nd video of the same style becomes a style rule; on a 3rd look it goes global."""
    cli(finished, "new-project", "v2", "--like", "calm")
    r = cli(finished, "learn", "Captions sit above the progress bar", "--scope", "project:v2")
    assert "PROMOTED" not in r.stdout  # first time: stays on this video
    cli(finished, "new-project", "v4", "--mode", "pure-audio", "--style", "clean_light_studio")
    r = cli(finished, "learn", "captions should sit above the progress bar", "--scope", "project:v4")
    assert "PROMOTED -> style:clean_light_studio" in r.stdout and "v2" in r.stdout
    assert "Captions sit above" not in (finished / "AGENTS.md").read_text(encoding="utf-8")
    cli(finished, "new-project", "v5", "--mode", "pure-audio", "--style", "warm_editorial_studio")
    r = cli(finished, "learn", "Captions sit above the progress bar", "--scope", "project:v5")
    assert "PROMOTED -> global" in r.stdout


def test_lesson_from_a_frozen_video_counts_as_a_repeat(finished):
    cli(finished, "new-project", "v6", "--mode", "pure-audio", "--style", "warm_editorial_studio")
    r = cli(finished, "learn", "The hook word lands on frame 0", "--scope", "project:v6")
    assert "PROMOTED -> global" in r.stdout and "v1" in r.stdout


def test_fix_already_in_force_is_flagged_not_promoted(finished):
    cli(finished, "new-project", "v2", "--like", "calm")
    r = cli(finished, "learn", "Normalize the voice-over to -16 LUFS", "--scope", "project:v2")
    assert "already says this" in r.stdout and "PROMOTED" not in r.stdout


def test_no_promote_flag(finished):
    cli(finished, "new-project", "v6", "--mode", "pure-audio")
    r = cli(finished, "learn", "The hook word lands on frame 0", "--scope", "project:v6", "--no-promote")
    assert "PROMOTED" not in r.stdout


def test_briefs_refresh_after_learn(finished):
    cli(finished, "new-project", "v2", "--like", "calm")
    cli(finished, "learn", "Never use more than two fonts", "--scope", "global")
    assert "two fonts" in (finished / "projects/v2/BRIEF.md").read_text(encoding="utf-8")
    cli(finished, "learn", "--forget", "two fonts", "--scope", "global")
    assert "two fonts" not in (finished / "projects/v2/BRIEF.md").read_text(encoding="utf-8")


def test_like_last_and_like_a_project(finished):
    r = cli(finished, "new-project", "v7", "--like", "last")
    assert r.returncode == 0 and "recipe 'calm'" in r.stdout
    # an unfinished project is frozen on the fly
    (finished / "engine/src/projects/v7/Extra.tsx").write_text("export const x = 1;\n", encoding="utf-8")
    r = cli(finished, "new-project", "v8", "--like", "v7")
    assert r.returncode == 0, r.stderr
    assert "frozen now as recipe 'v7'" in r.stdout
    assert (finished / "engine/src/projects/v8/Extra.tsx").exists()
