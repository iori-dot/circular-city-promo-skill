#!/usr/bin/env python3
"""Unified zero-jitter renderer for Circular-Horizon City Promotional Films.

Supports both proven production lines in a single continuous CFR encode pass:
  1. `opus55_bookend`       — 25 fps, 502 frames, 20.08s, 38 shots (S38 rises scene01)
  2. `claude56_progressive` — 24 fps, 577 frames, 24.04s, 36 shots (curved growing copy)

Per-shot media priority:
  PNG sequence (`animations/manifest.json`) > Video clip (`.mp4`) > Still image (`.png`)

Zero-jitter guarantees:
  - True sub-pixel floating-point Lanczos box sampling (eliminates integer pixel stepping).
  - Animated PNG sequences, video clips, and rapid <=8-frame still cuts lock strictly at 1.0x.
  - Longer still shots glide at an ultra-gentle duration-proportional velocity (0.008/sec).
  - Post-input accurate seeking (`-i <clip> -ss <offset>`) eliminates frame-0 H.264 stutter.
  - Sub-pixel vertical affine translation for the S38 closing rise animation.
  - Single-pass continuous H.264 CFR pipe (eliminates 36/38-clip concat timestamp drift).
"""
from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path

import numpy as np
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFilter, ImageFont

REFERENCE_W, REFERENCE_H = 1920, 1080


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def resolve_path(root: Path, val: str | None) -> Path | None:
    if not val:
        return None
    p = Path(val).expanduser()
    return p.resolve() if p.is_absolute() else (root / p).resolve()


def find_exe(name: str) -> str:
    found = shutil.which(name)
    if not found:
        raise RuntimeError(f"Required executable not found on PATH: {name}")
    return found


def run_cmd(cmd: list[str]) -> bytes:
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if res.returncode != 0:
        raise RuntimeError(res.stderr.decode(errors="replace")[-6000:])
    return res.stdout


def probe_media(path: Path, ffprobe: str, count_frames: bool = False):
    cmd = [ffprobe, "-v", "error", "-show_streams", "-show_format"]
    if count_frames:
        cmd.append("-count_frames")
    cmd += ["-of", "json", str(path)]
    return json.loads(run_cmd(cmd))


def get_video_stream(info):
    for s in info.get("streams", []):
        if s.get("codec_type") == "video" and not s.get("disposition", {}).get("attached_pic"):
            return s
    raise ValueError("No video stream found")


class FontPair:
    def __init__(self, primary: Path, fallback: Path | None = None):
        if not primary or not primary.is_file():
            raise FileNotFoundError(f"Primary font not found: {primary}")
        self.primary = primary
        self.fallback = fallback if (fallback and fallback.is_file()) else primary
        self.cmap = TTFont(str(self.primary)).getBestCmap() or {}

    def load(self, px: int):
        return (
            ImageFont.truetype(str(self.primary), px),
            ImageFont.truetype(str(self.fallback), px),
        )


