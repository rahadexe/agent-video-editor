#!/usr/bin/env python3
"""Split every motion-graphic segment of an EDL into short beats and validate it.

A motion-graphic scene must never sit still: a viewer gets bored when one scene
holds for 15-20 s while the voice talks. This script cuts INTRO / MG / OUTRO
segments into beats of about 1.5-3.5 s (hard cap 4.5 s), proposes a scene
template and a transition for each beat, and never repeats a template twice in
a row. The agent then adjusts templates by meaning (see references/scene-design.md).

Usage:
  python make_beats.py --edl edl.json --transcript transcript.json --out edl.json
  python make_beats.py --edl edl.json --validate      # only check, no changes
  python make_beats.py --edl edl.json --validate --strict   # final check: every beat needs a visual_brief
"""
import argparse, json, re, sys

MAX_DUR, TARGET_MAX, MIN_DUR, MAX_WORDS = 4.5, 3.5, 1.5, 11
END = re.compile(r"[।?!.]$")
GAP = 0.4

HINTS = [
    ("price-tag", r"ডলার|টাকা|দাম|মূল্য|\$|price|subscription|সাবস্ক্রিপশন|ফ্রি|free|খরচ"),
    ("stat-counter", r"[০-৯0-9]{2,}|শতাংশ|percent|%|হাজার|লক্ষ|মিলিয়ন|ঘণ্টা|ঘন্টা|মিনিট"),
    ("step-list", r"প্রথমে|দ্বিতীয়|তৃতীয়|ধাপ|\bstep\b|এরপর|তারপর"),
    ("contrast-split", r"কিন্তু|তবে|\bbut\b|বনাম|\bvs\b|আগে|পরে"),
    ("warning-card", r"সমস্যা|ঝুঁকি|সাবধান|\berror\b|ভুল|নিষেধ|পাওয়া যায় না|না পাওয়া"),
    ("tool-badge", r"[A-Za-z]{3,}"),
    ("flow-diagram", r"অটোমেট|automat|সিস্টেম|system|প্রসেস|process|কাজ করে|workflow"),
    ("check-list", r"সুবিধা|যা যা|লাগবে|দরকার|requirement|প্রয়োজন"),
]
# Which interface mockup (references/mockup-kit.md) fits the words. Specific kits first.
MOCKUPS = [
    ("ai-chat-prompt", r"install this|প্রম্পট|\bprompt"),
    ("permission-popup", r"allow|permission|পারমিশন|অ্যালাউ|এলাও|অনুমতি"),
    ("messenger-ui", r"telegram|টেলিগ্রাম|whatsapp|হোয়াটসঅ্যাপ|messenger|মেসেঞ্জার|মেসেজ|বট\b|\bbot\b|চ্যানেল|চ্যাট|\bchat\b"),
    ("social-post-card", r"facebook|ফেসবুক|instagram|ইনস্টাগ্রাম|tiktok|টিকটক|youtube|ইউটিউব|পোস্ট|\bpost|\breel|রিল|শর্টস"),
    ("vault-login", r"পাসওয়ার্ড|password|ভল্ট|vault|সিকিউর|secure|নিরাপদ|লগইন|login|লগিন"),
    ("file-card", r"\bzip\b|জিপ|ফাইল|\bfile|ফোল্ডার|folder|ডাউনলোড|download|আপলোড|upload|attach|অ্যাটাচ"),
    ("terminal-window", r"terminal|টার্মিনাল|কমান্ড|command|\bnode|\bnpm|পাইথন|python|whisper"),
    ("code-editor", r"কোড|\bcode\b|স্ক্রিপ্ট|script|স্কিল|skill"),
    ("settings-panel", r"সেটিং|settings|কানেক্টর|connector|টগল|toggle|অপশন"),
    ("schedule-calendar", r"schedule|শিডিউল|সকাল|সন্ধ্যা|প্রতিদিন|রোজ|ক্যালেন্ডার|calendar"),
    ("queue-list", r"\bqueue|কিউ|লাইন|তালিকা"),
    ("dashboard-chart", r"আর্ন|earn|গ্রো|\bgrow|ভিউ|\bviews|রিচ|analytics|income|আয়|সাবস্ক্রাইবার"),
    ("progress-loader", r"লোড|loading|অপেক্ষা|প্রসেস|render|রেন্ডার|ইনস্টল|install|সময় নেয়"),
    ("video-timeline", r"এডিট|\bedit|ক্লিপ|\bclip|কাট|ক্যাপশন|caption|ভিডিও|video"),
    ("ai-chat-prompt", r"\bAI\b|এআই|prompt|প্রম্পট|install this|chatgpt|claude|gemini|codex"),
    ("wallet-money", r"ডলার|টাকা|দাম|মূল্য|price|\$|ডিপোজিট|deposit"),
    ("browser-window", r"ওয়েবসাইট|website|ব্রাউজার|browser|লিংক|\blink|গুগল|google|সাইট"),
]
KIT = {n for n, _ in MOCKUPS}

