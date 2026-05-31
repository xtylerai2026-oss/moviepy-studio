#!/usr/bin/env python3
"""moviepy-studio video toolkit.

CLI subcommands: textcard, captions, concat, music, vertical, extract-audio.
All functions are importable. Chinese text is rendered with an auto-detected
CJK font (avoids tofu boxes).
"""
import argparse
import os
import re
import sys

# CJK font candidates by platform (first existing wins). Override with --font or VTOOLS_FONT.
_FONT_CANDIDATES = [
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/System/Library/Fonts/STHeiti Medium.ttc",
    "/System/Library/Fonts/PingFang.ttc",
    "/System/Library/Fonts/Supplemental/Songti.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
]


def cjk_font(override: str | None = None) -> str:
    """Return a usable CJK font path. Raises if none found."""
    for cand in [override, os.environ.get("VTOOLS_FONT")] + _FONT_CANDIDATES:
        if cand and os.path.isfile(cand):
            return cand
    raise RuntimeError(
        "No CJK font found. Pass --font <path> or set VTOOLS_FONT. "
        "On Linux install e.g. fonts-noto-cjk."
    )


def _parse_size(s: str) -> tuple[int, int]:
    w, h = s.lower().split("x")
    return int(w), int(h)


def _gradient_frame(w: int, h: int, top, bot):
    import numpy as np
    ramp = np.linspace(0, 1, h)[:, None]
    col = (np.array(top) * (1 - ramp) + np.array(bot) * ramp)
    return np.repeat(col[:, None, :], w, axis=1).astype("uint8")


# ── core ops ────────────────────────────────────────────────────────────────

def text_card(text, subtitle, out, size=(1080, 1920), duration=5,
              bg=((20, 30, 80), (10, 140, 150)), font=None):
    from moviepy import ColorClip, TextClip, CompositeVideoClip
    from moviepy.video.fx import FadeIn
    f = cjk_font(font)
    w, h = size
    base = ColorClip((w, h), color=(0, 0, 0)).with_duration(duration)
    base = base.image_transform(lambda _f: _gradient_frame(w, h, bg[0], bg[1]))
    layers = [base]
    title = (TextClip(text=text, font=f, font_size=int(h * 0.042), color="white",
                      size=(w - 120, None), method="caption")
             .with_duration(duration).with_position(("center", int(h * 0.40))))
    layers.append(title)
    if subtitle:
        sub = (TextClip(text=subtitle, font=f, font_size=int(h * 0.024), color="#9fe3ff",
                        size=(w - 160, None), method="caption")
               .with_duration(duration).with_position(("center", int(h * 0.49)))
               .with_effects([FadeIn(min(1.5, duration / 2))]))
        layers.append(sub)
    clip = CompositeVideoClip(layers, size=size).with_duration(duration)
    clip.write_videofile(out, fps=24, codec="libx264", audio=False, logger=None)
    return out


def _parse_srt(path):
    """Return list of (start_sec, end_sec, text)."""
    def ts(t):
        h, m, rest = t.split(":")
        s, ms = rest.replace(",", ".").split(".")
        return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000.0
    blocks = re.split(r"\n\s*\n", open(path, encoding="utf-8-sig").read().strip())
    out = []
    for b in blocks:
        lines = [ln for ln in b.splitlines() if ln.strip()]
        if len(lines) < 2:
            continue
        idx = 0 if "-->" in lines[0] else 1
        if idx >= len(lines) or "-->" not in lines[idx]:
            continue
        a, _, c = lines[idx].partition("-->")
        text = "\n".join(lines[idx + 1:]).strip()
        if text:
            out.append((ts(a.strip()), ts(c.strip()), text))
    return out


def burn_captions(video, srt, out, font=None, font_size=48):
    from moviepy import VideoFileClip, TextClip, CompositeVideoClip
    f = cjk_font(font)
    clip = VideoFileClip(video)
    w, h = clip.size
    subs = []
    for start, end, text in _parse_srt(srt):
        t = (TextClip(text=text, font=f, font_size=font_size, color="white",
                      stroke_color="black", stroke_width=3,
                      size=(int(w * 0.9), None), method="caption")
             .with_start(start).with_duration(max(0.1, end - start))
             .with_position(("center", int(h * 0.82))))
        subs.append(t)
    final = CompositeVideoClip([clip, *subs])
    final.write_videofile(out, fps=clip.fps or 24, codec="libx264",
                          audio_codec="aac", logger=None)
    return out


