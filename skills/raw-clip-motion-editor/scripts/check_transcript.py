#!/usr/bin/env python3
"""Check whether a transcript can be trusted, and say so plainly if not.

Accepts transcript.json (list of {"word","start","end"[, "probability"]}) or a
Whisper-style JSON with "segments" (optionally carrying avg_logprob,
no_speech_prob, compression_ratio and per-word "probability").

Prints a verdict OK / WARN / BAD plus the numbers behind it. If the verdict is
WARN or BAD, tell the creator in plain words (see references/transcription.md).

Usage: python check_transcript.py transcript.json --duration 612 [--out report.json]
"""
import argparse, json, re, sys
from collections import Counter

BENGALI = re.compile(r"[\u0980-\u09FF]")
LATIN = re.compile(r"[A-Za-z]")
FOREIGN = re.compile(r"[\u0900-\u0963\u0966-\u097F\u0600-\u06FF\u0400-\u04FF\u4E00-\u9FFF\u3040-\u30FF\uAC00-\uD7AF\u0E00-\u0E7F]")


def load(path):
    j = json.load(open(path, encoding="utf-8-sig"))
    segs = j["segments"] if isinstance(j, dict) and "segments" in j else None
    if segs is not None:
        words = [w for s in segs for w in s.get("words", [])]
    else:
        words = j
    out = []
    for w in words:
        t = str(w.get("word", w.get("text", ""))).strip()
        if t:
            out.append({"word": t, "start": float(w["start"]), "end": float(w["end"]),
                        "p": w.get("probability")})
    return out, segs or []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("transcript")
    ap.add_argument("--duration", type=float, required=True, help="audio length in seconds")
    ap.add_argument("--out")
    a = ap.parse_args()

    words, segs = load(a.transcript)
    if not words:
        print(json.dumps({"verdict": "BAD", "reasons": ["transcript is empty"]}, ensure_ascii=False))
        sys.exit(1)

    reasons, warn, bad = [], 0, 0
    n = len(words)
    wps = n / a.duration
    if wps < 0.8:
        bad += 1; reasons.append(f"only {wps:.2f} words/second: large parts of the speech are probably missing")
    elif wps < 1.5:
        warn += 1; reasons.append(f"{wps:.2f} words/second is low for continuous speech: some speech may be missing")
    elif wps > 5.5:
        warn += 1; reasons.append(f"{wps:.2f} words/second is implausibly high: possible hallucinated text")

    # U+0964/0965 (the danda "।") belong to the Devanagari block but are normal Bangla punctuation
    foreign = sum(1 for w in words if FOREIGN.search(w["word"]))
    fr = foreign / n
    if fr > 0.03:
        if fr > 0.10: bad += 1
        else: warn += 1
        reasons.append(f"{fr:.0%} of words are in the wrong script (Hindi, Arabic, Cyrillic, CJK...): the model is mis-detecting the language")

    # repetition loops: the same 1-8 word phrase repeated back to back (Whisper hallucination).
    # A phrase that merely recurs now and then in a long video is normal speech and is ignored.
    toks = [w["word"] for w in words]
    loops, i = 0, 0
    while i < n:
        hit = False
        for k in range(1, 9):
            need = 4 if k == 1 else 3
            r = 1
            while i + (r + 1) * k <= n and toks[i + r * k:i + (r + 1) * k] == toks[i:i + k]:
                r += 1
            if r >= need:
                loops += 1
                i += r * k
                hit = True
                break
        if not hit:
            i += 1
    if loops:
        if loops >= 3: bad += 1
        else: warn += 1
        reasons.append(f"{loops} back-to-back repetition loop(s) found: a typical Whisper hallucination")

    # confidence
    probs = [w["p"] for w in words if w["p"] is not None]
    if probs:
        low = sum(1 for p in probs if p < 0.5) / len(probs)
        if low > 0.35: bad += 1; reasons.append(f"{low:.0%} of words have confidence below 0.5")
        elif low > 0.20: warn += 1; reasons.append(f"{low:.0%} of words have confidence below 0.5")
    if segs:
        lp = [s["avg_logprob"] for s in segs if "avg_logprob" in s]
        if lp:
            share = sum(1 for x in lp if x < -1.0) / len(lp)
            if share > 0.4: bad += 1; reasons.append(f"{share:.0%} of segments have very low avg log-probability")
            elif share > 0.2: warn += 1; reasons.append(f"{share:.0%} of segments have low avg log-probability")
        cr = [s["compression_ratio"] for s in segs if "compression_ratio" in s]
        if cr and sum(1 for x in cr if x > 2.4) / len(cr) > 0.05:
            warn += 1; reasons.append("some segments have a very high compression ratio (repeated text)")

    # timing sanity
    broken = sum(1 for w in words if w["end"] <= w["start"] or w["start"] < -0.1 or w["end"] > a.duration + 1)
    overlaps = sum(1 for x, y in zip(words, words[1:]) if y["start"] < x["end"] - 0.15)
    if broken + overlaps > max(3, 0.02 * n):
        warn += 1; reasons.append(f"{broken} words with impossible times and {overlaps} overlaps: word timing is unreliable")
    gaps = [(x["end"], y["start"]) for x, y in zip(words, words[1:]) if y["start"] - x["end"] > 8]
    if gaps:
        warn += 1
        reasons.append(f"{len(gaps)} silent gap(s) over 8 s inside the speech (first at {gaps[0][0]:.0f}s): check that nothing was skipped")

    latin_only = sum(1 for w in words if LATIN.search(w["word"]) and not BENGALI.search(w["word"])) / n
    verdict = "BAD" if bad else ("WARN" if warn else "OK")
    rep = {"verdict": verdict, "words": n, "words_per_second": round(wps, 2),
           "wrong_script_share": round(fr, 3), "latin_word_share": round(latin_only, 3),
           "repetition_loops": loops, "reasons": reasons}
    if a.out:
        json.dump(rep, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(json.dumps(rep, ensure_ascii=False, indent=2))
    sys.exit(0 if verdict == "OK" else 2)


if __name__ == "__main__":
    main()
