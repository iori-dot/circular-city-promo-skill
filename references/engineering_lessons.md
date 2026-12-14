# Production Engineering Lessons (Zero-Jitter & Locked Horizon)

These four hard-won engineering lessons eliminate the most common visual flaws in AI-assisted circular-horizon match-cut films.

---

## 1. Integer `round()` Cropping Causes Visible Frame Buzzing
- **Symptom**: Medium/long still shots subtly shake ±1 pixel left/right/up/down every 2–3 frames; frame-to-frame pixel diffs show an alternating spike pattern (`4.19 → 6.00 → 4.17 → 5.79`).
- **Root Cause**: Scaling an image to `round(w * scale)` and slicing `im.crop((round(x), round(y), ...))` snaps continuous zoom motion onto discrete integer pixel boundaries.
- **Fix (Built into `render_circular_promo.py`)**: Use Pillow's true sub-pixel floating-point `box=(x0, y0, x1, y1)` parameter in `im.resize(size, Image.Resampling.LANCZOS, box=...)`. Frame-to-frame diff `std` drops by 20–50× (from `~0.80` down to `~0.02`).

## 2. Fixed Per-Shot Zoom Turns Fast 5–8 Frame Cuts Into Violent Lurches
- **Symptom**: Climax montage segments feel shaky or "pumping".
- **Root Cause**: Applying a constant `1.000 → 1.028` zoom per shot regardless of duration turns a 5-frame (`0.20s`) shot into a violent `14%/sec` zoom punch (`diff ≈ 9–11`), snapping back to `1.000` on the next cut.
- **Fix (Built into `render_circular_promo.py`)**:
  - Rapid still cuts (`<= 8 frames`), PNG sequences, and video clips lock strictly at **`1.0x`**.
  - Longer still shots (`>= 9 frames`) use a calm, duration-proportional glide (`0.008 / sec`, e.g., `1.000 → 1.004` over `0.50s`).

## 3. Single-Pass Continuous CFR Pipe + Post-Input `-ss` Seeking
- **Symptom**: `ffprobe` reports odd fractional `avg_frame_rate` (e.g., `1772544/73855`) or a frozen frame 0 on an H.264 clip cut.
- **Root Cause**:
  1. Stitching 36–38 individually encoded `.mp4` clips via the `concat` demuxer with `-t` can introduce container tick drift.
  2. Placing `-ss` *before* `-i` uses fast keyframe seek, which occasionally stalls on frame 0 of short 5s AI video clips.
- **Fix (Built into `render_circular_promo.py`)**:
  1. Pipe all 502 or 577 RGB frames continuously into **one** `libx264` CFR encode pass, then mux audio with `-c:v copy -c:a copy -shortest`. Result: exact `25/1` or `24/1` fps with `0` non-uniform frame intervals.
  2. Place `-ss` *after* `-i` for short 5s clips for frame-accurate decoding with zero frame-0 hiccup.

## 4. Direct Start-Frame Upload vs. Loose Canvas Reference Chips
- **Symptom**: AI video generator invents a completely new camera angle and breaks the `y ≈ 54%` circular horizon.
- **Root Cause**: On infinite-canvas AI web apps (such as Doubao Work Canvas), inserting an image via "reference canvas asset" treats it as a loose style/subject reference rather than a locked first frame.
- **Fix**: Either use **native First/End Keyframe mode** (Kling / Jimeng, optionally with GPT-generated `sceneXX_end.png`), use **direct `+ → Upload File` attachment** paired with the ironclad fixed-tripod prompt in [art_bibles_and_prompts.md](./art_bibles_and_prompts.md), or use **1:1 PNG image sequences** (`animations/manifest.json`) for 100% pixel-exact horizon stability.
