#!/usr/bin/env python3
"""Turn sentence-level timestamps into estimated word-level timestamps.

Use this when the agent transcribed the voice itself and only has
sentence/phrase times. Each word gets a share of its sentence's time in
proportion to its length, with a small extra pause weight after punctuation.
Accuracy is about +/-0.3 s: good enough for motion-graphic beats, NOT for
click cues (those use the screen activity instead).

Input : JSON list of {"text","start","end"}
Output: JSON list of {"word","start","end"}  (same shape as transcript.json)

Usage: python align_words.py sentences.json --out transcript.json
"""
import argparse, json, re

PAUSE = re.compile(r"[,;:।?!.]$")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sentences")
    ap.add_argument("--out", default="transcript.json")
    a = ap.parse_args()
    out = []
    for s in json.load(open(a.sentences)):
        ws = s["text"].split()
        if not ws:
            continue
        weights = [max(len(w), 2) + (3 if PAUSE.search(w) else 0) for w in ws]
        total = sum(weights)
        span = s["end"] - s["start"]
        t = s["start"]
        for w, wt in zip(ws, weights):
            d = span * wt / total
            out.append({"word": w, "start": round(t, 2), "end": round(t + d * 0.92, 2)})
            t += d
    json.dump(out, open(a.out, "w"), ensure_ascii=False)
    print(f"{len(out)} words -> {a.out}")


if __name__ == "__main__":
    main()