GENERIC = ["icon-card", "keyword-focus", "tool-badge", "flow-diagram", "check-list"]
TRANSITIONS = ["scale-fade", "slide-push", "blob-morph", "wipe", "card-fly", "zoom-through"]
def mockup_for(text, prev):
    found = [n for n, pat in MOCKUPS if re.search(pat, text, re.I)]
    for n in found:
        if n != prev:
            return n
    return found[0] if found else ""


SLOP = r"card|box|panel|banner|pill|badge row|tile row|dashboard"   # a UI card is never the hero of a beat
TREATMENTS = {"text-only", "text+visual", "visual-only"}
ALLOWED = {h for h, _ in HINTS} | set(GENERIC) | {"emphasis-card", "hook-question"}


def split(words, seg_start, seg_end):
    """Sentences first, then cut only the long ones, then join the very short ones."""
    def span(ws):
        return ws[-1]["end"] - ws[0]["start"]

    # 1. sentences: end punctuation, or a pause of 0.6 s or more
    sentences, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        if END.search(w["word"]) or (i + 1 < len(words) and words[i + 1]["start"] - w["end"] >= 0.6):
            sentences.append(cur)
            cur = []
    if cur:
        sentences.append(cur)

    # 2. a long sentence is cut where the speaker pauses most, near the middle (recursively)
    def cut(ws):
        if (span(ws) <= MAX_DUR - 0.4 and len(ws) <= MAX_WORDS + 1) or len(ws) < 4:
            return [ws]
        n = len(ws)
        lo, hi = max(1, int(n * 0.3)), min(n - 1, int(n * 0.7) + 1)
        best = max(range(lo, hi + 1), key=lambda m: (round(ws[m]["start"] - ws[m - 1]["end"], 2), -abs(m - n / 2)))
        return cut(ws[:best]) + cut(ws[best:])

    parts = [p for s_ in sentences for p in cut(s_)]

    # 3. join neighbours when one of them is very short and the result still fits one beat
    joined = []
    for p in parts:
        if joined and (span(joined[-1]) < MIN_DUR or span(p) < MIN_DUR):
            both = joined[-1] + p
            if span(both) <= TARGET_MAX + 0.4 and len(both) <= MAX_WORDS + 1:
                joined[-1] = both
                continue
        joined.append(p)

    # 4. a beat runs until the next one starts, so it also holds the pause after its last word:
    #    cut any beat that ends up longer than MAX_DUR at its biggest inner pause
    def extent(i):
        a = seg_start if i == 0 else joined[i][0]["start"]
        b = seg_end if i == len(joined) - 1 else joined[i + 1][0]["start"]
        return b - a
    changed = True
    while changed:
        changed = False
        for i, p_ in enumerate(joined):
            if extent(i) > MAX_DUR and len(p_) >= 2:
                n = len(p_)
                m = max(range(1, n), key=lambda m_: (round(p_[m_]["start"] - p_[m_ - 1]["end"], 2), -abs(m_ - n / 2)))
                joined[i:i + 1] = [p_[:m], p_[m:]]
                changed = True
                break

    out = []
    for i, ws in enumerate(joined):
        start = seg_start if i == 0 else ws[0]["start"]
        end = seg_end if i == len(joined) - 1 else joined[i + 1][0]["start"]
        out.append({"start": round(start, 2), "end": round(end, 2),
                    "words": " ".join(w["word"] for w in ws),
                    "_ws": ws})
    return out


