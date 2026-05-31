---
name: moviepy-studio
description: 用 moviepy + ffmpeg 制作/编辑视频的本地工具箱。支持文字卡片成片(渐变背景+中文标题+淡入)、给视频烧录SRT字幕、多片段拼接、加背景音乐、转竖屏(抖音/小红书/Reels)、提取音频。已内置中文字体处理(避免方块)。Trigger on 制作视频, 做视频, 视频剪辑, 加字幕, 烧字幕, 拼接视频, 合并视频, 配背景音乐, 转竖屏, 文字卡片, title card, compose video, burn subtitles, concat clips, add music, vertical video, moviepy.
---

# moviepy-studio

本地零云端的视频制作工具箱，基于 `moviepy 2.x` + `ffmpeg`。所有中文文字默认用系统中文字体渲染，不会出现方块。

## 第一次使用：初始化环境（只需一次）

```bash
bash scripts/setup.sh
```

它会在 `~/.local/share/moviepy-studio/venv` 创建独立 venv 并装好 moviepy，最后打印该 venv 的 python 路径。Hermes 和 Claude Code 两份 skill 共享同一个 venv，只需初始化一次。检查 ffmpeg 是否就绪（缺则提示 `brew install ffmpeg`）。

之后所有命令都用这个 venv 的 python 运行：

```bash
PY="$HOME/.local/share/moviepy-studio/venv/bin/python"
```

## 命令一览（`vtools.py`）

所有子命令都接受 `--font <字体路径>` 覆盖默认中文字体（默认自动探测系统字体）。

### 1. 文字卡片成片 textcard
渐变背景 + 标题 + 副标题（淡入）。适合片头、口播封面、纯文字讲解。
```bash
"$PY" scripts/vtools.py textcard \
  --text "主标题" --subtitle "副标题" \
  --out out.mp4 --size 1080x1920 --duration 5 \
  --bg "20,30,80:10,140,150"          # 上色:下色 (RGB)，做竖直渐变
```

### 2. 烧录字幕 captions
把 SRT 字幕硬烧进视频底部。
```bash
"$PY" scripts/vtools.py captions --video in.mp4 --srt subs.srt --out out.mp4 \
  --font-size 48                       # 可选
```

### 3. 拼接片段 concat
按顺序拼接多个视频（自动统一到第一个的尺寸）。
```bash
"$PY" scripts/vtools.py concat --inputs a.mp4 b.mp4 c.mp4 --out out.mp4
```

### 4. 加背景音乐 music
给视频加 BGM，自动裁到视频时长。
```bash
"$PY" scripts/vtools.py music --video in.mp4 --audio bgm.mp3 --out out.mp4 \
  --volume 0.3                         # 0~1，默认 0.3
```

### 5. 转竖屏 vertical
缩放并加黑边letterbox到目标尺寸（默认 1080x1920），适配抖音/小红书/Reels/Shorts。
```bash
"$PY" scripts/vtools.py vertical --video in.mp4 --out out.mp4 --size 1080x1920
```

### 6. 提取音频 extract-audio
```bash
"$PY" scripts/vtools.py extract-audio --video in.mp4 --out audio.mp3
```

### 7. 图文成片 slideshow
多张图片→视频，自动letterbox + 交叉淡入转场，可选配乐。
```bash
"$PY" scripts/vtools.py slideshow --images a.png b.png c.png --out out.mp4 \
  --per 3 --fade 0.6 --size 1080x1920 --audio bgm.mp3   # audio 可选
```

### 8. 交叉淡入拼接 xfade
拼接多段视频，段间加交叉淡入转场（区别于 concat 的硬切）。
```bash
"$PY" scripts/vtools.py xfade --inputs a.mp4 b.mp4 --out out.mp4 --fade 0.8
```

### 9. 加水印/logo watermark
角落叠加图片水印。`--corner` = tl/tr/bl/br/center。
```bash
"$PY" scripts/vtools.py watermark --video in.mp4 --image logo.png --out out.mp4 \
  --corner br --scale 0.15 --opacity 0.85 --margin 40
```

### 10. 裁剪 trim
截取时间段。
```bash
"$PY" scripts/vtools.py trim --video in.mp4 --out out.mp4 --start 3 --end 12
```

