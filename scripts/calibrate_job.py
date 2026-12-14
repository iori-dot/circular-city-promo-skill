#!/usr/bin/env python3
"""Audit assets, auto-calibrate ivory/ink title polarity, and build a QA contact sheet."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw


def resolve_path(root: Path, val: str | None) -> Path | None:
    if not val:
        return None
    p = Path(val).expanduser()
    return p.resolve() if p.is_absolute() else (root / p).resolve()


def main():
    ap = argparse.ArgumentParser(description="Validate assets and auto-calibrate title contrast polarity")
    ap.add_argument("--job", required=True, type=Path)
    ap.add_argument("--write", action="store_true", help="Write calibrated polarities back into job JSON")
    ap.add_argument("--threshold", type=float, default=150.0, help="Luminance threshold for ink vs ivory (default 150)")
    ap.add_argument("--sheet", type=Path, default=None, help="Optional path for 4-col QA contact sheet")
    args = ap.parse_args()

    job_path = args.job.resolve()
    root = job_path.parent
    job = json.loads(job_path.read_text(encoding="utf-8"))
    tl = json.loads(resolve_path(root, job["timeline"]).read_text(encoding="utf-8"))
    mode = job.get("subtitle_mode", "city_card")
    y0, y1 = (340, 530) if mode == "progressive" else (190, 350)

    # Check PNG sequence manifest if configured
    anim_by_shot = {}
    man_rel = job.get("animations_manifest")
    if man_rel:
        mp = resolve_path(root, man_rel)
        if mp and mp.is_file():
            man = json.loads(mp.read_text(encoding="utf-8"))
            for sh in man.get("shots", []):
                anim_by_shot[int(sh["shot"])] = (mp.parent, sh)

    missing_imgs = []
    changed = []
    qa_tiles = []
    for idx, sc in enumerate(job["scenes"], start=1):
        p = resolve_path(root, sc.get("image"))
        if not p or not p.is_file():
            missing_imgs.append(sc["scene_id"])
            continue
        im = Image.open(p).convert("RGB")
        arr = np.asarray(im, dtype=np.float32)
        h, w = arr.shape[:2]
        ry0, ry1 = int(h * y0 / 1080), int(h * y1 / 1080)
        rx0, rx1 = int(w * 0.25), int(w * 0.75)
        patch = arr[ry0:ry1, rx0:rx1]
        lum = float((0.299 * patch[:, :, 0] + 0.587 * patch[:, :, 1] + 0.114 * patch[:, :, 2]).mean())
        ideal = "ink" if lum > args.threshold else "ivory"
        if sc.get("polarity") != ideal:
            changed.append((sc["scene_id"], sc.get("title", ""), round(lum, 1), sc.get("polarity"), ideal))
            sc["polarity"] = ideal
        qa_tiles.append((sc["scene_id"], sc.get("title", ""), ideal, im))

        if idx == 1 and "closing" in tl:
            top24 = arr[:max(1, int(h * 24 / 1080)), :, :]
            std = top24.std(axis=(0, 1))
            print(f"[S01 top-sky check] mean RGB={top24.mean(axis=(0,1)).round(1)}, std={std.round(1)}")
            if float(std.max()) > 18.0:
                print("  [WARN] scene01 top 24 rows have high variance; S38 closing rise may show a subtle seam.")

    # Validate animations/manifest.json alignment against timeline
    anim_errors = []
    for shot_num, (mdir, sh) in sorted(anim_by_shot.items()):
        slot = tl["shots"][shot_num - 1]
        files = [mdir / rel for rel in sh["png_files"]]
        miss = [str(f) for f in files if not f.is_file()]
        if len(files) != int(slot["frames"]):
            anim_errors.append(f"Shot {shot_num}: manifest has {len(files)} frames != timeline {slot['frames']}")
        if miss:
            anim_errors.append(f"Shot {shot_num}: missing {len(miss)} PNG files (first: {miss[0]})")

    print(f"Scenes checked: {len(job['scenes'])}, missing images: {len(missing_imgs)}, polarity adjustments: {len(changed)}, anim errors: {len(anim_errors)}")
    for item in changed:
        print(f"  {item[0]} ({item[1]}): lum={item[2]} -> {item[3]} => {item[4]}")
    for err in anim_errors:
        print(f"  [ANIM ERROR] {err}")

    if args.write and changed:
        job_path.write_text(json.dumps(job, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Updated polarities in {job_path}")

    if args.sheet and qa_tiles:
        cols = 4
        rows = math.ceil(len(qa_tiles) / cols)
        canvas = Image.new("RGB", (cols * 360, rows * 224), (16, 18, 22))
        draw = ImageDraw.Draw(canvas)
        for i, (sid, title, pol, im) in enumerate(qa_tiles):
            r, c = divmod(i, cols)
            canvas.paste(im.resize((352, 198), Image.Resampling.LANCZOS), (c * 360 + 4, r * 224 + 2))
            draw.text((c * 360 + 8, r * 224 + 204), f"{sid} [{pol}]", fill=(235, 235, 235))
        args.sheet.parent.mkdir(parents=True, exist_ok=True)
        canvas.save(args.sheet, quality=92)
        print(f"Saved QA contact sheet: {args.sheet}")

    if missing_imgs or anim_errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