def concat(inputs, out):
    from moviepy import VideoFileClip, concatenate_videoclips
    clips = [VideoFileClip(p) for p in inputs]
    target = clips[0].size
    norm = [c if c.size == target else c.resized(target) for c in clips]
    final = concatenate_videoclips(norm, method="compose")
    final.write_videofile(out, fps=clips[0].fps or 24, codec="libx264",
                          audio_codec="aac", logger=None)
    return out


def add_music(video, audio, out, volume=0.3):
    from moviepy import VideoFileClip, AudioFileClip
    from moviepy.audio.fx import MultiplyVolume
    clip = VideoFileClip(video)
    bgm = AudioFileClip(audio)
    if bgm.duration > clip.duration:
        bgm = bgm.subclipped(0, clip.duration)
    bgm = bgm.with_effects([MultiplyVolume(volume)])
    final = clip.with_audio(bgm)
    final.write_videofile(out, fps=clip.fps or 24, codec="libx264",
                          audio_codec="aac", logger=None)
    return out


def to_vertical(video, out, size=(1080, 1920)):
    from moviepy import VideoFileClip, ColorClip, CompositeVideoClip
    clip = VideoFileClip(video)
    tw, th = size
    scale = min(tw / clip.w, th / clip.h)
    scaled = clip.resized(scale)
    bg = ColorClip(size, color=(0, 0, 0)).with_duration(clip.duration)
    final = CompositeVideoClip([bg, scaled.with_position("center")], size=size)
    if clip.audio is not None:
        final = final.with_audio(clip.audio)
    final.write_videofile(out, fps=clip.fps or 24, codec="libx264",
                          audio_codec="aac", logger=None)
    return out


def extract_audio(video, out):
    from moviepy import VideoFileClip
    clip = VideoFileClip(video)
    if clip.audio is None:
        raise RuntimeError("Video has no audio track.")
    clip.audio.write_audiofile(out, logger=None)
    return out


# ── batch 2 ops ──────────────────────────────────────────────────────────────

def _fit_image(path, size, duration):
    """Letterbox an image onto a black frame of exactly `size`."""
    from moviepy import ImageClip, ColorClip, CompositeVideoClip
    img = ImageClip(path)
    tw, th = size
    scale = min(tw / img.w, th / img.h)
    img = img.resized(scale).with_position("center")
    bg = ColorClip(size, color=(0, 0, 0))
    return CompositeVideoClip([bg, img], size=size).with_duration(duration)


def slideshow(images, out, size=(1080, 1920), per=3.0, fade=0.6, fps=24, audio=None):
    """Images -> video. Letterboxed frames with crossfade transitions."""
    from moviepy import concatenate_videoclips, AudioFileClip
    from moviepy.video.fx import CrossFadeIn
    if not images:
        raise RuntimeError("No images given.")
    clips = [_fit_image(p, size, per) for p in images]
    if fade and len(clips) > 1:
        clips = [clips[0]] + [c.with_effects([CrossFadeIn(fade)]) for c in clips[1:]]
        final = concatenate_videoclips(clips, padding=-fade, method="compose")
    else:
        final = concatenate_videoclips(clips, method="compose")
    ac = None
    if audio:
        a = AudioFileClip(audio)
        a = a.subclipped(0, final.duration) if a.duration > final.duration else a
        final = final.with_audio(a)
        ac = "aac"
    final.write_videofile(out, fps=fps, codec="libx264", audio_codec=ac, logger=None)
    return out


def xfade(inputs, out, fade=0.8):
    """Concat clips with crossfade transitions between them."""
    from moviepy import VideoFileClip, concatenate_videoclips
    from moviepy.video.fx import CrossFadeIn
    clips = [VideoFileClip(p) for p in inputs]
    target = clips[0].size
    clips = [c if c.size == target else c.resized(target) for c in clips]
    clips = [clips[0]] + [c.with_effects([CrossFadeIn(fade)]) for c in clips[1:]]
    final = concatenate_videoclips(clips, padding=-fade, method="compose")
    final.write_videofile(out, fps=clips[0].fps or 24, codec="libx264",
                          audio_codec="aac", logger=None)
    return out


