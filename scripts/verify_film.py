#!/usr/bin/env python3
"""Verify rendered circular-horizon film technical specs, exact CFR cadence, and motion smoothness."""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from fractions import Fraction
from pathlib import Path

import cv2
import numpy as np


def main():
    ap = argparse.ArgumentParser(description="Verify frame count, CFR timing, audio, and intra-shot smoothness")
    ap.add_argument("--video", required=True, type=Path)
    ap.add_argument("--timeline", required=True, type=Path)
    ap.add_argument("--allow-silent", action="store_true")
    args = ap.parse_args()

    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        raise RuntimeError("ffprobe not found on PATH")

    vp = args.video.resolve()
    tl = json.loads(args.timeline.resolve().read_text(encoding="utf-8"))
    expected_fps = round(float(tl["fps"]))
    expected_frames = int(tl["total_frames"])

    info = json.loads(subprocess.check_output([
        ffprobe, "-v", "error", "-count_frames", "-show_streams", "-show_format", "-of", "json", str(vp)
    ], text=True))
    vstreams = [s for s in info["streams"] if s.get("codec_type") == "video"]
    astreams = [s for s in info["streams"] if s.get("codec_type") == "audio"]
    vs = vstreams[0]
    frames = int(vs.get("nb_read_frames", -1))
    fps = Fraction(vs["avg_frame_rate"])

    pts_out = subprocess.check_output([
        ffprobe, "-v", "error", "-select_streams", "v:0",
        "-show_entries", "frame=pts_time", "-of", "csv=p=0", str(vp)
    ], text=True)
    pts = [float(x.strip().rstrip(",")) for x in pts_out.strip().splitlines() if x.strip()]
    dts = np.diff(pts)
    expected_dt = 1.0 / expected_fps
    bad_dt = int(sum(abs(d - expected_dt) > 0.001 for d in dts))

    # Motion smoothness audit via OpenCV
    cap = cv2.VideoCapture(str(vp))
    decoded = []
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        decoded.append(cv2.cvtColor(cv2.resize(fr, (480, 270)), cv2.COLOR_BGR2GRAY).astype(np.float32))
    cap.release()

    cur = 0
    jitter_warnings = []
    for sh in tl["shots"]:
        n = int(sh["frames"])
        sl = decoded[cur:cur + n]
        cur += n
        if len(sl) > 2:
            md = [float(np.mean(np.abs(sl[i + 1] - sl[i]))) for i in range(len(sl) - 1)]
            if n <= 8 and float(np.median(md)) > 5.0:
                jitter_warnings.append(f"Shot {sh['shot']:02d} ({n}f): high fast-cut diff med={np.median(md):.2f}")

    passed = (
        frames == expected_frames
        and fps == Fraction(expected_fps, 1)
        and bad_dt == 0
        and (args.allow_silent or len(astreams) >= 1)
    )
    report = {
        "video": str(vp),
        "width": vs["width"],
        "height": vs["height"],
        "frames": frames,
        "expected_frames": expected_frames,
        "fps": str(fps),
        "expected_fps": str(expected_fps),
        "min_dt_s": round(float(dts.min()), 6),
        "max_dt_s": round(float(dts.max()), 6),
        "non_uniform_intervals": bad_dt,
        "audio_streams": len(astreams),
        "jitter_warnings": jitter_warnings,
        "passed": passed,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