def render_text_mask(
    text: str,
    size_px: float,
    font_pair: FontPair,
    seed: int = 900,
    tracking_ratio: float = 0.24,
    curved: bool = False,
    distress: bool = False,
) -> Image.Image:
    """3x oversampled mask with custom centered vector middle dot (`·`)."""
    scale = 3
    px = round(size_px * scale)
    f_main, f_fb = font_pair.load(px)
    chars = list(text)
    track_px = round(px * tracking_ratio)

    non_dot = [c for c in chars if c != "·"]
    ref_bbs = []
    for c in non_dot:
        fn = f_main if ord(c) in font_pair.cmap else f_fb
        ref_bbs.append(fn.getbbox(c))
    min_top = min(b[1] for b in ref_bbs) if ref_bbs else 0
    max_bot = max(b[3] for b in ref_bbs) if ref_bbs else px
    glyph_h = max(1, max_bot - min_top)

    dot_adv = round(px * 0.42)
    advances = []
    fonts_used = []
    for c in chars:
        if c == "·":
            advances.append(dot_adv)
            fonts_used.append(None)
        else:
            fn = f_main if ord(c) in font_pair.cmap else f_fb
            advances.append(fn.getlength(c))
            fonts_used.append(fn)

    total_w = int(math.ceil(sum(advances) + track_px * max(0, len(chars) - 1)))
    pad = round(24 * scale)
    w = total_w + pad * 2
    h = glyph_h + pad * 2

    mask = Image.new("L", (w, h), 0)
    draw = ImageDraw.Draw(mask)
    cur_x = float(pad)
    mid_y = pad + glyph_h * 0.50
    dot_r = max(4, round(px * 0.085))
    for c, fn, adv in zip(chars, fonts_used, advances):
        if c == "·":
            cx = cur_x + adv * 0.5
            draw.ellipse([cx - dot_r, mid_y - dot_r, cx + dot_r, mid_y + dot_r], fill=255)
        else:
            draw.text((round(cur_x), pad - min_top), c, font=fn, fill=255)
        cur_x += adv + track_px

    mask = mask.resize((max(1, round(w / scale)), max(1, round(h / scale))), Image.Resampling.LANCZOS)
    a = np.asarray(mask, dtype=np.float32)

    if distress:
        rng = np.random.default_rng(seed)
        noise = rng.random(a.shape)
        a *= np.where(noise < 0.02, 0.24, np.where(noise < 0.075, 0.78, 1.0))
        cw = max(2, a.shape[1] // 7)
        ch_h = max(2, a.shape[0] // 7)
        coarse = Image.fromarray(rng.integers(185, 255, (ch_h, cw), dtype=np.uint8))
        coarse = np.asarray(coarse.resize((a.shape[1], a.shape[0]), Image.Resampling.BICUBIC)) / 255.0
        a *= 0.87 + 0.13 * coarse

    if curved:
        bend = max(4, round(a.shape[1] * 0.032))
        warped = np.zeros((a.shape[0] + bend, a.shape[1]), dtype=np.float32)
        for x in range(a.shape[1]):
            dy = round(bend * ((2 * x / max(a.shape[1] - 1, 1) - 1) ** 2))
            warped[dy:dy + a.shape[0], x] = a[:, x]
        a = warped

    out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    bb = out.getbbox()
    return out.crop(bb) if bb else out


def make_title_tile(
    text: str,
    size_px: float,
    font_pair: FontPair,
    polarity: str,
    style: str = "anime",
    seed: int = 900,
    tracking: float = 0.24,
    curved: bool = False,
    extra_glow: bool = False,
) -> tuple[Image.Image, int]:
    """Return (RGBA tile, padding_px) tailored for either `anime` or `editorial` look."""
    distress = style == "editorial"
    mask = render_text_mask(
        text, size_px, font_pair, seed=seed, tracking_ratio=tracking, curved=curved, distress=distress
    )
    pad = 28 if style == "anime" else 14
    w, h = mask.width + pad * 2, mask.height + pad * 2
    tile = Image.new("RGBA", (w, h), (0, 0, 0, 0))

    if style == "anime":
        if polarity == "ivory":
            sh_a = mask.point(lambda p: int(p * 0.62))
            sh = Image.new("L", (w, h), 0)
            sh.paste(sh_a, (pad, pad + 3))
            sh = sh.filter(ImageFilter.GaussianBlur(radius=8))
            sh_layer = Image.new("RGBA", (w, h), (8, 18, 46, 0))
            sh_layer.putalpha(sh)
            tile.alpha_composite(sh_layer)

            au_a = mask.point(lambda p: int(p * (0.52 if extra_glow else 0.36)))
            au = Image.new("L", (w, h), 0)
            au.paste(au_a, (pad, pad))
            au = au.filter(ImageFilter.GaussianBlur(radius=15 if extra_glow else 11))
            au_layer = Image.new("RGBA", (w, h), (255, 222, 148, 0))
            au_layer.putalpha(au)
            tile.alpha_composite(au_layer)

            fg = Image.new("RGBA", mask.size, (255, 250, 236, 0))
            fg.putalpha(mask)
            tile.alpha_composite(fg, (pad, pad))
        else:
            hl_a = mask.point(lambda p: int(p * 0.72))
            hl = Image.new("L", (w, h), 0)
            hl.paste(hl_a, (pad, pad))
            hl = hl.filter(ImageFilter.GaussianBlur(radius=7))
            hl_layer = Image.new("RGBA", (w, h), (255, 253, 246, 0))
            hl_layer.putalpha(hl)
            tile.alpha_composite(hl_layer)

            fg = Image.new("RGBA", mask.size, (28, 40, 58, 0))
            fg.putalpha(mask)
            tile.alpha_composite(fg, (pad, pad))
    else:
        rgb = (245, 240, 224) if polarity == "ivory" else (26, 25, 22)
        sh_a = mask.point(lambda p: int(p * (0.36 if polarity == "ivory" else 0.16)))
        sh = Image.new("L", (w, h), 0)
        sh.paste(sh_a, (pad, pad + (2 if polarity == "ivory" else 1)))
        sh = sh.filter(ImageFilter.GaussianBlur(radius=5 if polarity == "ivory" else 3))
        sh_rgb = (10, 10, 12) if polarity == "ivory" else (250, 245, 235)
        sh_layer = Image.new("RGBA", (w, h), sh_rgb + (0,))
        sh_layer.putalpha(sh)
        tile.alpha_composite(sh_layer)

        fg = Image.new("RGBA", mask.size, rgb + (0,))
        fg.putalpha(mask)
        tile.alpha_composite(fg, (pad, pad))

    return tile, pad


def fit_frame_subpixel(im: Image.Image, size: tuple[int, int], zoom: float = 1.0, anchor=(0.5, 0.54)) -> Image.Image:
    """True sub-pixel floating-point Lanczos sampling — eliminates integer stepping jitter."""
    w, h = size
    if abs(zoom - 1.0) < 1e-6 and im.size == size:
        return im
    src_w, src_h = im.size
    base_scale = max(w / src_w, h / src_h)
    crop_w = w / (base_scale * zoom)
    crop_h = h / (base_scale * zoom)
    x0 = max(0.0, min(src_w - crop_w, (src_w - crop_w) * anchor[0]))
    y0 = max(0.0, min(src_h - crop_h, (src_h - crop_h) * anchor[1]))
    return im.resize(size, Image.Resampling.LANCZOS, box=(x0, y0, x0 + crop_w, y0 + crop_h))


def shift_frame_subpixel_down(im: Image.Image, shift_y: float, top_mean: np.ndarray, feather_px: int = 40) -> Image.Image:
    """Sub-pixel vertical translate downward for S38 closing rise with seamless sky feather."""
    w, h = im.size
    bg = np.empty((h, w, 3), dtype=np.float32)
    bg[:] = top_mean
    if shift_y >= h:
        return Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8)).convert("RGBA")
    arr = np.asarray(im, dtype=np.uint8)
    alpha = np.full((h, w), 255, dtype=np.float32)
    fpx = min(max(2, feather_px), h)
    alpha[:fpx, :] = np.linspace(0.0, 255.0, fpx, dtype=np.float32)[:, None]
    rgba = Image.fromarray(np.dstack([arr, alpha.astype(np.uint8)]), mode="RGBA")
    shifted = rgba.transform(
        (w, h),
        Image.Transform.AFFINE,
        (1.0, 0.0, 0.0, 0.0, 1.0, -shift_y),
        resample=Image.Resampling.BICUBIC,
    )
    canvas = Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8), mode="RGB").convert("RGBA")
    canvas.alpha_composite(shifted)
    return canvas


