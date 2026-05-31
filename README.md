# moviepy-studio

本地零云端的视频制作工具箱，基于 [`moviepy`](https://github.com/Zulko/moviepy) 2.x + `ffmpeg`。一个命令行 (`vtools.py`) 提供 22 个常用视频制作操作，**所有中文文字默认用系统中文字体渲染，不会出现方块**。

同时是一个可直接被 [Claude Code](https://claude.com/claude-code) / Hermes 等 agent 调用的 **skill**（见 `SKILL.md`）。

## 安装

```bash
git clone https://github.com/xtylerai2026-oss/moviepy-studio.git
cd moviepy-studio
bash scripts/setup.sh        # 创建 venv 并安装 moviepy，需要系统已装 ffmpeg
```

`setup.sh` 会在 `~/.local/share/moviepy-studio/venv` 建独立环境，最后打印 python 路径。之后：

```bash
PY="$HOME/.local/share/moviepy-studio/venv/bin/python"
"$PY" scripts/vtools.py <command> [options]
```

> 依赖：`ffmpeg` 必须在 PATH（`brew install ffmpeg` / `apt install ffmpeg`）。`autosub` 首次运行会自动安装 `faster-whisper` 并下载模型。

## 能力一览（22）

| 分类 | 命令 |
|------|------|
| 成片 | `textcard` 文字卡片 · `slideshow` 图文成片 |
| 字幕/文字 | `captions` 烧SRT · `overlay` 文字横幅 · `autosub` 本地whisper自动字幕 |
| 拼接/转场 | `concat` 硬切 · `xfade` 交叉淡入 · `transition` 6种转场 |
| 画面 | `watermark` 水印 · `pip` 画中画 · `vertical` 转竖屏 · `trim` 裁剪 · `speed` 变速 · `freeze` 定格 · `reverse` 倒放 · `colorgrade` 调色 |
| 音频 | `music` 配乐 · `extract-audio` 提取音频 · `audiofade` 淡入淡出 · `mix` 混音 |
| 导出 | `gif` · `thumbnail` 封面帧 |

完整参数与示例见 [`SKILL.md`](./SKILL.md)。

## 示例

```bash
# 竖屏文字卡片成片（抖音/小红书/Reels）
"$PY" scripts/vtools.py textcard --text "主标题" --subtitle "副标题" --out out.mp4

# 本地自动字幕并烧录（无需 API key）
"$PY" scripts/vtools.py autosub --video in.mp4 --out subs.srt --language zh --burn out.mp4

# 图文成片 + 背景乐
"$PY" scripts/vtools.py slideshow --images a.png b.png c.png --out out.mp4 --audio bgm.mp3
```

## 关键设计
- **中文字体自动处理**：`cjk_font()` 自动探测系统中文字体（macOS Hiragino/STHeiti，Linux Noto CJK/文泉驿），避免 `TextClip` 默认字体不含中文导致的方块问题。
- **共享 venv**：作为 skill 装在多处时共用同一环境，只需 `setup.sh` 一次。
- **统一输出**：H.264 (`libx264`) + AAC，兼容性最好。
- `vtools.py` 中的函数均可 `import` 复用。

## License
MIT
