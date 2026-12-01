#!/usr/bin/env python3
"""Turn sentence-level timestamps into estimated word-level timestamps.

Use this when the agent transcribed the voice itself and only has
sentence/phrase times. Each word gets a share of its sentence's time in
proportion to its length, with a small extra pause weight after punctuation.
Accuracy is about +/-0.3 s: good enough for motion-graphic beats, NOT for
click cues (those use the screen activity instead).

Input : JSON list of {"text","start","end"} (or any .srt/.vtt/.json/.txt that
        transcript_io.py understands)
Output: JSON list of {"word","start","end"}  (same shape as transcript.json)

Usage: python align_words.py sentences.json --out transcript.json
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import transcript_io as tio  # noqa: E402


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("sentences")
    ap.add_argument("--out", default="transcript.json")
    a = ap.parse_args()
    return tio.main(["import", a.sentences, "--out", a.out])


if __name__ == "__main__":
    sys.exit(main())