_CORNERS = {"tl": ("left", "top"), "tr": ("right", "top"),
            "bl": ("left", "bottom"), "br": ("right", "bottom"),
            "center": ("center", "center")}


def watermark(video, image, out, corner="br", margin=40, scale=0.15, opacity=0.85):
    """Overlay a logo/image watermark at a corner."""
    from moviepy import VideoFileClip, ImageClip, CompositeVideoClip
    clip = VideoFileClip(video)
    logo = ImageClip(image)
    logo = logo.resized(width=int(clip.w * scale)).with_duration(clip.duration)
    if opacity < 1:
        logo = logo.with_opacity(opacity)
    hx, hy = _CORNERS.get(corner, ("right", "bottom"))
    px = margin if hx == "left" else (clip.w - logo.w - margin) if hx == "right" else "center"
    py = margin if hy == "top" else (clip.h - logo.h - margin) if hy == "bottom" else "center"
    logo = logo.with_position((px, py))
    final = CompositeVideoClip([clip, logo])
    final.write_videofile(out, fps=clip.fps or 24, codec="libx264",
                          audio_codec="aac" if clip.audio else None, logger=None)
    return out


def trim(video, out, start=0.0, end=None):
    from moviepy import VideoFileClip
    clip = VideoFileClip(video)
    end = clip.duration if end is None else min(end, clip.duration)
    final = clip.subclipped(start, end)
    final.write_videofile(out, fps=clip.fps or 24, codec="libx264",
                          audio_codec="aac" if clip.audio else None, logger=None)
    return out


def speed(video, out, factor=2.0):
    from moviepy import VideoFileClip
    from moviepy.video.fx import MultiplySpeed
    clip = VideoFileClip(video).with_effects([MultiplySpeed(factor)])
    clip.write_videofile(out, fps=clip.fps or 24, codec="libx264",
                         audio_codec="aac" if clip.audio else None, logger=None)
    return out


def overlay_text(video, out, text, start=0.0, end=None, position="bottom",
                 font=None, font_size=54, color="white"):
    """Add a single text banner over a time range."""
    from moviepy import VideoFileClip, TextClip, CompositeVideoClip
    f = cjk_font(font)
    clip = VideoFileClip(video)
    end = clip.duration if end is None else min(end, clip.duration)
    pos_map = {"top": ("center", int(clip.h * 0.08)),
               "center": ("center", "center"),
               "bottom": ("center", int(clip.h * 0.82))}
    t = (TextClip(text=text, font=f, font_size=font_size, color=color,
                  stroke_color="black", stroke_width=3,
                  size=(int(clip.w * 0.9), None), method="caption")
         .with_start(start).with_duration(max(0.1, end - start))
         .with_position(pos_map.get(position, pos_map["bottom"])))
    final = CompositeVideoClip([clip, t])
    final.write_videofile(out, fps=clip.fps or 24, codec="libx264",
                          audio_codec="aac" if clip.audio else None, logger=None)
    return out


def to_gif(video, out, start=0.0, end=None, fps=12, width=480):
    from moviepy import VideoFileClip
    clip = VideoFileClip(video)
    end = clip.duration if end is None else min(end, clip.duration)
    clip = clip.subclipped(start, end).resized(width=width)
    clip.write_gif(out, fps=fps, logger=None)
    return out


def thumbnail(video, out, t=1.0):
    from moviepy import VideoFileClip
    VideoFileClip(video).save_frame(out, t=t)
    return out


# ── batch 3 ops ──────────────────────────────────────────────────────────────

def pip(base, overlay, out, corner="tr", scale=0.3, margin=40, start=0.0, opacity=1.0):
    """Picture-in-picture: overlay a video/image onto a base video."""
    from moviepy import VideoFileClip, ImageClip, CompositeVideoClip
    b = VideoFileClip(base)
    is_img = overlay.lower().endswith((".png", ".jpg", ".jpeg", ".webp", ".bmp"))
    ov = ImageClip(overlay) if is_img else VideoFileClip(overlay)
    ov = ov.resized(width=int(b.w * scale))
    ov = ov.with_duration(b.duration - start) if is_img else ov
    if opacity < 1:
        ov = ov.with_opacity(opacity)
    hx, hy = _CORNERS.get(corner, ("right", "top"))
    px = margin if hx == "left" else (b.w - ov.w - margin) if hx == "right" else "center"
    py = margin if hy == "top" else (b.h - ov.h - margin) if hy == "bottom" else "center"
    ov = ov.with_position((px, py)).with_start(start)
    final = CompositeVideoClip([b, ov])
    final.write_videofile(out, fps=b.fps or 24, codec="libx264",
                          audio_codec="aac" if b.audio else None, logger=None)
    return out