def add_grain(im: Image.Image, seed: int, sigma: float) -> Image.Image:
    if sigma <= 0:
        return im
    arr = np.asarray(im, dtype=np.int16)
    noise = np.random.default_rng(seed).normal(0, sigma, (im.height, im.width, 1)).astype(np.int16)
    return Image.fromarray(np.clip(arr + noise, 0, 255).astype(np.uint8))


def read_exact(pipe, nbytes: int) -> bytes:
    buf = bytearray()
    while len(buf) < nbytes:
        chunk = pipe.read(nbytes - len(buf))
        if not chunk:
            break
        buf.extend(chunk)
    return bytes(buf)


def iter_video_frames(video_path: Path, offset_s: float, n_frames: int, ffmpeg: str, size: tuple[int, int], fps: int):
    w, h = size
    # Post-input -ss guarantees frame-exact seek with zero frame-0 keyframe stutter
    cmd = [
        ffmpeg, "-v", "error",
        "-i", str(video_path),
        "-ss", f"{offset_s:.4f}",
        "-an",
        "-vf", f"fps={fps},scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,crop={w}:{h},setsar=1",
        "-frames:v", str(n_frames),
        "-pix_fmt", "rgb24",
        "-f", "rawvideo", "-",
    ]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for k in range(n_frames):
            raw = read_exact(proc.stdout, w * h * 3)
            if len(raw) != w * h * 3:
                raise RuntimeError(f"Decoded only {k}/{n_frames} frames from {video_path}")
            yield Image.frombytes("RGB", size, raw)
        err = proc.stderr.read().decode(errors="replace")
        proc.wait()
        if proc.returncode != 0:
            raise RuntimeError(err)
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()


