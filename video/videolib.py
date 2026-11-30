"""
videolib.py - shared rendering helpers for the Judge-C videos.
Pure-Pillow scene composition (crisp variable-font type, gradients, glows)
plus FFmpeg assembly helpers (Ken Burns clips, xfade chains, audio ducking).
Render at 2x then let FFmpeg downsample for sharp text during zoom.
"""
# Copied from the author's earlier promo pipeline with these changes:
#   1. The docstring names the Judge-C videos.
#   2. make_voiceover, _tts and the asyncio import are dropped. They called an online
#      text-to-speech service, and the Judge-C videos use the author's recorded voice.
#   Every other function is unchanged.
from pathlib import Path
import subprocess, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np


# ----------------------------------------------------------------------------
# Fonts
# ----------------------------------------------------------------------------
def load_font(path, size, weight=None, width=None, opsz=None):
    f = ImageFont.truetype(str(path), int(size))
    if weight is not None:
        try:
            axes = []
            for a in f.get_variation_axes():
                nm = a["name"].decode() if isinstance(a["name"], bytes) else a["name"]
                if nm == "Weight":
                    axes.append(weight)
                elif nm == "Width":
                    axes.append(width if width is not None else a["default"])
                elif nm in ("Optical size", "Optical Size"):
                    axes.append(opsz if opsz is not None else a["default"])
                else:
                    axes.append(a["default"])
            f.set_variation_by_axes(axes)
        except Exception:
            pass
    return f


# ----------------------------------------------------------------------------
# Gradients & glows
# ----------------------------------------------------------------------------
def gradient_image(w, h, c1, c2, angle_deg=50):
    """Diagonal linear gradient c1->c2 as RGBA."""
    w, h = int(w), int(h)
    ang = math.radians(angle_deg)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    proj = xx * math.cos(ang) + yy * math.sin(ang)
    proj = (proj - proj.min()) / (proj.max() - proj.min() + 1e-6)
    c1 = np.array(c1, dtype=np.float32)
    c2 = np.array(c2, dtype=np.float32)
    rgb = (c1[None, None, :] * (1 - proj[..., None]) + c2[None, None, :] * proj[..., None])
    a = np.full((h, w, 1), 255, dtype=np.float32)
    arr = np.concatenate([rgb, a], axis=2).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def radial_glow(w, h, cx, cy, color, radius, intensity=0.55):
    """Soft radial glow overlay (RGBA) to add depth on dark scenes."""
    w, h = int(w), int(h)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    t = np.clip(1 - d / radius, 0, 1) ** 2
    a = (t * intensity * 255).astype(np.uint8)
    rgb = np.zeros((h, w, 3), dtype=np.uint8)
    rgb[..., 0] = color[0]; rgb[..., 1] = color[1]; rgb[..., 2] = color[2]
    arr = np.dstack([rgb, a])
    return Image.fromarray(arr, "RGBA")


def solid_bg(w, h, color):
    return Image.new("RGBA", (int(w), int(h)), tuple(color) + (255,))


# ----------------------------------------------------------------------------
# Text rendering with letter-spacing (tracking) + gradient fill
# ----------------------------------------------------------------------------
def _char_advances(font, text, tracking):
    tmp = Image.new("L", (10, 10))
    d = ImageDraw.Draw(tmp)
    adv = [d.textlength(ch, font=font) for ch in text]
    return adv


def render_text_layer(text, font, fill, tracking=0, gradient=None, angle=50):
    """Return tightly-padded RGBA layer of `text`. fill=(r,g,b) OR gradient=(c1,c2)."""
    asc, desc = font.getmetrics()
    line_h = asc + desc
    adv = _char_advances(font, text, tracking)
    total_w = int(sum(adv) + tracking * max(0, len(text) - 1)) + 8
    pad = max(8, int(line_h * 0.35))
    W = total_w + pad * 2
    H = line_h + pad * 2
    mask = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(mask)
    x = pad
    for ch, a in zip(text, adv):
        md.text((x, pad), ch, font=font, fill=255)
        x += a + tracking
    if gradient is not None:
        fillimg = gradient_image(W, H, gradient[0], gradient[1], angle)
    else:
        fillimg = Image.new("RGBA", (W, H), tuple(fill) + (255,))
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.paste(fillimg, (0, 0), mask)
    return out.crop(out.getbbox())


def wrap_lines(text, font, max_w, tracking=0):
    words = text.split()
    lines, cur = [], ""
    tmp = Image.new("L", (10, 10)); d = ImageDraw.Draw(tmp)

    def width(s):
        return sum(d.textlength(c, font=font) for c in s) + tracking * max(0, len(s) - 1)

    for w in words:
        trial = (cur + " " + w).strip()
        if width(trial) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur); cur = w
    if cur:
        lines.append(cur)
    return lines


def place(base, layer, cx=None, cy=None, left=None, top=None):
    if cx is not None:
        x = int(cx - layer.width / 2)
    else:
        x = int(left)
    if cy is not None:
        y = int(cy - layer.height / 2)
    else:
        y = int(top)
    base.alpha_composite(layer, (x, y))
    return y + layer.height


