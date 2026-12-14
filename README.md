# Circular City Promo Skill (`circular-city-promo-skill`)

> **一站式「圆弧地平线匹配剪辑」城市宣传片 AI Agent Skill — 克隆即可用，只需替换素材一键直出同款 1080p 城市宣传片！**  
> An end-to-end, zero-jitter Agent Skill & rendering toolkit for creating viral **circular-horizon match-cut city promotional films** in both **Live-Action Macro Cinema** and **Chinese Theatrical Anime (`国风院线动漫`)** styles.

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-green.svg)](#1-环境依赖--requirements)
[![FFmpeg](https://img.shields.io/badge/FFmpeg-Required-orange.svg)](#1-环境依赖--requirements)

---

## 实测成片效果展示 | Showcase (Zero-Watermark 1080p Masters)

只要替换 `images/scene01.png` ~ `scene37.png`（可选加入动态短片或 PNG 连续帧），即可零代码一键复刻以下任意一种同款质感：

### 1. 《中国·湘潭》38 镜人文写实版（`opus55_bookend · 25fps · 20.08s · 复古宋体`）
> 首尾呼应自下而上升起（`千载莲城 → 湘超加冕 → 中国·湘潭`），完整配置范本见 [templates/job_xiangtan_full_38shots.example.json](./templates/job_xiangtan_full_38shots.example.json)。

![中国·湘潭 38镜缩略图总览](./assets/showcase_xiangtan.jpg)

### 2. 《中国·永州》38 镜国风院线动漫版（`opus55_bookend · 25fps · PNG序列帧 · 国漫毛笔发光字`）
> 融合《长安三万里》× 新海诚厚涂光影与 `animations/manifest.json` 1:1 PNG 连续动画（零 AI 视频漂移），配合 `MaShanZheng` 毛笔柔金发光排版。

![中国·永州 38镜国漫缩略图总览](./assets/showcase_yongzhou_anime.jpg)

### 3. 《中国·长沙》36 镜电影渐进字幕版（`claude56_progressive · 24fps · 24.04s · 贴弧弯字`）
> S01–S15 纯享视觉开篇 → S16–S35 贴合圆弧渐进放大弯字（`山水洲城 → 烟火奔涌 → 不止一面`） → S36 橘子洲头日出定格 `中国·长沙`。

![中国·长沙 36镜缩略图总览](./assets/showcase_changsha.jpg)

---

## 3 分钟做出你的同款视频（仅替换素材即可） | 3-Minute Swap-and-Render Guide

不想写代码？拿到本仓库后只需 **3 步**：

1. **安装依赖与开源字体**（首次运行一次即可）：
   ```bash
   git clone https://github.com/iori-dot/circular-city-promo-skill.git
   cd circular-city-promo-skill
   pip install -r requirements.txt
   python scripts/download_fonts.py --out-dir my_city/fonts
   ```
2. **替换你的城市素材**：
   - 把 `templates/timeline_opus55_25fps_38shots.json` 和 `templates/job_xiangtan_full_38shots.example.json` 复制到 `my_city/`（重命名为 `job.json`）；
   - 按 [references/art_bibles_and_prompts.md](./references/art_bibles_and_prompts.md) 让 AI 生成你的城市 **37 张 `1920×1080` 圆弧图**（弧顶锁定 `y=54%`），直接替换放入 `my_city/images/scene01.png` ~ `scene37.png`；
   - 可选：把重点镜头的动态视频放入 `my_city/videos/sceneNN.mp4`（或 PNG 连续帧放入 `my_city/animations/`）；把 20.08s 配乐放入 `my_city/audio/reference-score.m4a`；
   - 在 `my_city/job.json` 里把每镜 `title` 和片尾 `ending_copy` 改成你的城市名与地标名。
3. **自动校准字色 + 一键零抖动直出 1080p 成片**：
   ```bash
   # 自动识别每张图天空明暗并校准白字/墨字
   python scripts/calibrate_job.py --job my_city/job.json --write --sheet my_city/review_qa.jpg

   # 一键单通道 25fps 零抖动直出 1080p 成片
   python scripts/render_circular_promo.py \
     --job my_city/job.json \
     --output my_city/exports/my_city_1080p.mp4 \
     --width 1920 --height 1080 --crf 15

   # 自动核验帧数、帧率、音轨与零抖动
   python scripts/verify_film.py \
     --video my_city/exports/my_city_1080p.mp4 \
     --timeline my_city/timeline_opus55_25fps_38shots.json
   ```

---

## 安装为 AI Agent Skill | Install as an Agent Skill

将本仓库克隆到你所用 AI Agent 的 `skills/` 目录即可自动加载：

- **Antigravity**:
  ```bash
  git clone https://github.com/iori-dot/circular-city-promo-skill.git .agents/skills/circular-city-promo
  ```
- **Claude Code / Cursor / Codex**:
  ```bash
  git clone https://github.com/iori-dot/circular-city-promo-skill.git ~/.claude/skills/circular-city-promo
  ```

安装后只需对 Agent 说：
> “用 `circular-city-promo` skill 帮我策划并制作一支《中国·XX》国风动漫（或写实电影）圆弧宣传片。”

---

## 核心特性 | Technical Highlights

- **双产线原生支持**：
  - `opus55_bookend`（`25fps · 502 帧 · 20.08s · 38 镜`，S38 自下而上亚像素平滑升起呼应）
  - `claude56_progressive`（`24fps · 577 帧 · 24.04s · 36 镜`，贴弧渐进放大弯字 + `slot_order` 无损调序）
- **三源无缝混编**：`animations/manifest.json` 1:1 PNG 连续动画 > `.mp4` 动态视频（输入后帧精确 `-ss` 解码）> `1920×1080` 高清静图。
- **工程级零抖动渲染**：
  - 亚像素浮点 Lanczos 采样，彻底消灭 `round()` 整数像素跳步抖动；
  - `≤8 帧` 快切镜与动效镜严格锁死 `1.0×`，长静图按秒极柔微推（`0.008/s`）；
  - 单通道连续 `libx264` CFR 编码直出，实测 `non_uniform_intervals = 0`。
- **画风自适应双排版引擎**：`anime`（院线国漫去噪微光 + 青花墨韵 + 居中定制圆点 `·`）与 `editorial`（人文活字质感 + 凸弧贴合变形）。

---

## 目录结构 | Repository Structure

```text
circular-city-promo-skill/
├── SKILL.md                                   # AI Agent Skill 主入口
├── README.md                                  # 项目说明与效果展示
├── requirements.txt                           # Python 依赖
├── LICENSE                                    # MIT 开源协议
├── assets/                                    # 湘潭 / 永州动漫 / 长沙 三套实测成片缩略图总览
│   ├── showcase_xiangtan.jpg
│   ├── showcase_yongzhou_anime.jpg
│   └── showcase_changsha.jpg
├── scripts/
│   ├── render_circular_promo.py               # 统一双产线零抖动单通道 1080p 渲染器
│   ├── calibrate_job.py                       # 素材/序列帧校验 + 字色明暗极性自动校准 + 拼图生成
│   ├── verify_film.py                         # 帧率/帧数/音轨/帧间隔与平滑度自动质检
│   └── download_fonts.py                      # 免费 OFL 中文字体一键下载工具
├── templates/
│   ├── timeline_opus55_25fps_38shots.json     # 25fps 502帧 38镜时间轴模板（含 S38 升起关键帧）
│   ├── timeline_claude56_24fps_36shots.json   # 24fps 577帧 36镜时间轴模板
│   ├── job_xiangtan_full_38shots.example.json # 湘潭完整 38 镜可直接替换素材的模板
│   ├── job_opus55_anime.example.json          # 国漫 38 镜模板范例
│   ├── job_claude56_cinema.example.json       # 长沙 36 镜渐进字幕模板范例
│   └── animations_manifest.example.json       # PNG 连续动画清单模板
└── references/
    ├── art_bibles_and_prompts.md              # 写实与国漫双画风 GPT 提示词圣经、尾帧规范与死锁圆弧 I2V 提示词
    ├── typography_and_style.md                # 字体搭配、光晕配色与极性校准指南
    └── engineering_lessons.md                 # 零抖动渲染与锁弧防漂移实战经验总结
```

---

## 合规说明 | Compliance & Credits

- 时间轴结构灵感致敬社区开源的圆弧地平线城市宣传片工作流（如 `Opus5.5-Promo-skill`）。
- 本仓库仅包含开源脚本、时间轴配置、提示词圣经与无水印效果缩略图，**不含任何第三方受版权保护的音视频或商业字库**；免费开源中文字体（SIL OFL）通过 `scripts/download_fonts.py` 按需拉取，配乐请使用自有授权音频或本地通过 `ffmpeg -i ref.mp4 -vn -c:a copy audio/score.m4a` 提取。
