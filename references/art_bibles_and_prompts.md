# Art Bibles, Keyframe Guidelines & Locked-Arc I2V Prompts

Use these battle-tested prompt templates to keep 36–38 shots visually unified and geometrically locked on the `y ≈ 54%` circular horizon.

---

## 1. Non-Negotiable Geometry & Safety Contract (Apply to Every Art Style)

Include these 6 rules in your first message to an image model (GPT Image, Midjourney, Kling Image, etc.) before sending per-scene prompts:

1. **Aspect Ratio & Clean Frame**: Strictly `16:9` (`1920×1080`), edge-to-edge full bleed — no letterbox bars, borders, collages, or frames.
2. **Zero Text & Zero Watermarks**: No Chinese/English letters, numbers, shop signs, calligraphy text, stamps, logos, or watermarks anywhere in the image. (For cultural artifacts like bamboo slips, steles, or folding fans, render abstract artistic strokes/chiseling textures rather than garbled characters.)
3. **Locked Convex Circular Horizon (`y ≈ 54%`)**: Level eye-line or macro symmetrical framing. The bottom ~46% of the frame forms a broad, gentle, symmetrical convex dome/arc whose center apex sits cleanly at **`y = 54%`** from the top and slopes evenly down to the bottom-left and bottom-right corners. Never tilt diagonally or float a small isolated sphere in mid-air.
4. **Clean Upper 46% Title Safe Zone**: Keep `y = 0%–46%` (especially `y = 15%–42%`, horizontally centered) clean, serene, and uncluttered so titles read crisply without colliding with spires, moons, or foreground clutter.
5. **Bookend Top-Sky Uniformity (`opus55_bookend` `scene01` only)**: The top 10% (`~108 px`) of `scene01.png` must be a smooth, nearly uniform sky gradient (RGB std < 15) so the closing vertical rise animation (`Shot 38`) blends invisibly into the solid sky fill.
6. **Motion/Static Layer Separation (Dynamic Shots)**: For shots that will be animated, keep the lower `y = 54%` arc rigid and sharply defined while placing movable elements (steam, clouds, sparks, boat, egret, petals, wind turbine blades, river traffic light trails, drumsticks) cleanly separated above or within the arc.

---

## 2. Art Bible A — Chinese Theatrical Anime Film (`国风院线动画电影厚涂光影风`)

Best paired with `typography_style: "anime"` (`MaShanZheng` calligraphy or `ZCOOLXiaoWei` slim serif).

```text
画风圣经：顶级新中式院线动画电影厚涂光影风（融合《长安三万里》《深海》的东方诗意厚涂笔触 + 新海诚《你的名字》《铃芽之旅》级通透丁达尔光影、璀璨高光与精致美食光泽）。
- 既有细腻手绘动画线条与清透赛璐璐光影，又有丰富大气透视、云雾层次与电影色彩分级；
- 严禁廉价扁平矢量风、严禁低幼 Q 版、严禁 3D 塑料渲染感、严禁写实照片拼贴感。
- 严格 16:9 横屏，零文字零水印，下方饱满对称上凸圆弧顶点严格锁定在画面高度 54% 处，上方 46% 保持通透洁净留白。
```

---

## 3. Art Bible B — Editorial Live-Action Macro Cinema (`人文电影实拍微距风`)

Best paired with `typography_style: "editorial"` (`KingHwaOldSong` or editorial Songti).

```text
画风圣经：院线人文纪录片 35mm 胶片实拍微距/长焦摄影美学（Arri Alexa / Zeiss Master Prime 质感），克制高级的自然侧逆光与空气透视。
- 真实物理材质（陶泥、青砖、古帛、青铜、热汤、烟花、水镜倒影），绝不过度 HDR 或塑料 AI 味；
- 严格 16:9 横屏，零文字零水印，下方对称上凸大圆弧顶点严格锁定在画面高度 54% 处，上方 46% 留白纯净、明暗极性明确，便于复古宋体叠加。
```

---

## 4. Generating Matching Dynamic End Frames (`sceneXX_end.png`) & PNG Sequences

When generating dynamic keyframes (`sceneXX_end.png`) or 1:1 PNG animation sequences (`animations/frames/sceneXX/%04d.png`):

```text
基于对应首帧原图做微调编辑，生成动态尾帧 / 连续帧：
【绝对铁律】：机位、景别、光影色调、以及画面下方 y=54% 的圆弧轮廓位置与形状必须 100% 像素级重合、纹丝不动！
仅推进上方或局部可动元素（如扁舟向左平移、飞鸟掠过、热气升腾、彩穗微扬、风车叶片顺时针旋转约 60°、朝霞云雾右移、花瓣飘落）的自然运动状态。
```

### `animations/manifest.json` Contract
- `frames` must match the exact frame count of that shot in `timeline.json`.
- `png_files` are relative to `animations/manifest.json`, ordered `0000.png` .. `NNNN.png`, consumed 1:1 at `1.0x` scale.
- Unlisted shots automatically fall back to `videos/sceneNN.mp4` (if present and long enough) or `images/sceneNN.png`.

---

## 5. Ironclad Locked-Arc Image-to-Video (I2V) Prompt Pattern

When animating stills via AI video generators (Doubao Seedance, Kling, Jimeng, etc.):

1. **Always use First-Frame / Start-End Keyframe mode or Direct File Upload** — avoid loose "canvas reference chip" modes that allow the model to recompose or tilt the horizon!
2. **Never include camera-move words** (`航拍飞行`, `推拉摇移`, `镜头缩放`, `物体3D旋转`) that break the `y = 54%` match-cut horizon.
3. **Prepend the ironclad lock prefix to EVERY single I2V prompt**:

```text
严格以输入图片作为视频第一帧，100%忠实保留原图构图、视角、色彩与画面布局。三脚架固定机位绝对静止不动，严禁推拉摇移、严禁缩放旋转镜头，严禁重绘构图。画面下半部分的圆弧轮廓形状、高度与位置全程绝对锁定纹丝不动，仅让【此处填具体局部动态元素，例如：上方朝霞流云缓慢右移 / 桥面车流光轨极速拉丝飞驰 / 锅面热气袅袅升腾 / 烟花在弧顶夜空炸裂飘落】，一镜到底，无文字。
```