def _join2(a, b, kind, d):
    """Join two clips with a transition of length d. Returns composite clip."""
    from moviepy import CompositeVideoClip, ColorClip, concatenate_videoclips
    from moviepy.video.fx import CrossFadeIn, CrossFadeOut
    W, H = a.size
    if kind == "fadeblack":
        blk = ColorClip((W, H), color=(0, 0, 0)).with_duration(d)
        a2 = a.with_effects([CrossFadeOut(d / 2)])
        b2 = b.with_effects([CrossFadeIn(d / 2)])
        return concatenate_videoclips([a2, blk, b2], method="compose")
    start_b = a.duration - d
    b = b.with_start(start_b)
    if kind == "fade":
        b = b.with_effects([CrossFadeIn(d)])
    elif kind in ("slideleft", "slideright", "slideup", "slidedown"):
        def pos(t):
            p = min(max(t / d, 0.0), 1.0)  # t is clip-local; 0..1 over the slide
            if kind == "slideleft":
                return (int(W * (1 - p)), 0)
            if kind == "slideright":
                return (int(-W * (1 - p)), 0)
            if kind == "slideup":
                return (0, int(H * (1 - p)))
            return (0, int(-H * (1 - p)))
        b = b.with_position(pos)
    total = a.duration + b.duration - d
    return CompositeVideoClip([a, b], size=a.size).with_duration(total)


def transition(inputs, out, kind="fade", d=0.8):
    from moviepy import VideoFileClip
    clips = [VideoFileClip(p) for p in inputs]
    target = clips[0].size
    clips = [c if c.size == target else c.resized(target) for c in clips]
    acc = clips[0]
    for nxt in clips[1:]:
        acc = _join2(acc, nxt, kind, d)
    acc.write_videofile(out, fps=clips[0].fps or 24, codec="libx264",
                        audio_codec="aac", logger=None)
    return out


_PRESETS = {
    "warm":  dict(mult=(1.12, 1.0, 0.88), sat=1.1, contrast=0.05),
    "cool":  dict(mult=(0.9, 1.0, 1.15), sat=1.05, contrast=0.05),
    "vivid": dict(mult=(1.0, 1.0, 1.0), sat=1.4, contrast=0.15),
    "bw":    dict(bw=True),
    "none":  dict(),
}


def _saturate(get_frame, t, amount):
    import numpy as np
    f = get_frame(t).astype("float32")
    gray = f @ np.array([0.299, 0.587, 0.114], dtype="float32")
    out = gray[..., None] + (f - gray[..., None]) * amount
    return np.clip(out, 0, 255).astype("uint8")


def colorgrade(video, out, preset="none", brightness=1.0, contrast=0.0, saturation=1.0):
    from moviepy import VideoFileClip
    from moviepy.video.fx import MultiplyColor, LumContrast, BlackAndWhite
    clip = VideoFileClip(video)
    cfg = _PRESETS.get(preset, {})
    if cfg.get("bw"):
        clip = clip.with_effects([BlackAndWhite()])
    else:
        mult = cfg.get("mult")
        sat = saturation * cfg.get("sat", 1.0)
        con = contrast + cfg.get("contrast", 0.0)
        if mult:  # per-channel tint via transform
            import numpy as np
            m = np.array(mult, dtype="float32")
            clip = clip.image_transform(lambda f: np.clip(f.astype("float32") * m, 0, 255).astype("uint8"))
        if brightness != 1.0:
            clip = clip.with_effects([MultiplyColor(brightness)])
        if abs(sat - 1.0) > 1e-3:
            clip = clip.transform(lambda gf, t: _saturate(gf, t, sat))
        if abs(con) > 1e-3:
            clip = clip.with_effects([LumContrast(0, con, 127)])
    clip.write_videofile(out, fps=clip.fps or 24, codec="libx264",
                         audio_codec="aac" if clip.audio else None, logger=None)
    return out