### 11. 变速 speed
`--factor 2`=2倍速，`0.5`=慢放。
```bash
"$PY" scripts/vtools.py speed --video in.mp4 --out out.mp4 --factor 2
```

### 12. 文字横幅 overlay
在某时间段叠加一条文字（区别于 captions 的整条SRT）。`--position` = top/center/bottom。
```bash
"$PY" scripts/vtools.py overlay --video in.mp4 --out out.mp4 \
  --text "限时优惠" --start 2 --end 6 --position top --color "#ffd400"
```

### 13. 导出 GIF gif
```bash
"$PY" scripts/vtools.py gif --video in.mp4 --out out.gif --start 1 --end 4 --fps 12 --width 480
```

### 14. 封面帧 thumbnail
抽取某时刻为图片（做封面/缩略图）。
```bash
"$PY" scripts/vtools.py thumbnail --video in.mp4 --out cover.png --t 2.5
```

### 15. 画中画 pip
把一个视频/图片叠在另一个视频上（反应视频、对话框）。`--corner` = tl/tr/bl/br/center。
```bash
"$PY" scripts/vtools.py pip --base main.mp4 --overlay cam.mp4 --out out.mp4 \
  --corner tr --scale 0.3 --start 0 --opacity 1.0
```

### 16. 转场拼接 transition
多段视频按转场拼接。`--kind` = fade / fadeblack / slideleft / slideright / slideup / slidedown。
```bash
"$PY" scripts/vtools.py transition --inputs a.mp4 b.mp4 c.mp4 --out out.mp4 \
  --kind slideleft --d 0.8
```

### 17. 调色 colorgrade
预设 `--preset` = warm/cool/vivid/bw/none，或手动 `--brightness/--contrast/--saturation`。
```bash
"$PY" scripts/vtools.py colorgrade --video in.mp4 --out out.mp4 --preset warm
"$PY" scripts/vtools.py colorgrade --video in.mp4 --out out.mp4 \
  --brightness 1.1 --contrast 0.2 --saturation 1.3
```

### 18. 定格 freeze
在某时刻定格画面若干秒。
```bash
"$PY" scripts/vtools.py freeze --video in.mp4 --out out.mp4 --t 3 --hold 2
```

### 19. 倒放 reverse
```bash
"$PY" scripts/vtools.py reverse --video in.mp4 --out out.mp4
```

### 20. 音频淡入淡出 audiofade
```bash
"$PY" scripts/vtools.py audiofade --video in.mp4 --out out.mp4 --fadein 1 --fadeout 1.5
```

### 21. 混音 mix
把配音(voice)和背景乐(bgm)混到视频上，bgm 自动裁时长+压低音量。
```bash
"$PY" scripts/vtools.py mix --video in.mp4 --out out.mp4 \
  --voice narration.mp3 --bgm music.mp3 --voice-volume 1.0 --bgm-volume 0.25
```

### 22. 自动字幕 autosub（本地 whisper）
用 faster-whisper 本地转录视频生成 SRT（无需云端/API key）。可选 `--burn` 直接烧进视频。
首次运行会自动安装 faster-whisper 并下载模型。`--model` = tiny/base/small/medium（越大越准越慢）。
```bash
"$PY" scripts/vtools.py autosub --video in.mp4 --out subs.srt \
  --model small --language zh --burn out.mp4   # --language 省略则自动检测
```
> 依赖：`faster-whisper`（首次自动装入 venv），模型权重会缓存到 `~/.cache`。

## 作为库使用（自定义复杂合成时）

`vtools.py` 里的函数都可 import：`text_card`, `burn_captions`, `concat`, `add_music`, `to_vertical`, `extract_audio`, `cjk_font()`。写自定义脚本时，用 `cjk_font()` 拿到可用中文字体路径再传给 `TextClip(font=...)`。

## 关键经验
- **中文字体**：moviepy 的 `TextClip` 默认字体不含中文，必须显式传 `font=` 指向中文字体，否则中文显示为方块 □。本工具箱已用 `cjk_font()` 自动处理（macOS: Hiragino/STHeiti；Linux: Noto CJK / 文泉驿）。
- **依赖**：`ffmpeg` 必须在 PATH（编码/转码全靠它）。
- **输出**：统一 H.264 (`libx264`) + AAC，兼容性最好。