KEY = re.compile(r"[০-৯0-9]|[A-Za-z]{3,}|কিন্তু|তবে|এখন|তারপর|প্রথমে|শেষে|ফ্রি|নেই|না\b")
IDLE_SLACK = 0.3  # word times are only accurate to about +/-0.3 s, so the check allows this much slack
MAX_IDLE = 1.5   # no visual change for longer than this while the voice speaks = the scene feels stuck


def propose_events(ws, start, end):
    """Anchor visual changes to specific spoken words so the picture follows the voice.

    Always one at the start of the beat; more at key words (numbers, tool names, turns like
    'কিন্তু'), and extra ones wherever two events would be more than MAX_IDLE seconds apart.
    The agent writes the `action` for each (what changes on screen at that word)."""
    if not ws:
        return []
    chosen = [(start, ws[0]["word"])]
    for w in ws[1:]:
        pats = [pat for _, pat in HINTS] + [pat for _, pat in MOCKUPS]
        if (KEY.search(w["word"]) or any(re.search(p_, w["word"], re.I) for p_ in pats)) and w["start"] - chosen[-1][0] >= 0.6:
            chosen.append((w["start"], w["word"]))
    # fill any long gap with the word nearest to its middle
    changed = True
    while changed:
        changed = False
        times = [t for t, _ in chosen] + [end]
        for i in range(len(times) - 1):
            if times[i + 1] - times[i] > MAX_IDLE:
                mid = (times[i] + times[i + 1]) / 2
                cand = []
                for margin in (0.6, 0.45):
                    cand = [w for w in ws if times[i] + margin < w["start"] < times[i + 1] - (0.4 if i + 2 == len(times) else margin)]
                    if cand:
                        break
                if cand:
                    w = min(cand, key=lambda x: abs(x["start"] - mid))
                    chosen.append((w["start"], w["word"]))
                    chosen.sort()
                    changed = True
                    break
    return [{"t": round(t, 2), "word": w, "action": ""} for t, w in chosen]


def pick(text, recent, k):
    """Template by meaning. Avoid the last two used (docs: no reuse within 3 beats); if the
    meaning only fits one of them, avoid at least the previous one (no back-to-back)."""
    prev = recent[-1] if recent else None
    for avoid in (recent[-2:], [prev]):
        for name, pat in HINTS:
            if name not in avoid and re.search(pat, text, re.I):
                return name
    for avoid in (recent[-2:], [prev]):
        for off in range(len(GENERIC)):
            c = GENERIC[(k + off) % len(GENERIC)]
            if c not in avoid:
                return c
    return "icon-card"


def load_words(path):
    j = json.load(open(path, encoding="utf-8-sig"))
    if isinstance(j, dict) and "segments" in j:
        j = [w for s in j["segments"] for w in s.get("words", [])]
    return [{"word": str(w.get("word", w.get("text", ""))).strip(), "start": float(w["start"]), "end": float(w["end"])}
            for w in j if str(w.get("word", w.get("text", ""))).strip()]