def freeze(video, out, t=1.0, hold=2.0):
    from moviepy import VideoFileClip
    from moviepy.video.fx import Freeze
    clip = VideoFileClip(video).with_effects([Freeze(t=t, freeze_duration=hold)])
    clip.write_videofile(out, fps=clip.fps or 24, codec="libx264",
                         audio_codec="aac" if clip.audio else None, logger=None)
    return out


def reverse(video, out):
    from moviepy import VideoFileClip
    from moviepy.video.fx import TimeMirror
    clip = VideoFileClip(video).with_effects([TimeMirror()])
    clip.write_videofile(out, fps=clip.fps or 24, codec="libx264",
                         audio_codec="aac" if clip.audio else None, logger=None)
    return out


def audio_fade(video, out, fadein=1.0, fadeout=1.0):
    from moviepy import VideoFileClip
    from moviepy.audio.fx import AudioFadeIn, AudioFadeOut
    clip = VideoFileClip(video)
    if clip.audio is None:
        raise RuntimeError("Video has no audio track.")
    fx = []
    if fadein > 0:
        fx.append(AudioFadeIn(fadein))
    if fadeout > 0:
        fx.append(AudioFadeOut(fadeout))
    clip = clip.with_audio(clip.audio.with_effects(fx))
    clip.write_videofile(out, fps=clip.fps or 24, codec="libx264",
                         audio_codec="aac", logger=None)
    return out


def mix(video, out, voice=None, bgm=None, voice_volume=1.0, bgm_volume=0.25):
    """Mix a voiceover and/or background music onto a video."""
    from moviepy import VideoFileClip, AudioFileClip, CompositeAudioClip
    from moviepy.audio.fx import MultiplyVolume
    clip = VideoFileClip(video)
    tracks = []
    if clip.audio is not None:
        tracks.append(clip.audio)
    if voice:
        a = AudioFileClip(voice).with_effects([MultiplyVolume(voice_volume)])
        tracks.append(a)
    if bgm:
        b = AudioFileClip(bgm)
        b = b.subclipped(0, clip.duration) if b.duration > clip.duration else b
        tracks.append(b.with_effects([MultiplyVolume(bgm_volume)]))
    if not tracks:
        raise RuntimeError("Nothing to mix: provide --voice and/or --bgm.")
    clip = clip.with_audio(CompositeAudioClip(tracks))
    clip.write_videofile(out, fps=clip.fps or 24, codec="libx264",
                         audio_codec="aac", logger=None)
    return out


def _fmt_ts(sec):
    h = int(sec // 3600); m = int((sec % 3600) // 60)
    s = int(sec % 60); ms = int(round((sec - int(sec)) * 1000))
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def autosub(video, out_srt, model="small", language=None, burn=None, font=None):
    """Local transcription with faster-whisper -> SRT. Optionally burn into video."""
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        import subprocess
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "faster-whisper"], check=True)
        from faster_whisper import WhisperModel
    import subprocess, tempfile, os as _os
    # extract audio to wav for robust decoding
    wav = tempfile.mktemp(suffix=".wav")
    subprocess.run(["ffmpeg", "-y", "-i", video, "-ar", "16000", "-ac", "1", wav],
                   check=True, capture_output=True)
    m = WhisperModel(model, device="cpu", compute_type="int8")
    segments, _info = m.transcribe(wav, language=language, vad_filter=True)
    lines = []
    for i, seg in enumerate(segments, 1):
        lines.append(f"{i}\n{_fmt_ts(seg.start)} --> {_fmt_ts(seg.end)}\n{seg.text.strip()}\n")
    open(out_srt, "w", encoding="utf-8").write("\n".join(lines))
    _os.unlink(wav)
    if burn:
        burn_captions(video, out_srt, burn, font=font)
        return burn
    return out_srt


# ── CLI ─────────────────────────────────────────────────────────────────────

