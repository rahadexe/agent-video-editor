#!/usr/bin/env python3
"""Measure on-screen activity of a screen recording.

Samples the video at --fps (default 2), compares each sample with the previous
one and writes JSON with: per-sample change energy (fraction of pixels that
changed noticeably), the bounding box of the change, static spans and hard cuts.

Cursor-only movement changes a tiny fraction of pixels, so it counts as "still"
on purpose: a still screen with a moving cursor is usually where the creator is
just talking.

Usage: python analyze_activity.py raw.mp4 --out activity.json
"""
import argparse, json, subprocess, sys
import numpy as np


def probe(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
         "stream=width,height:format=duration", "-of", "json", path],
        capture_output=True, text=True, check=True).stdout
    j = json.loads(out)
    s = j["streams"][0]
    return int(s["width"]), int(s["height"]), float(j["format"]["duration"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--out", default="activity.json")
    ap.add_argument("--fps", type=float, default=2.0)
    ap.add_argument("--width", type=int, default=320, help="analysis width")
    ap.add_argument("--pixel-thr", type=int, default=24, help="gray-level change that counts")
    ap.add_argument("--static-thr", type=float, default=0.004, help="energy below this = still")
    ap.add_argument("--min-static", type=float, default=3.0, help="min seconds for a static span")
    ap.add_argument("--dark-luma", type=float, default=16.0, help="mean brightness below this = screen off")
    ap.add_argument("--cut-thr", type=float, default=0.55, help="energy above this = hard cut")
    a = ap.parse_args()

    W, H, dur = probe(a.video)
    w = a.width
    h = int(round(w * H / W / 2) * 2)
    cmd = ["ffmpeg", "-v", "error", "-i", a.video, "-vf",
           f"fps={a.fps},scale={w}:{h},format=gray", "-f", "rawvideo", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    n = len(raw) // (w * h)
    if n < 2:
        sys.exit("video too short to analyse")
    frames = np.frombuffer(raw[: n * w * h], dtype=np.uint8).reshape(n, h, w).astype(np.int16)

    luma = frames.reshape(n, -1).mean(axis=1)   # mean brightness per sample, 0-255
    samples = []
    for i in range(1, n):
        d = np.abs(frames[i] - frames[i - 1]) > a.pixel_thr
        energy = float(d.mean())
        bbox = None
        if d.sum() >= 4:
            ys, xs = np.nonzero(d)
            x0 = float(np.percentile(xs, 2) / w); x1 = float(np.percentile(xs, 98) / w)
            y0 = float(np.percentile(ys, 2) / h); y1 = float(np.percentile(ys, 98) / h)
            bbox = [round(x0, 3), round(y0, 3), round(max(x1 - x0, 0.01), 3), round(max(y1 - y0, 0.01), 3)]
        samples.append({"t": round(i / a.fps, 2), "energy": round(energy, 5), "bbox": bbox, "luma": round(float(luma[i]), 1)})

    cuts = [s["t"] for s in samples if s["energy"] > a.cut_thr]

    spans, start = [], None
    for s in samples:
        still = s["energy"] < a.static_thr
        if still and start is None:
            start = s["t"] - 1 / a.fps
        if not still and start is not None:
            if s["t"] - start >= a.min_static:
                spans.append({"start": round(max(start, 0), 2), "end": round(s["t"] - 1 / a.fps, 2)})
            start = None
    if start is not None and samples[-1]["t"] - start >= a.min_static:
        spans.append({"start": round(max(start, 0), 2), "end": round(samples[-1]["t"], 2)})

    # screen-off stretches: the picture is (almost) black, so the creator is only talking
    dark, dstart = [], None
    for sm in samples:
        d_ = sm["luma"] < a.dark_luma
        if d_ and dstart is None:
            dstart = sm["t"] - 1 / a.fps
        if (not d_) and dstart is not None:
            if sm["t"] - dstart >= a.min_static:
                dark.append({"start": round(max(dstart, 0), 2), "end": round(sm["t"] - 1 / a.fps, 2)})
            dstart = None
    if dstart is not None and samples[-1]["t"] - dstart >= a.min_static:
        dark.append({"start": round(max(dstart, 0), 2), "end": round(samples[-1]["t"], 2)})

    json.dump({"video": a.video, "width": W, "height": H, "duration": round(dur, 2),
               "sample_fps": a.fps, "static_thr": a.static_thr,
               "static_spans": spans, "dark_spans": dark, "cuts": cuts, "samples": samples},
              open(a.out, "w", encoding="utf-8"), ensure_ascii=False)
    still_total = sum(s["end"] - s["start"] for s in spans)
    print(f"{a.video}: {dur:.1f}s, {len(spans)} static spans ({still_total:.1f}s still), {len(cuts)} cuts -> {a.out}")


if __name__ == "__main__":
    main()