def start_encoder(ffmpeg: str, target: Path, size: tuple[int, int], n_frames: int, crf: int, fps: int):
    w, h = size
    return subprocess.Popen(
        [
            ffmpeg, "-v", "error",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
            "-an", "-frames:v", str(n_frames),
            "-vf", f"scale={w}:{h}:out_color_matrix=bt709:out_range=tv,format=yuv420p",
            "-c:v", "libx264", "-preset", "fast", "-crf", str(crf),
            "-pix_fmt", "yuv420p",
            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
            "-threads", "2", "-y", str(target),
        ],
        stdin=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )


def finish_encoder(proc):
    proc.stdin.close()
    err = proc.stderr.read().decode(errors="replace")
    proc.wait()
    if proc.returncode != 0:
        raise RuntimeError(err)


def closing_rise_px(timeline, global_frame: int) -> float:
    keys = timeline["closing"]["keyframes"]
    return float(np.interp(global_frame, [k["frame"] for k in keys], [k["rise_px"] for k in keys]))


def make_contact_sheet(review_dir: Path, out_path: Path):
    paths = sorted(review_dir.glob("shot??.jpg")) + sorted(review_dir.glob("end_f???.jpg"))
    cols = 4
    rows = math.ceil(len(paths) / cols)
    canvas = Image.new("RGB", (cols * 320, rows * 204), (18, 20, 24))
    draw = ImageDraw.Draw(canvas)
    for idx, p in enumerate(paths):
        r, c = divmod(idx, cols)
        im = Image.open(p).convert("RGB")
        im.thumbnail((312, 176), Image.Resampling.LANCZOS)
        canvas.paste(im, (c * 320 + 4, r * 204 + 2))
        draw.text((c * 320 + 8, r * 204 + 182), p.stem, fill=(235, 235, 235))
    canvas.save(out_path, quality=92)
    return out_path


