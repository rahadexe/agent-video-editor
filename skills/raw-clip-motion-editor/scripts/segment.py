#!/usr/bin/env python3
"""Propose an edit decision list (EDL) from activity.json + transcript.json.

This is a FIRST DRAFT. The agent must review every segment against the
transcript using references/segmentation.md and correct it.

transcript.json: list of {"word", "start", "end"}  (also accepts Whisper output
with a top-level "segments" list that contains "words").

Usage: python segment.py --activity activity.json --transcript transcript.json --out edl.json
"""
import argparse, json, re

CUES = [
    ("click", r"ক্লিক|click|চাপ|প্রেস|press|ট্যাপ|\btap\b|সিলেক্ট|select|ড্রপডাউন|dropdown"),
    ("type", r"লিখ|টাইপ|\btype|paste|পেস্ট|ইনপুট|input"),
    ("point", r"এই যে|এইযে|এখানে|দেখুন|লক্ষ|\blook\b|\bhere\b"),
    ("drag", r"আপলোড|upload|ড্র্যাগ|drag|ড্রপ"),
    ("wait", r"ইনস্টল|install|লোড|loading|অপেক্ষা|\bwait|রেন্ডার|render"),
    ("panel", r"সেটিংস|settings|মেনু|menu|কানেক্ট|connect"),
    ("step", r"প্রথমে|দ্বিতীয়ত|ধাপ|\bstep\b|এরপর"),
]


def load_words(path):
    j = json.load(open(path, encoding="utf-8-sig"))
    if isinstance(j, dict) and "segments" in j:
        j = [w for s in j["segments"] for w in s.get("words", [])]
    out = []
    for w in j:
        txt = w.get("word", w.get("text", "")).strip()
        if txt:
            out.append({"word": txt, "start": float(w["start"]), "end": float(w["end"])})
    return out


def speech_ratio(words, s, e):
    if e <= s:
        return 0.0
    cov = sum(max(0.0, min(w["end"], e) - max(w["start"], s)) for w in words)
    return min(1.0, cov / (e - s))


def region_near(samples, t, win=1.0):
    boxes = [x["bbox"] for x in samples if x["bbox"] and t <= x["t"] <= t + win and x["energy"] < 0.3]
    if not boxes:
        return None
    x0 = min(b[0] for b in boxes); y0 = min(b[1] for b in boxes)
    x1 = max(b[0] + b[2] for b in boxes); y1 = max(b[1] + b[3] for b in boxes)
    return [round(x0, 3), round(y0, 3), round(x1 - x0, 3), round(y1 - y0, 3)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--activity", required=True)
    ap.add_argument("--transcript", required=True)
    ap.add_argument("--out", default="edl.json")
    ap.add_argument("--min-mg", type=float, default=5.0, help="min static seconds to propose MG")
    ap.add_argument("--min-speech", type=float, default=0.5, help="min speech coverage of the still span")
    ap.add_argument("--intro", type=float, default=12.0, help="only a first guess for the opening length; the agent decides the real length")
    ap.add_argument("--outro", type=float, default=12.0)
    a = ap.parse_args()

    act = json.load(open(a.activity, encoding="utf-8-sig"))
    words = load_words(a.transcript)
    dur = act["duration"]

    mg = []
    # screen-off (dark) spans where the creator talks are motion-graphic material even when short
    spans = [(sp, a.min_mg) for sp in act["static_spans"]] + [(sp, 3.0) for sp in act.get("dark_spans", [])]
    for sp, need in sorted(spans, key=lambda x: x[0]["start"]):
        s, e = sp["start"], sp["end"]
        if e - s >= need:
            r = speech_ratio(words, s, e)
            if r >= a.min_speech:
                if mg and s <= mg[-1]["end"]:      # overlapping spans: merge
                    mg[-1]["end"] = max(mg[-1]["end"], e)
                else:
                    mg.append({"start": s, "end": e, "speech": round(r, 2)})

    segs = []
    intro_end = min(a.intro, dur / 4)
    outro_start = max(dur - a.outro, dur * 0.8)
    segs.append({"type": "INTRO", "start": 0.0, "end": round(intro_end, 2), "reason": "opening (review where intro really ends)"})

    cursor = intro_end
    for m in mg:
        s, e = max(m["start"], cursor), min(m["end"], outro_start)
        if e - s < 3.0:
            continue
        if s - cursor > 0.05:
            segs.append({"type": "RAW", "start": round(cursor, 2), "end": round(s, 2), "reason": "screen activity"})
        segs.append({"type": "MG", "start": round(s, 2), "end": round(e, 2),
                     "reason": f"screen still {e - s:.0f}s while voice speaks ({int(m['speech'] * 100)}% speech)"})
        cursor = e
    if outro_start - cursor > 0.05:
        segs.append({"type": "RAW", "start": round(cursor, 2), "end": round(outro_start, 2), "reason": "screen activity"})
    segs.append({"type": "OUTRO", "start": round(outro_start, 2), "end": round(dur, 2), "reason": "closing (review)"})

    cues = []
    for w in words:
        for kind, pat in CUES:
            if re.search(pat, w["word"], re.I):
                cues.append({"t": round(w["start"], 2), "kind": kind, "word": w["word"],
                             "region": region_near(act["samples"], w["start"])})
                break

    for sg in segs:
        if sg["type"] == "RAW":
            sg["suggested_cues"] = [c for c in cues if sg["start"] <= c["t"] < sg["end"]]

    mg_time = sum(s["end"] - s["start"] for s in segs if s["type"] == "MG")
    edl = {"width": 1920, "height": 1080, "fps": 30, "duration": dur, "segments": segs,
           "notes": {"mg_share_of_runtime": round(mg_time / dur, 3),
                     "status": "DRAFT - agent must review with references/segmentation.md"}}
    json.dump(edl, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"{len(segs)} segments, {len(cues)} cue words, MG share {mg_time / dur:.0%} -> {a.out}")


if __name__ == "__main__":
    main()
