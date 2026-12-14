---
name: circular-city-promo
description: >-
  End-to-end workflow and zero-jitter rendering engine for producing circular-horizon
  match-cut city promotional videos (1920x1080, live-action cinema or Chinese theatrical
  anime style). Use this skill when the user wants to plan, generate assets/prompts for,
  assemble, verify, or debug a circular-horizon city or cultural promo film using either
  the 38-shot 25fps bookend-rise pipeline (20.08s) or the 36-shot 24fps progressive-title
  pipeline (24.04s), supporting PNG image sequences, AI video clips, and still frames.
---

# Circular-Horizon City Promo Video Skill

Produce broadcast-clean 1080p circular-horizon match-cut city promotional videos with exact frame cadence, zero zoom jitter, and art-style-matched Chinese typography.

## Supported Production Lines

| Pipeline | Specs | Structure | Default Typography |
| :--- | :--- | :--- | :--- |
| **`opus55_bookend`** | `1920x1080`, `25 fps`, `502 frames`, `20.08s` | 37 unique scenes (`scene01`–`scene37`); Shot 38 rises `scene01` from below with a 3-beat closing sequence | Per-shot titles (`city_card`) + 3-beat rising ending |
| **`claude56_progressive`** | `1920x1080`, `24 fps`, `577 frames`, `24.04s` | 36 distinct scenes (`scene01`–`scene36`), optional `slot_order` remapping | Silent S01–S15, curved growing phrases S16–S35, serene closing title S36 |

Timeline templates live in [templates/](./templates/).

---

## End-to-End Workflow

### Step 1: Fact-Check City Icons & Choose Art Direction
1. Verify every landmark, dish, intangible cultural heritage item, and recent local highlight against reliable sources — **zero geographic or cultural errors**.
2. Choose one cohesive visual bible across all scenes before generating any images:
   - **Live-Action Editorial Macro Cinema** (paired with `typography_style: "editorial"`)
   - **Chinese Theatrical Anime Film** (`《长安三万里》× 新海诚` painterly glow, paired with `typography_style: "anime"`)
3. Load [references/art_bibles_and_prompts.md](./references/art_bibles_and_prompts.md) to generate the copy-paste GPT art bible, per-scene prompts, optional `_end.png` keyframes, and locked-arc image-to-video prompts.
4. Enforce the non-negotiable geometry contract on every frame:
   - Exact `16:9` (`1920x1080`), zero text/watermarks.
   - Convex circular horizon apex locked at **`y ≈ 54%`** (`anchor: [0.5, 0.54]`).
   - Clean, uncluttered upper `46%` for title legibility.
   - For `opus55_bookend`, `scene01` top 24 rows must have uniform sky color (`RGB std < 15`) so Shot 38 rises seamlessly.

### Step 2: Prepare Project Workspace, Fonts & Audio
1. Initialize a city project folder with `images/`, `videos/` (optional), `animations/` (optional PNG sequences + `manifest.json`), `fonts/`, `audio/`, `exports/`, a copied timeline from [templates/](./templates/), and a `job.json` based on [templates/job_opus55_anime.example.json](./templates/job_opus55_anime.example.json) or [templates/job_claude56_cinema.example.json](./templates/job_claude56_cinema.example.json).
2. Download open-source OFL Chinese fonts if needed:
   ```bash
   python scripts/download_fonts.py --out-dir <project>/fonts
   ```
   See [references/typography_and_style.md](./references/typography_and_style.md) for font pairing (`MaShanZheng`, `ZCOOLXiaoWei`, `LXGWWenKai`, `KingHwaOldSong`).
3. Supply your licensed or reference-extracted soundtrack (`20.08s` for `opus55_bookend`, `24.04s` for `claude56_progressive`). To extract lossless audio from a local reference MP4:
   ```bash
   ffmpeg -i reference.mp4 -vn -c:a copy <project>/audio/score.m4a
   ```

### Step 3: Validate Assets & Auto-Calibrate Title Polarity
Run [scripts/calibrate_job.py](./scripts/calibrate_job.py) before rendering:
```bash
python scripts/calibrate_job.py --job <project>/job.json --write --sheet <project>/review_assets_qa.jpg
```
- Confirms every image and every PNG listed in `animations/manifest.json` exists and matches exact timeline frame counts.
- Measures luminance inside the exact title band and sets `ivory` vs `ink` polarity automatically.
- Checks `scene01` top-24-row uniformity for `opus55_bookend`.
- Inspect `review_assets_qa.jpg` visually before rendering.

### Step 4: Render 1080p Zero-Jitter Master
Run [scripts/render_circular_promo.py](./scripts/render_circular_promo.py):
```bash
python scripts/render_circular_promo.py \
  --job <project>/job.json \
  --output <project>/exports/city_promo_1080p.mp4 \
  --width 1920 --height 1080 --crf 15
```
Useful overrides:
- `--font <path> --font-size <px>`: quickly produce alternate typography editions (e.g., `MaShanZheng` calligraphy vs `ZCOOLXiaoWei` slim serif).
- `--subtitle-mode city_card|progressive|none` and `--typography-style anime|editorial`.
- `--no-audio`: render a silent picture check before audio is ready.

Media resolution order per shot:
1. **`animations/manifest.json` PNG sequence** (1:1 exact frames at `1.0x`, zero crop/drift).
2. **`videos/sceneNN.mp4`** (accurate post-input `-i ... -ss` seek at `1.0x`, verified long enough).
3. **`images/sceneNN.png`** (`<=8` frames strictly `1.0x`; `>=9` frames sub-pixel floating-point Lanczos glide at `0.008/sec`).

### Step 5: Verify Cadence, Smoothness & Visual QA
1. Run [scripts/verify_film.py](./scripts/verify_film.py):
   ```bash
   python scripts/verify_film.py --video <project>/exports/city_promo_1080p.mp4 --timeline <project>/timeline.json
   ```
   Confirm `passed: true`, `non_uniform_intervals: 0`, exact frame count & CFR `fps`, and empty `jitter_warnings`.
2. Visually inspect BOTH the generated `*_work/contact_sheet.jpg` AND the final `.mp4` playback to verify zero title-horizon collisions, zero watermarks, and smooth motion on all animated shots.

For troubleshooting jitter, AI video arc drift, or frame-cadence glitches, read [references/engineering_lessons.md](./references/engineering_lessons.md).
