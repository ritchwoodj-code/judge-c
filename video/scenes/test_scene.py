"""Render the 5 s pipeline test scene to video/build/test-5s.mp4, plus its QA sidecars.

Usage: python -I video/scenes/test_scene.py

Steps:
  1. Pillow draws a 3840x2160 cream frame (videolib renders at 2x, then FFmpeg downsamples).
  2. kenburns_clip turns the frame into 5.000 s of 1920x1080 video at 30 fps (150 frames).
  3. FFmpeg builds a steady 220 Hz plus 330 Hz sine bed, 5.000 s at 48 kHz stereo.
  4. ebur128 measures the bed, a volume filter moves it to -16 LUFS, and ebur128 measures again.
  5. mux joins the 2 streams, which are each cut to 5.000 s, into test-5s.mp4.
  6. The script writes test-5s.srt, test-5s.script.md and test-5s.qa.json next to the video.
"""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

VIDEO_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(VIDEO_DIR))

import videolib as vl  # noqa: E402

BUILD = VIDEO_DIR / "build"
FONTS = VIDEO_DIR / "fonts"
STEM = "test-5s"
W, H, FPS, DUR = 1920, 1080, 30, 5.0
TARGET_LUFS = -16.0
CREAM = (0xFD, 0xF8, 0xEE)
AMBER = (0xD4, 0x90, 0x0A)
INK = (0x22, 0x1E, 0x18)
TITLE = "Judge-C video pipeline"
LINE = "Render check for the V1 to V3 build"


def tool(name):
    base = os.environ.get("FFMPEG_DIR")
    if base:
        for cand in (Path(base) / name, Path(base) / f"{name}.exe"):
            if cand.exists():
                return str(cand)
    found = shutil.which(name)
    if not found:
        sys.exit(f"{name} not found: set FFMPEG_DIR or add it to PATH")
    return found


def draw_frame(out_png):
    img = vl.solid_bg(W * 2, H * 2, CREAM)
    title_font = vl.load_font(FONTS / "BricolageGrotesque.ttf", 220, weight=800)
    line_font = vl.load_font(FONTS / "DMSans.ttf", 104, weight=500)
    title = vl.render_text_layer(TITLE, title_font, INK, tracking=-4)
    line = vl.render_text_layer(LINE, line_font, AMBER)
    gap = 90
    top = (H * 2 - (title.height + gap + line.height)) // 2
    bottom = vl.place(img, title, cx=W, top=top)
    vl.place(img, line, cx=W, top=bottom + gap)
    vl.finish(img).save(out_png)


def integrated_lufs(ffmpeg, wav):
    p = subprocess.run([ffmpeg, "-hide_banner", "-nostats", "-i", str(wav), "-af", "ebur128",
                        "-f", "null", "-"], capture_output=True, text=True)
    m = re.search(r"^\s*I:\s*(-?\d+(?:\.\d+)?)\s*LUFS", p.stderr.rsplit("Summary:", 1)[-1], re.MULTILINE)
    if p.returncode != 0 or not m:
        raise RuntimeError("ebur128 measurement failed\n" + p.stderr[-1500:])
    return float(m.group(1))


def make_bed(ffmpeg, raw_wav, out_wav):
    vl.run([ffmpeg, "-y",
            "-f", "lavfi", "-i", f"sine=frequency=220:sample_rate=48000:duration={DUR:.3f}",
            "-f", "lavfi", "-i", f"sine=frequency=330:sample_rate=48000:duration={DUR:.3f}",
            "-filter_complex", "[0:a][1:a]amix=inputs=2:normalize=0,pan=stereo|c0=c0|c1=c0[a]",
            "-map", "[a]", "-t", f"{DUR:.3f}", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", raw_wav])
    before = integrated_lufs(ffmpeg, raw_wav)
    gain = TARGET_LUFS - before
    vl.run([ffmpeg, "-y", "-i", raw_wav, "-af", f"volume={gain:.2f}dB", "-t", f"{DUR:.3f}",
            "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", out_wav])
    after = integrated_lufs(ffmpeg, out_wav)
    return before, gain, after


def write_sidecars():
    half = DUR / 2
    srt = (f"1\n00:00:00,000 --> 00:00:0{int(half)},{int(round((half % 1) * 1000)):03d}\n{TITLE}\n\n"
           f"2\n00:00:0{int(half)},{int(round((half % 1) * 1000)):03d} --> 00:00:0{int(DUR)},000\n{LINE}\n")
    (BUILD / f"{STEM}.srt").write_text(srt, encoding="utf-8")
    (BUILD / f"{STEM}.script.md").write_text(f"# {TITLE}\n\n{LINE}.\n", encoding="utf-8")
    spec = {"width": W, "height": H, "duration": DUR, "duration_tol": 0.05}
    (BUILD / f"{STEM}.qa.json").write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")


def rel(path):
    return path.relative_to(VIDEO_DIR.parent).as_posix()


def main():
    ffmpeg = tool("ffmpeg")
    BUILD.mkdir(parents=True, exist_ok=True)
    png = BUILD / f"{STEM}.frame.png"
    clip = BUILD / f"{STEM}.video.mp4"
    raw = BUILD / f"{STEM}.bed-raw.wav"
    bed = BUILD / f"{STEM}.bed.wav"
    out = BUILD / f"{STEM}.mp4"
    draw_frame(png)
    print(f"frame: {rel(png)}")
    vl.kenburns_clip(ffmpeg, png, clip, DUR, W, H, fps=FPS, zoom_in=True)
    print(f"clip: {rel(clip)} ({int(round(DUR * FPS))} frames at {FPS} fps)")
    before, gain, after = make_bed(ffmpeg, raw, bed)
    print(f"bed: measured {before:.1f} LUFS, applied {gain:+.2f} dB, measured {after:.1f} LUFS")
    vl.mux(ffmpeg, clip, bed, out)
    write_sidecars()
    print(f"render: {rel(out)}")
    print(vl.probe(tool("ffprobe"), out).strip())


if __name__ == "__main__":
    main()
