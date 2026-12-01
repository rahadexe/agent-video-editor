#!/usr/bin/env python3
"""Find motion-graphic stretches of a RENDERED video where nothing changes.

Samples the render at 4 fps, measures how much of the frame changes, and
reports runs below the threshold that lie inside INTRO / MG / OUTRO segments
of the EDL. Calibrated on the creator's reference video, whose calmest moment
still changes 1.9% of the frame every half second; the default threshold of
1% is half of that, so a flagged stretch is genuinely stuck.

Times are compared as-is, so if raw footage was sped up or trimmed before the
render, pass the EDL of the rendered timeline.

Usage: python check_idle.py render.mp4 --edl edl.json [--min-idle 1.5] [--thr 0.01]
Exit code 2 when idle stretches are found.
"""
import argparse, json, subprocess, sys
import numpy as np


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--edl", required=True)
    ap.add_argument("--min-idle", type=float, default=1.5)
    ap.add_argument("--thr", type=float, default=0.01, help="fraction of pixels that must change per step")
    ap.add_argument("--fps", type=float, default=4.0)
    a = ap.parse_args()

    pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                    "stream=width,height", "-of", "json", a.video],
                                   capture_output=True, text=True, check=True).stdout)["streams"][0]
    w = 320
    h = int(round(w * int(pr["height"]) / int(pr["width"]) / 2) * 2)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", a.video, "-vf", f"fps={a.fps},scale={w}:{h},format=gray",
                          "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    n = len(raw) // (w * h)
    fr = np.frombuffer(raw[: n * w * h], dtype=np.uint8).reshape(n, h, w).astype(np.int16)
    # look at the centre of the frame (where the hero visual lives): drifting background shapes must not hide a still scene
    fr = fr[:, int(h * 0.15):int(h * 0.85), int(w * 0.15):int(w * 0.85)]
    energy = [float((np.abs(fr[i] - fr[i - 1]) > 24).mean()) for i in range(1, n)]
    times = [i / a.fps for i in range(1, n)]

    edl = json.load(open(a.edl, encoding="utf-8-sig"))
    found = []
    for sg in edl["segments"]:
        if sg["type"] not in ("INTRO", "MG", "OUTRO"):
            continue
        run_start = None
        for t, e in zip(times, energy):
            inside = sg["start"] <= t <= sg["end"]
            idle = inside and e < a.thr
            if idle and run_start is None:
                run_start = t - 1 / a.fps
            if (not idle) and run_start is not None:
                if t - 1 / a.fps - run_start >= a.min_idle:
                    found.append({"segment": f"{sg['type']} {sg['start']}-{sg['end']}", "from": round(run_start, 2),
                                  "to": round(t - 1 / a.fps, 2)})
                run_start = None
        if run_start is not None and min(sg["end"], times[-1]) - run_start >= a.min_idle:
            found.append({"segment": f"{sg['type']} {sg['start']}-{sg['end']}", "from": round(run_start, 2),
                          "to": round(min(sg["end"], times[-1]), 2)})
    if not found:
        print("No idle stretches: something changes at least every %.1fs in every motion-graphic segment." % a.min_idle)
        return
    print(f"{len(found)} idle stretch(es), nothing changes for {a.min_idle}s or more:")
    for f in found:
        print(f"  - {f['segment']}: {f['from']}s to {f['to']}s ({f['to'] - f['from']:.1f}s)")
    print("Fix: add a word-synced event or a new beat in that stretch, then re-render that segment.")
    sys.exit(2)


if __name__ == "__main__":
    main()