def validate(edl, strict=False):
    problems, warnings = [], []
    for sg in edl["segments"]:
        if sg["type"] not in ("INTRO", "MG", "OUTRO"):
            continue
        beats = sg.get("beats") or []
        if not beats:
            problems.append(f"segment {sg['type']} {sg['start']}-{sg['end']}: no beats")
            continue
        prev, prev_mk, chain = None, "", 0.0
        for b in beats:
            d = b["end"] - b["start"]
            if d > MAX_DUR:
                problems.append(f"beat {b['start']}-{b['end']} lasts {d:.1f}s (max {MAX_DUR}s): split it or change the visual")
            if prev and b.get("template") == prev:
                problems.append(f"beat {b['start']}: template '{prev}' repeated back to back")
            if b.get("template") and b["template"] not in ALLOWED:
                problems.append(f"beat {b['start']}: unknown template '{b['template']}'")
            tr = b.get("treatment")
            if tr and tr not in TREATMENTS:
                problems.append(f"beat {b['start']}: treatment '{tr}' must be one of {sorted(TREATMENTS)}")
            if strict and b["words"] and not tr:
                problems.append(f"beat {b['start']}: no treatment; decide text-only, text+visual or visual-only")
            os_ = str(b.get("on_screen", "")).split()
            lim = 6 if tr == "text-only" else 4
            if len(os_) > lim:
                problems.append(f"beat {b['start']}: on_screen has {len(os_)} words (max {lim}): show a label or number, never the spoken sentence")
            mk = b.get("mockup", "")
            chain = chain + d if (mk and mk == prev_mk) else d
            if chain > 6.0:
                problems.append(f"beat {b['start']}: the same scene has been on screen for {chain:.1f}s (max 6s): change the hero visual (slideshow)")
            if mk and mk == prev_mk and not b.get("continues"):
                problems.append(f"beat {b['start']}: same mockup '{mk}' as the previous beat: give it a new hero visual, or set \"continues\": true and make its events change the scene")
            if mk and mk not in KIT and not mk.startswith("custom:"):
                problems.append(f"beat {b['start']}: mockup '{mk}' is not in the kit (use a kit name or 'custom:<name>')")
            if strict and b["words"] and not str(b.get("visual_brief", "")).strip():
                problems.append(f"beat {b['start']}: visual_brief is empty; design this beat's visual from its words")
            if strict and b["words"]:
                els = b.get("elements") or []
                need = 1 if tr == "text-only" else 2
                if len(els) < need or any(not str(e.get("el", "")).strip() or not str(e.get("anim", "")).strip() for e in els):
                    problems.append(f"beat {b['start']}: needs {need}+ `elements`, each with `el` and `anim` (what moves): see references/motion-elements.md")
                elif re.search(SLOP, str(els[0].get("el", "")), re.I):
                    problems.append(f"beat {b['start']}: hero element '{els[0].get('el')}' is a card/box/panel: build a scene of moving objects instead")
                if not str(b.get("camera", "")).strip():
                    problems.append(f"beat {b['start']}: no `camera` motion (push-in, pan, parallax)")
            if b["words"]:
                ev = sorted(b.get("sync_events") or [], key=lambda e: e["t"])
                if not ev:
                    (problems if strict else warnings).append(f"beat {b['start']}: no sync_events (tie visual changes to spoken words)")
                else:
                    for e in ev:
                        if not (b["start"] - 0.05 <= e["t"] <= b["end"]):
                            problems.append(f"beat {b['start']}: sync_event at {e['t']}s lies outside the beat {b['start']}-{b['end']}")
                    for x, y in zip(ev, ev[1:]):
                        if y["t"] - x["t"] < 0.55:   # 0.6 s rule, minus rounding
                            warnings.append(f"beat {b['start']}: events at {x['t']}s and {y['t']}s are under 0.6s apart (jittery): drop one")
                    times = [b["start"]] + [e["t"] for e in ev] + [b["end"]]
                    gap = max(y - x for x, y in zip(times, times[1:]))
                    if gap > MAX_IDLE + IDLE_SLACK:
                        (problems if strict else warnings).append(f"beat {b['start']}: nothing changes for {gap:.1f}s (max {MAX_IDLE}s): add an event at a word in that stretch")
                    if strict and any(not str(e.get("action", "")).strip() for e in ev):
                        problems.append(f"beat {b['start']}: a sync_event has no action; say what changes on screen at that word")
            prev = b.get("template")
            prev_mk = b.get("mockup", "")
        trs = [b.get("treatment", "") for b in beats]
        if trs.count("text-only") * 4 > len(trs):
            warnings.append(f"segment {sg['start']}-{sg['end']}: more than 1 beat in 4 is text-only: use a big moving visual instead (less-text-more-motion.md)")
        for i in range(len(trs) - 1):
            if trs[i] == trs[i + 1] == "text-only":
                problems.append(f"segment {sg['start']}-{sg['end']}: two text-only beats in a row near beat {i + 1}")
                break
        mks = [b.get("mockup", "") for b in beats]
        for i in range(len(mks) - 4):
            win = [m for m in mks[i:i + 5] if m]
            if win and max(win.count(m) for m in set(win)) >= 3:
                warnings.append(f"segment {sg['start']}-{sg['end']}: the same mockup appears 3+ times within 5 beats near beat {i + 1}: vary the visuals")
                break
    return problems, warnings


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--edl", required=True)
    ap.add_argument("--transcript")
    ap.add_argument("--out")
    ap.add_argument("--validate", action="store_true")
    ap.add_argument("--strict", action="store_true", help="also require a visual_brief on every beat")
    a = ap.parse_args()
    edl = json.load(open(a.edl, encoding="utf-8-sig"))

    if not a.validate:
        if not a.transcript:
            sys.exit("--transcript is required unless --validate")
        words = load_words(a.transcript)
        k = 0
        for sg in edl["segments"]:
            if sg["type"] not in ("INTRO", "MG", "OUTRO"):
                continue
            ws = [w for w in words if sg["start"] - 0.05 <= w["start"] < sg["end"]]
            if not ws:
                sg["beats"] = [{"start": sg["start"], "end": sg["end"], "words": "", "template": "icon-card", "sync_events": [],
                                "transition_in": "scale-fade", "note": "no speech found: agent must design this"}]
                continue
            beats = split(ws, sg["start"], sg["end"])
            recent, prev_mk = [], None
            for i, b in enumerate(beats):
                b["template"] = "hook-question" if sg["type"] == "INTRO" and i == 0 else pick(b["words"], recent, k)
                b["transition_in"] = TRANSITIONS[k % len(TRANSITIONS)]
                b["mockup"] = mockup_for(b["words"], prev_mk)      # suggestion only: agent confirms or changes
                if b["mockup"] and b["mockup"] == prev_mk:
                    b["mockup"] = ""                               # never the same hero visual twice in a row: agent picks a new one
                b["treatment"] = "text+visual"                     # suggestion: agent decides by meaning (text-only only for a punchline)
                b["camera"] = ""                                   # agent writes: camera motion for the beat
                b["elements"] = []                                 # agent writes: [{"el": ..., "anim": ...}], hero first
                b["on_screen"] = ""                                # agent writes: 0-3 words shown (words = what is SAID, never shown)
                b["visual_brief"] = ""                             # agent writes: what appears, what moves, what is emphasised
                b["sync_events"] = propose_events(b.pop("_ws"), b["start"], b["end"])  # agent fills each `action`
                recent.append(b["template"])
                prev_mk = b["mockup"] or prev_mk
                k += 1
            sg["beats"] = beats
        out = a.out or a.edl
        json.dump(edl, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        nb = sum(len(s.get("beats", [])) for s in edl["segments"])
        print(f"{nb} beats -> {out}")
    probs, warns = validate(edl, a.strict)
    if warns:
        print("WARNINGS:"); [print(" -", w) for w in warns]
    if probs:
        print("PROBLEMS:"); [print(" -", p) for p in probs]
        sys.exit(2)
    print("EDL valid: no beat above %.1fs, no repeated templates%s." % (MAX_DUR, ", every beat has a visual_brief and word-synced events" if a.strict else ""))


if __name__ == "__main__":
    main()