def text_block(base, text, font, fill, cx, top, max_w, tracking=0, line_gap=1.18,
               gradient=None, angle=50):
    """Multi-line centered block. Returns bottom y."""
    lines = wrap_lines(text, font, max_w, tracking)
    asc, desc = font.getmetrics()
    lh = int((asc + desc) * line_gap)
    y = top
    for ln in lines:
        layer = render_text_layer(ln, font, fill, tracking, gradient, angle)
        place(base, layer, cx=cx, top=y)
        y += lh
    return y


def rounded_thumb(path, box_w, box_h, radius=28):
    im = Image.open(path).convert("RGB")
    # cover-crop
    sr, tr = im.width / im.height, box_w / box_h
    if sr > tr:
        nw = int(im.height * tr); im = im.crop(((im.width - nw) // 2, 0, (im.width - nw) // 2 + nw, im.height))
    else:
        nh = int(im.width / tr); im = im.crop((0, (im.height - nh) // 2, im.width, (im.height - nh) // 2 + nh))
    im = im.resize((box_w, box_h), Image.LANCZOS).convert("RGBA")
    mask = Image.new("L", (box_w, box_h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, box_w, box_h], radius=radius, fill=255)
    out = Image.new("RGBA", (box_w, box_h), (0, 0, 0, 0))
    out.paste(im, (0, 0), mask)
    return out


def finish(img):
    return img.convert("RGB")


# ----------------------------------------------------------------------------
# FFmpeg helpers
# ----------------------------------------------------------------------------
def run(cmd):
    cmd = [str(x) for x in cmd]
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError("FFMPEG FAIL\n" + " ".join(cmd[:6]) + " ...\n" + p.stderr[-3000:])
    return p


def kenburns_clip(ffmpeg, png, out, dur, W, H, fps=30, zoom_in=True, pan=0.0):
    """Render a still PNG into a moving clip via zoompan. Input PNG should be 2x size."""
    frames = max(2, int(round(dur * fps)))
    if zoom_in:
        z = "min(zoom+0.0006,1.10)"
    else:
        z = "if(eq(on,0),1.10,max(zoom-0.0006,1.0))"
    px = f"iw/2-(iw/zoom/2)+{pan}*iw*0.04"
    py = "ih/2-(ih/zoom/2)"
    vf = (f"zoompan=z='{z}':x='{px}':y='{py}':d={frames}:s={W}x{H}:fps={fps},"
          f"format=yuv420p")
    run([ffmpeg, "-y", "-loop", "1", "-i", png, "-t", f"{dur:.3f}",
         "-vf", vf, "-r", str(fps), "-an", "-c:v", "libx264", "-preset", "medium",
         "-crf", "18", "-pix_fmt", "yuv420p", out])


def xfade_chain(ffmpeg, clips, durs, out, W, H, fps=30, T=0.5):
    """Crossfade-concat a list of clips. durs = per-clip seconds."""
    inputs = []
    for c in clips:
        inputs += ["-i", str(c)]
    fc = []
    prev = "0:v"
    offset = durs[0] - T
    for i in range(1, len(clips)):
        lbl = f"x{i}"
        fc.append(f"[{prev}][{i}:v]xfade=transition=fade:duration={T}:offset={offset:.3f}[{lbl}]")
        prev = lbl
        offset += durs[i] - T
    fc.append(f"[{prev}]format=yuv420p[vout]")
    run([ffmpeg, "-y", *inputs, "-filter_complex", ";".join(fc),
         "-map", "[vout]", "-r", str(fps), "-c:v", "libx264", "-preset", "medium",
         "-crf", "18", "-pix_fmt", "yuv420p", out])


def grade(ffmpeg, vin, out, fps=30):
    """Subtle cinematic grade: vignette + faint grain + gentle contrast."""
    vf = ("eq=contrast=1.05:saturation=1.06:brightness=-0.005,"
          "vignette=PI/6.5,"
          "noise=alls=4:allf=t+u")
    run([ffmpeg, "-y", "-i", vin, "-vf", vf, "-r", str(fps),
         "-c:v", "libx264", "-preset", "medium", "-crf", "18",
         "-pix_fmt", "yuv420p", out])


def mix_audio(ffmpeg, music, voice, out, total_dur, music_gain=0.22, voice_gain=1.5,
              vo_delay=0.4):
    """Music bed ducked under voiceover, normalized, faded. vo starts at vo_delay s."""
    delay_ms = int(vo_delay * 1000)
    fc = (
        f"[0:a]volume={music_gain},afade=t=in:st=0:d=1.2,"
        f"afade=t=out:st={total_dur-1.5:.2f}:d=1.5[m];"
        f"[1:a]volume={voice_gain},adelay={delay_ms}|{delay_ms},apad[v];"
        f"[m][v]sidechaincompress=threshold=0.04:ratio=7:attack=12:release=320[duck];"
        f"[duck]loudnorm=I=-15:TP=-1.5:LRA=11[a]"
    )
    run([ffmpeg, "-y", "-i", music, "-i", voice, "-filter_complex", fc,
         "-map", "[a]", "-t", f"{total_dur:.3f}", "-ac", "2", "-ar", "48000", out])


def mux(ffmpeg, video, audio, out):
    run([ffmpeg, "-y", "-i", video, "-i", audio, "-c:v", "copy",
         "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out])


def probe(ffprobe, path):
    p = subprocess.run([str(ffprobe), "-v", "error", "-show_entries",
                        "format=duration:stream=codec_type,codec_name,width,height",
                        "-of", "default=noprint_wrappers=1", str(path)],
                       capture_output=True, text=True)
    return p.stdout
