# Adaptive Typography & Contrast Calibration Guide

Match typography treatment to the film's visual style so titles feel native to the frame rather than pasted on top.

---

## 1. Recommended Open-Source Fonts (`scripts/download_fonts.py`)

| Font File | Style | Best For | Middle Dot (`·`) Handling |
| :--- | :--- | :--- | :--- |
| **`MaShanZheng-Regular.ttf`** | Expressive Chinese brush calligraphy (OFL) | Chinese Theatrical Anime (`《长安三万里》`/`《白蛇》` energy) | Auto-rendered as centered custom vector dot by `render_circular_promo.py` |
| **`ZCOOLXiaoWei-Regular.ttf`** | Ethereal slim classical-modern serif (OFL) | Makoto Shinkai / poetic lyrical anime | Auto-rendered as centered custom vector dot |
| **`LXGWWenKai-Medium.ttf`** | Warm literary Kai script (OFL, full CJK coverage) | Universal fallback glyph font + gentle literary titles | Native full support |
| **`KingHwaOldSong.ttf`** *(user-supplied)* | Vintage Songti / Ming editorial serif | Live-action macro cinema (`Opus 5.5` / `Claude 5.6` classic style) | Native full support |

---

## 2. Two Built-In Typography Styles (`typography_style`)

### A. `anime` (Clean Luminous Theatrical Anime)
- **No grungy distress noise** (distress clashes with clean luminous anime cel/painterly skies).
- **Dark / saturated anime skies (`ivory`)**:
  - Foreground: moonlight-ivory `#FFFAEC`
  - Bloom: soft warm champagne-gold aura `#FFDE94` (`GaussianBlur radius=11–15`)
  - Separation: gentle deep twilight drop-shadow `#08122E` (`dy=+3px, radius=8`)
- **Bright / pastel morning skies (`ink`)**:
  - Foreground: poetic deep Qinghua/midnight-indigo `#1C283A` (avoids harsh pure `#000000`)
  - Halo: soft sunlit parchment mist `#FFFDF6` (`radius=7`)

### B. `editorial` (Classic Vintage Print / Cinema Serif)
- 3x oversampled glyphs with deterministic subtle letterpress ink texture (`seed` locked per shot so texture never flickers across frames).
- Optional convex curved baseline (`curved=True`) hugging the `y ≈ 54%` horizon arc for `progressive` mode (`claude56_progressive`).
- Soft low-opacity separation shadow (`ivory` dark shadow `36%`, `ink` warm lift `16%`) to stay crisp over sparks, steam, and fine textures.

---

## 3. Luminance Polarity Calibration (`scripts/calibrate_job.py`)

Never guess `ivory` vs `ink` by eye alone. Measure mean Rec.601 luminance in the exact title placement zone:
- `city_card` mode: `y = 190..350`, `x = 25%..75%`
- `progressive` mode: `y = 340..530`, `x = 25%..75%`

Rule of thumb:
- `lum > 150` → **`ink`**
- `lum <= 150` → **`ivory`** (on rich saturated Shinkai cobalt/violet skies around `lum 115–145`, moonlight-ivory pops much better than dark ink!)