def render_film(
    job_path: Path,
    output_path: Path,
    width: int,
    height: int,
    crf: int,
    font_override: Path | None = None,
    font_size_override: float | None = None,
    subtitle_mode_override: str | None = None,
    typography_style_override: str | None = None,
    grain_sigma: float = 0.0,
    force_stills: bool = False,
    no_audio: bool = False,
):
    ffmpeg = find_exe("ffmpeg")
    ffprobe = find_exe("ffprobe")
    root = job_path.parent
    job = read_json(job_path)
    timeline = read_json(resolve_path(root, job["timeline"]))
    fps = round(float(timeline["fps"]))
    total_frames = int(timeline["total_frames"])
    has_closing_rise = "closing" in timeline and bool(timeline["shots"][-1].get("closing"))
    pipeline = job.get("pipeline", "opus55_bookend" if has_closing_rise else "claude56_progressive")

    # Optional PNG-sequence manifest
    anim_by_shot: dict[int, dict] = {}
    man_dir: Path | None = None
    man_rel = job.get("animations_manifest")
    if man_rel:
        man_path = resolve_path(root, man_rel)
        if man_path and man_path.is_file():
            manifest = read_json(man_path)
            man_dir = man_path.parent
            anim_by_shot = {int(s["shot"]): s for s in manifest.get("shots", [])}

    primary_font = font_override.resolve() if font_override else resolve_path(root, job["font_path"])
    fallback_font = resolve_path(root, job.get("fallback_font_path"))
    font_pair = FontPair(primary_font, fallback_font)

    audio_path = None if no_audio else resolve_path(root, job.get("audio_path"))
    if audio_path and not audio_path.is_file():
        raise FileNotFoundError(f"Audio file not found: {audio_path} (pass --no-audio to render silent preview)")

    subtitle_mode = subtitle_mode_override or job.get(
        "subtitle_mode", "city_card" if pipeline == "opus55_bookend" else "progressive"
    )
    typo_style = typography_style_override or job.get(
        "typography_style", "anime" if pipeline == "opus55_bookend" else "editorial"
    )

    size = (width, height)
    scale_y = height / REFERENCE_H
    scenes_by_id = {s["scene_id"]: s for s in job["scenes"]}
    slot_order = job.get("slot_order")

    default_title_size = float(font_size_override or job.get("title_font_size", 108 if typo_style == "anime" else 92))
    default_title_y = float(job.get("title_y", 235 if typo_style == "anime" else 252))
    title_tracking = float(job.get("title_tracking", 0.24 if typo_style == "anime" else 0.28))

    prog_copy = job.get("progressive_copy", ["山水之间", "烟火奔涌", "不止一面", job.get("title", "")])
    ending_copy = job.get("ending_copy", ["咫尺之间", "万象自生", job.get("title", "")])
    ending_font_size = float(font_size_override or job.get("ending_font_size", 104 if typo_style == "anime" else 86))
    ending_tracking = float(job.get("ending_tracking", 0.26))
    ending_switch_1 = int(job.get("ending_switch_1", 433))
    ending_switch_2 = int(job.get("ending_switch_2", 476))

    work = output_path.parent / (output_path.stem + "_work")
    review_dir = work / "review"
    review_dir.mkdir(parents=True, exist_ok=True)

    # Pre-build S38 closing assets if opus55_bookend
    closing_tiles = {}
    s01_still = None
    s01_top_mean = None
    if has_closing_rise:
        s01_sc = scenes_by_id["scene01"]
        s01_pol = s01_sc.get("polarity", "ivory")
        closing_tiles[0] = make_title_tile(ending_copy[0], ending_font_size * scale_y, font_pair, s01_pol, style=typo_style, seed=450, tracking=ending_tracking, extra_glow=True)
        closing_tiles[1] = make_title_tile(ending_copy[1], ending_font_size * scale_y, font_pair, s01_pol, style=typo_style, seed=451, tracking=ending_tracking, extra_glow=True)
        closing_tiles[2] = make_title_tile(ending_copy[2], default_title_size * scale_y, font_pair, s01_pol, style=typo_style, seed=900, tracking=title_tracking, extra_glow=True)
        s01_still = fit_frame_subpixel(Image.open(resolve_path(root, s01_sc["image"])).convert("RGB"), size, zoom=1.0)
        s01_top_mean = np.mean(np.asarray(s01_still, dtype=np.float32)[:max(1, round(24 * scale_y))], axis=(0, 1)).astype(np.float32)

    picture_mp4 = work / "picture.mp4"
    enc = start_encoder(ffmpeg, picture_mp4, size, total_frames, crf, fps=fps)
    records = []

    try:
        for idx, slot in enumerate(timeline["shots"]):
            shot_num = int(slot.get("shot", idx + 1))
            is_closing_rise = bool(slot.get("closing")) and has_closing_rise
            if slot_order and not is_closing_rise and idx < len(slot_order):
                sid = slot_order[idx]
            else:
                sid = slot.get("scene_id", f"scene{shot_num:02d}")
            sc = dict(scenes_by_id[sid])
            n = int(slot["frames"])
            dur_s = n / float(fps)

            # Media priority: PNG sequence > Video clip > Still image
            anim_entry = None if (force_stills or is_closing_rise) else anim_by_shot.get(shot_num)
            vid_path = resolve_path(root, sc.get("video"))
            img_path = resolve_path(root, sc.get("image"))
            offset_s = float(sc.get("source_offset_seconds", 0.0))

            if anim_entry is not None and man_dir is not None:
                png_paths = [man_dir / rel for rel in anim_entry["png_files"]]
                if len(png_paths) != n:
                    raise ValueError(f"Shot {shot_num}: manifest has {len(png_paths)} PNGs, timeline expects {n}")
                frame_iter = (Image.open(p).convert("RGB") for p in png_paths)
                media_kind = "png_seq"
            else:
                use_video = False
                if not force_stills and not is_closing_rise and vid_path and vid_path.is_file():
                    vinfo = probe_media(vid_path, ffprobe)
                    vs = get_video_stream(vinfo)
                    vdur = float(vs.get("duration", vinfo["format"].get("duration", 0)))
                    if offset_s + dur_s <= vdur + 0.02:
                        use_video = True
                if use_video:
                    frame_iter = iter_video_frames(vid_path, offset_s, n, ffmpeg, size, fps=fps)
                    media_kind = "video"
                else:
                    if is_closing_rise and s01_still is not None:
                        still_im = s01_still
                        media_kind = "still_rise"
                    else:
                        if not img_path or not img_path.is_file():
                            raise FileNotFoundError(f"Shot {shot_num:02d} ({sid}): missing {img_path}")
                        still_im = Image.open(img_path).convert("RGB")
                        media_kind = "still"
                    frame_iter = (still_im for _ in range(n))

            # Build per-shot title tile
            shot_tile = None
            tile_y = 0
            if not is_closing_rise:
                pol = sc.get("polarity", "ivory")
                if subtitle_mode == "progressive":
                    if 16 <= shot_num <= 19:
                        fsize = (58 + (shot_num - 16) * 6.0) * scale_y
                        tile, pad = make_title_tile(prog_copy[0], fsize, font_pair, pol, style=typo_style, seed=900 + shot_num, tracking=0.22, curved=True)
                        shot_tile, tile_y = tile, round(542 * scale_y) - (tile.height - pad)
                    elif 20 <= shot_num <= 22:
                        fsize = (84 + (shot_num - 20) * 8.0) * scale_y
                        tile, pad = make_title_tile(prog_copy[1], fsize, font_pair, pol, style=typo_style, seed=900 + shot_num, tracking=0.22, curved=True)
                        shot_tile, tile_y = tile, round(542 * scale_y) - (tile.height - pad)
                    elif 23 <= shot_num <= 35:
                        fsize = (106 + (shot_num - 23) * 3.0) * scale_y
                        tile, pad = make_title_tile(prog_copy[2], fsize, font_pair, pol, style=typo_style, seed=900 + shot_num, tracking=0.20, curved=True)
                        shot_tile, tile_y = tile, round(542 * scale_y) - (tile.height - pad)
                    elif shot_num == len(timeline["shots"]):
                        fsize = 88 * scale_y
                        tile, pad = make_title_tile(prog_copy[3], fsize, font_pair, pol, style=typo_style, seed=936, tracking=0.28, curved=False, extra_glow=True)
                        shot_tile, tile_y = tile, round(355 * scale_y) - pad
                elif subtitle_mode == "city_card":
                    label = sc.get("title", "")
                    if label:
                        tsize = float(sc.get("font_size", default_title_size)) * scale_y
                        tile, pad = make_title_tile(label, tsize, font_pair, pol, style=typo_style, seed=900 + shot_num, tracking=title_tracking, curved=False, extra_glow=(shot_num == 1))
                        shot_tile, tile_y = tile, round(float(sc.get("title_y", default_title_y)) * scale_y) - pad

            # Zero-jitter zoom policy
            if media_kind in ("png_seq", "video", "still_rise") or n <= 8:
                z0 = z1 = float(sc.get("video_zoom", 1.0))
            else:
                z0 = float(sc.get("zoom_start", 1.0))
                z1 = float(sc.get("zoom_end", 1.0 + 0.008 * dur_s))
            anchor = tuple(sc.get("anchor", [0.5, 0.54]))

            for f, raw in enumerate(frame_iter):
                gframe = int(slot["start_frame"]) + f
                prog = f / max(n - 1, 1)
                zoom = z0 + (z1 - z0) * prog
                pic = fit_frame_subpixel(raw, size, zoom=zoom, anchor=anchor)
                if grain_sigma > 0:
                    pic = add_grain(pic, 41000 + shot_num * 97 + f, grain_sigma)

                if is_closing_rise:
                    rise = closing_rise_px(timeline, gframe)
                    shift_y = (730.0 - rise) * scale_y
                    pic_rgba = shift_frame_subpixel_down(pic, shift_y, s01_top_mean, feather_px=round(40 * scale_y))
                    if gframe < ending_switch_1:
                        tile, pad = closing_tiles[0]
                        ty = round((454.0 - rise) * scale_y) - pad
                    elif gframe < ending_switch_2:
                        tile, pad = closing_tiles[1]
                        ty = round((454.0 - rise) * scale_y) - pad
                    else:
                        tile, pad = closing_tiles[2]
                        ty = round(max(default_title_y, 454.0 - rise) * scale_y) - pad
                    pic_rgba.alpha_composite(tile, ((width - tile.width) // 2, ty))
                    out_rgb = pic_rgba.convert("RGB")
                    if gframe in (415, 450, 480, 500):
                        out_rgb.save(review_dir / f"end_f{gframe:03d}.jpg", quality=92)
                else:
                    if shot_tile is not None:
                        pic_rgba = pic.convert("RGBA")
                        pic_rgba.alpha_composite(shot_tile, ((width - shot_tile.width) // 2, max(8, tile_y)))
                        out_rgb = pic_rgba.convert("RGB")
                    else:
                        out_rgb = pic
                    if f == n // 2:
                        out_rgb.save(review_dir / f"shot{shot_num:02d}.jpg", quality=92)

                enc.stdin.write(out_rgb.tobytes())

            records.append({"shot": shot_num, "scene_id": sid, "title": sc.get("title", ""), "media_kind": media_kind, "frames": n})
            print(f"Rendered {shot_num:02d}/{len(timeline['shots'])} [{media_kind:10s}] {sid} ({n:3d}f) {sc.get('title', '')}", flush=True)

        finish_encoder(enc)
    except Exception:
        enc.kill()
        enc.wait()
        raise

    output_path.parent.mkdir(parents=True, exist_ok=True)
    if audio_path is not None:
        run_cmd([
            ffmpeg, "-v", "error",
            "-i", str(picture_mp4),
            "-i", str(audio_path),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy", "-c:a", "copy",
            "-shortest", "-movflags", "+faststart",
            "-y", str(output_path),
        ])
    else:
        run_cmd([ffmpeg, "-v", "error", "-i", str(picture_mp4), "-c:v", "copy", "-movflags", "+faststart", "-y", str(output_path)])

    sheet = make_contact_sheet(review_dir, work / "contact_sheet.jpg")
    info = probe_media(output_path, ffprobe, count_frames=True)
    vs = get_video_stream(info)
    out_frames = int(vs.get("nb_read_frames", -1))
    rate = Fraction(vs["avg_frame_rate"])
    audio_streams = sum(1 for s in info["streams"] if s.get("codec_type") == "audio")
    passed = out_frames == total_frames and rate == Fraction(fps, 1) and (no_audio or audio_streams >= 1)
    summary = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "pipeline": pipeline,
        "subtitle_mode": subtitle_mode,
        "typography_style": typo_style,
        "output": str(output_path),
        "frames": out_frames,
        "expected_frames": total_frames,
        "fps": str(rate),
        "width": vs["width"],
        "height": vs["height"],
        "audio_streams": audio_streams,
        "passed": passed,
        "contact_sheet": str(sheet),
    }
    write_json(work / "render_manifest.json", {**summary, "shots": records})
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if not passed:
        raise RuntimeError(f"Render failed verification: {summary}")


def main():
    ap = argparse.ArgumentParser(description="Zero-jitter circular-horizon city promo renderer")
    ap.add_argument("--job", required=True, type=Path)
    ap.add_argument("--output", required=True, type=Path)
    ap.add_argument("--width", type=int, default=1920)
    ap.add_argument("--height", type=int, default=1080)
    ap.add_argument("--crf", type=int, default=15)
    ap.add_argument("--font", type=Path, default=None)
    ap.add_argument("--font-size", type=float, default=None)
    ap.add_argument("--subtitle-mode", choices=["city_card", "progressive", "none"], default=None)
    ap.add_argument("--typography-style", choices=["anime", "editorial"], default=None)
    ap.add_argument("--grain", type=float, default=0.0, help="Optional monochrome grain sigma (default 0.0)")
    ap.add_argument("--force-stills", action="store_true")
    ap.add_argument("--no-audio", action="store_true")
    args = ap.parse_args()
    render_film(
        args.job.resolve(),
        args.output.resolve(),
        args.width,
        args.height,
        args.crf,
        args.font,
        args.font_size,
        args.subtitle_mode,
        args.typography_style,
        args.grain,
        args.force_stills,
        args.no_audio,
    )


if __name__ == "__main__":
    main()