def main(argv=None):
    p = argparse.ArgumentParser(prog="vtools", description="moviepy-studio toolkit")
    sub = p.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("textcard")
    c.add_argument("--text", required=True)
    c.add_argument("--subtitle", default="")
    c.add_argument("--out", required=True)
    c.add_argument("--size", default="1080x1920")
    c.add_argument("--duration", type=float, default=5)
    c.add_argument("--bg", default="20,30,80:10,140,150")
    c.add_argument("--font", default=None)

    c = sub.add_parser("captions")
    c.add_argument("--video", required=True)
    c.add_argument("--srt", required=True)
    c.add_argument("--out", required=True)
    c.add_argument("--font", default=None)
    c.add_argument("--font-size", type=int, default=48)

    c = sub.add_parser("concat")
    c.add_argument("--inputs", nargs="+", required=True)
    c.add_argument("--out", required=True)

    c = sub.add_parser("music")
    c.add_argument("--video", required=True)
    c.add_argument("--audio", required=True)
    c.add_argument("--out", required=True)
    c.add_argument("--volume", type=float, default=0.3)

    c = sub.add_parser("vertical")
    c.add_argument("--video", required=True)
    c.add_argument("--out", required=True)
    c.add_argument("--size", default="1080x1920")

    c = sub.add_parser("extract-audio")
    c.add_argument("--video", required=True)
    c.add_argument("--out", required=True)

    c = sub.add_parser("slideshow")
    c.add_argument("--images", nargs="+", required=True)
    c.add_argument("--out", required=True)
    c.add_argument("--size", default="1080x1920")
    c.add_argument("--per", type=float, default=3.0)
    c.add_argument("--fade", type=float, default=0.6)
    c.add_argument("--fps", type=int, default=24)
    c.add_argument("--audio", default=None)

    c = sub.add_parser("xfade")
    c.add_argument("--inputs", nargs="+", required=True)
    c.add_argument("--out", required=True)
    c.add_argument("--fade", type=float, default=0.8)

    c = sub.add_parser("watermark")
    c.add_argument("--video", required=True)
    c.add_argument("--image", required=True)
    c.add_argument("--out", required=True)
    c.add_argument("--corner", default="br", choices=list(_CORNERS))
    c.add_argument("--margin", type=int, default=40)
    c.add_argument("--scale", type=float, default=0.15)
    c.add_argument("--opacity", type=float, default=0.85)

    c = sub.add_parser("trim")
    c.add_argument("--video", required=True)
    c.add_argument("--out", required=True)
    c.add_argument("--start", type=float, default=0.0)
    c.add_argument("--end", type=float, default=None)

    c = sub.add_parser("speed")
    c.add_argument("--video", required=True)
    c.add_argument("--out", required=True)
    c.add_argument("--factor", type=float, default=2.0)

    c = sub.add_parser("overlay")
    c.add_argument("--video", required=True)
    c.add_argument("--out", required=True)
    c.add_argument("--text", required=True)
    c.add_argument("--start", type=float, default=0.0)
    c.add_argument("--end", type=float, default=None)
    c.add_argument("--position", default="bottom", choices=["top", "center", "bottom"])
    c.add_argument("--font", default=None)
    c.add_argument("--font-size", type=int, default=54)
    c.add_argument("--color", default="white")

    c = sub.add_parser("gif")
    c.add_argument("--video", required=True)
    c.add_argument("--out", required=True)
    c.add_argument("--start", type=float, default=0.0)
    c.add_argument("--end", type=float, default=None)
    c.add_argument("--fps", type=int, default=12)
    c.add_argument("--width", type=int, default=480)

    c = sub.add_parser("thumbnail")
    c.add_argument("--video", required=True)
    c.add_argument("--out", required=True)
    c.add_argument("--t", type=float, default=1.0)

    c = sub.add_parser("pip")
    c.add_argument("--base", required=True)
    c.add_argument("--overlay", required=True)
    c.add_argument("--out", required=True)
    c.add_argument("--corner", default="tr", choices=list(_CORNERS))
    c.add_argument("--scale", type=float, default=0.3)
    c.add_argument("--margin", type=int, default=40)
    c.add_argument("--start", type=float, default=0.0)
    c.add_argument("--opacity", type=float, default=1.0)

    c = sub.add_parser("transition")
    c.add_argument("--inputs", nargs="+", required=True)
    c.add_argument("--out", required=True)
    c.add_argument("--kind", default="fade",
                   choices=["fade", "fadeblack", "slideleft", "slideright", "slideup", "slidedown"])
    c.add_argument("--d", type=float, default=0.8)

    c = sub.add_parser("colorgrade")
    c.add_argument("--video", required=True)
    c.add_argument("--out", required=True)
    c.add_argument("--preset", default="none", choices=list(_PRESETS))
    c.add_argument("--brightness", type=float, default=1.0)
    c.add_argument("--contrast", type=float, default=0.0)
    c.add_argument("--saturation", type=float, default=1.0)

    c = sub.add_parser("freeze")
    c.add_argument("--video", required=True)
    c.add_argument("--out", required=True)
    c.add_argument("--t", type=float, default=1.0)
    c.add_argument("--hold", type=float, default=2.0)

    c = sub.add_parser("reverse")
    c.add_argument("--video", required=True)
    c.add_argument("--out", required=True)

    c = sub.add_parser("audiofade")
    c.add_argument("--video", required=True)
    c.add_argument("--out", required=True)
    c.add_argument("--fadein", type=float, default=1.0)
    c.add_argument("--fadeout", type=float, default=1.0)

    c = sub.add_parser("mix")
    c.add_argument("--video", required=True)
    c.add_argument("--out", required=True)
    c.add_argument("--voice", default=None)
    c.add_argument("--bgm", default=None)
    c.add_argument("--voice-volume", type=float, default=1.0)
    c.add_argument("--bgm-volume", type=float, default=0.25)

    c = sub.add_parser("autosub")
    c.add_argument("--video", required=True)
    c.add_argument("--out", required=True, help="output .srt path")
    c.add_argument("--model", default="small", help="whisper model: tiny/base/small/medium")
    c.add_argument("--language", default=None, help="e.g. zh, en (auto-detect if omitted)")
    c.add_argument("--burn", default=None, help="optional .mp4 path to also burn subtitles")
    c.add_argument("--font", default=None)

    a = p.parse_args(argv)

    if a.cmd == "textcard":
        top, bot = (tuple(int(x) for x in part.split(",")) for part in a.bg.split(":"))
        out = text_card(a.text, a.subtitle, a.out, _parse_size(a.size),
                        a.duration, (top, bot), a.font)
    elif a.cmd == "captions":
        out = burn_captions(a.video, a.srt, a.out, a.font, a.font_size)
    elif a.cmd == "concat":
        out = concat(a.inputs, a.out)
    elif a.cmd == "music":
        out = add_music(a.video, a.audio, a.out, a.volume)
    elif a.cmd == "vertical":
        out = to_vertical(a.video, a.out, _parse_size(a.size))
    elif a.cmd == "extract-audio":
        out = extract_audio(a.video, a.out)
    elif a.cmd == "slideshow":
        out = slideshow(a.images, a.out, _parse_size(a.size), a.per, a.fade, a.fps, a.audio)
    elif a.cmd == "xfade":
        out = xfade(a.inputs, a.out, a.fade)
    elif a.cmd == "watermark":
        out = watermark(a.video, a.image, a.out, a.corner, a.margin, a.scale, a.opacity)
    elif a.cmd == "trim":
        out = trim(a.video, a.out, a.start, a.end)
    elif a.cmd == "speed":
        out = speed(a.video, a.out, a.factor)
    elif a.cmd == "overlay":
        out = overlay_text(a.video, a.out, a.text, a.start, a.end, a.position,
                           a.font, a.font_size, a.color)
    elif a.cmd == "gif":
        out = to_gif(a.video, a.out, a.start, a.end, a.fps, a.width)
    elif a.cmd == "thumbnail":
        out = thumbnail(a.video, a.out, a.t)
    elif a.cmd == "pip":
        out = pip(a.base, a.overlay, a.out, a.corner, a.scale, a.margin, a.start, a.opacity)
    elif a.cmd == "transition":
        out = transition(a.inputs, a.out, a.kind, a.d)
    elif a.cmd == "colorgrade":
        out = colorgrade(a.video, a.out, a.preset, a.brightness, a.contrast, a.saturation)
    elif a.cmd == "freeze":
        out = freeze(a.video, a.out, a.t, a.hold)
    elif a.cmd == "reverse":
        out = reverse(a.video, a.out)
    elif a.cmd == "audiofade":
        out = audio_fade(a.video, a.out, a.fadein, a.fadeout)
    elif a.cmd == "mix":
        out = mix(a.video, a.out, a.voice, a.bgm, a.voice_volume, a.bgm_volume)
    elif a.cmd == "autosub":
        out = autosub(a.video, a.out, a.model, a.language, a.burn, a.font)
    print(f"OK -> {out}")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # surface clean error to the agent
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)
