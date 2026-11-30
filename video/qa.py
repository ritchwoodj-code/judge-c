"""QA gate for a rendered Judge-C video.

Usage: python -I video/qa.py <video.mp4> [--width W] [--height H] [--duration S]
                             [--duration-tol S] [--script FILE] [--require-captions]

The expected width, height and duration come from the `<stem>.qa.json` sidecar next to
the video. CLI flags override the sidecar. The script runs 6 checks and prints one
PASS or FAIL line per check:
  resolution   ffprobe width x height equals the expected size
  duration     ffprobe duration is within the tolerance of the expected duration
  loudness     ffmpeg ebur128 integrated loudness is -16 LUFS, plus or minus 1
  drift        audio and video start and end times differ by 40 ms or less
  contactsheet 1 frame every 10 s, tiled into video/build/<stem>.sheet.png
  spellcheck   every word in <stem>.srt also appears in <stem>.script.md (or --script)
It exits 0 only when every check passes. Standard library only.
"""
import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

TARGET_LUFS = -16.0
LUFS_TOL = 1.0
MAX_DRIFT_S = 0.040
DEFAULT_DURATION_TOL = 0.1
SHEET_DIR = Path(__file__).resolve().parent / "build"
WORD = re.compile(r"[A-Za-z0-9]+(?:'[A-Za-z]+)?")
SRT_TIME = re.compile(r"^\d{2}:\d{2}:\d{2}[,.]\d{3}\s*-->\s*\d{2}:\d{2}:\d{2}[,.]\d{3}")


def find_tool(name):
    """FFMPEG_DIR wins when set; otherwise the tool comes from PATH."""
    base = os.environ.get("FFMPEG_DIR")
    if base:
        for cand in (Path(base) / name, Path(base) / f"{name}.exe"):
            if cand.exists():
                return str(cand)
        return None
    return shutil.which(name)


def ffprobe_json(ffprobe, path):
    p = subprocess.run([ffprobe, "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
                       capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"ffprobe exit {p.returncode}: {p.stderr.strip()[-500:]}")
    return json.loads(p.stdout)


def load_expected(video, args):
    spec = {}
    sidecar = video.with_name(video.stem + ".qa.json")
    if sidecar.exists():
        spec = json.loads(sidecar.read_text(encoding="utf-8"))
    for key in ("width", "height", "duration", "duration_tol"):
        val = getattr(args, key)
        if val is not None:
            spec[key] = val
    return spec, sidecar


def check_resolution(probe, spec):
    v = next((s for s in probe["streams"] if s.get("codec_type") == "video"), None)
    if v is None:
        return False, "no video stream"
    got = (v.get("width"), v.get("height"))
    if spec.get("width") is None or spec.get("height") is None:
        return False, f"got {got[0]}x{got[1]}, no expected size in sidecar or flags"
    want = (int(spec["width"]), int(spec["height"]))
    return got == want, f"got {got[0]}x{got[1]}, want {want[0]}x{want[1]}"


def check_duration(probe, spec):
    got = probe.get("format", {}).get("duration")
    if got is None:
        return False, "ffprobe reported no duration"
    got = float(got)
    if spec.get("duration") is None:
        return False, f"got {got:.3f} s, no expected duration in sidecar or flags"
    want = float(spec["duration"])
    tol = float(spec.get("duration_tol", DEFAULT_DURATION_TOL))
    return abs(got - want) <= tol, f"got {got:.3f} s, want {want:.3f} s within {tol:.3f} s"


def check_loudness(ffmpeg, video, probe):
    if not any(s.get("codec_type") == "audio" for s in probe["streams"]):
        return False, "no audio stream"
    p = subprocess.run([ffmpeg, "-hide_banner", "-nostats", "-i", str(video), "-map", "0:a:0",
                        "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True)
    if p.returncode != 0:
        return False, f"ffmpeg exit {p.returncode}: {p.stderr.strip()[-300:]}"
    summary = p.stderr.rsplit("Summary:", 1)
    if len(summary) != 2:
        return False, "no ebur128 summary in ffmpeg output"
    m = re.search(r"^\s*I:\s*(-?\d+(?:\.\d+)?|-inf)\s*LUFS", summary[1], re.MULTILINE)
    if not m:
        return False, "no I: line in ebur128 summary"
    lufs = -math.inf if m.group(1) == "-inf" else float(m.group(1))
    ok = abs(lufs - TARGET_LUFS) <= LUFS_TOL
    return ok, f"I = {lufs:.1f} LUFS, want {TARGET_LUFS:.1f} +/- {LUFS_TOL:.1f}"


def stream_span(stream, fmt_duration):
    start = float(stream.get("start_time", 0.0))
    dur = stream.get("duration")
    dur = float(dur) if dur is not None else fmt_duration
    return start, start + dur


def check_drift(probe):
    v = next((s for s in probe["streams"] if s.get("codec_type") == "video"), None)
    a = next((s for s in probe["streams"] if s.get("codec_type") == "audio"), None)
    if v is None or a is None:
        return False, "needs 1 video and 1 audio stream"
    fmt_dur = float(probe.get("format", {}).get("duration", 0.0))
    vs, ve = stream_span(v, fmt_dur)
    as_, ae = stream_span(a, fmt_dur)
    start_gap = abs(as_ - vs)
    end_gap = abs(ae - ve)
    drift = max(start_gap, end_gap)
    ok = drift <= MAX_DRIFT_S
    return ok, (f"start gap {start_gap * 1000:.1f} ms, end gap {end_gap * 1000:.1f} ms, "
                f"drift {drift * 1000:.1f} ms, max {MAX_DRIFT_S * 1000:.0f} ms")


def check_contact_sheet(ffmpeg, video, probe):
    dur = float(probe.get("format", {}).get("duration", 0.0))
    tiles = int(dur // 10) + 1
    cols = min(tiles, 6)
    rows = math.ceil(tiles / cols)
    SHEET_DIR.mkdir(parents=True, exist_ok=True)
    out = SHEET_DIR / f"{video.stem}.sheet.png"
    if out.exists():
        out.unlink()
    p = subprocess.run([ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-i", str(video),
                        "-vf", f"fps=1/10,scale=480:-1,tile={cols}x{rows}", "-frames:v", "1",
                        "-update", "1", str(out)], capture_output=True, text=True)
    if p.returncode != 0:
        return False, f"ffmpeg exit {p.returncode}: {p.stderr.strip()[-300:]}"
    ok = out.exists() and out.stat().st_size > 0
    return ok, f"{tiles} tile(s) at {cols}x{rows} -> {display(out)}" + ("" if ok else " missing")


def display(path):
    """Path relative to the working folder when it sits inside it, else absolute."""
    try:
        return path.resolve().relative_to(Path.cwd().resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def words_of(text):
    """Lowercased words with every all-digit token dropped."""
    return [w.lower() for w in WORD.findall(text) if not w.isdigit()]


def srt_text(srt):
    keep = []
    for line in srt.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s or s.isdigit() or SRT_TIME.match(s):
            continue
        keep.append(s)
    return "\n".join(keep)


def check_spelling(video, args):
    srt = video.with_name(video.stem + ".srt")
    if not srt.exists():
        print("captions: none")
        if args.require_captions:
            return False, f"{srt.name} missing and --require-captions is set"
        return True, f"{srt.name} absent, captions not required"
    print(f"captions: {srt.name}")
    script = Path(args.script) if args.script else video.with_name(video.stem + ".script.md")
    if not script.exists():
        return False, f"script {script.name} missing, so the caption words have no dictionary"
    known = set(words_of(script.read_text(encoding="utf-8")))
    caption_words = words_of(srt_text(srt))
    unknown = sorted({w for w in caption_words if w not in known and not any(c.isdigit() for c in w)})
    if unknown:
        return False, f"{len(unknown)} word(s) not in {script.name}: {', '.join(unknown)}"
    return True, f"{len(caption_words)} caption word(s), all in {script.name}"


def main(argv=None):
    ap = argparse.ArgumentParser(description="QA gate for a rendered Judge-C video.")
    ap.add_argument("video")
    ap.add_argument("--width", type=int)
    ap.add_argument("--height", type=int)
    ap.add_argument("--duration", type=float)
    ap.add_argument("--duration-tol", dest="duration_tol", type=float)
    ap.add_argument("--script")
    ap.add_argument("--require-captions", dest="require_captions", action="store_true")
    args = ap.parse_args(argv)

    video = Path(args.video)
    if not video.is_file():
        print(f"FAIL file: {video.as_posix()} not found")
        return 1
    ffmpeg, ffprobe = find_tool("ffmpeg"), find_tool("ffprobe")
    if not ffmpeg or not ffprobe:
        print(f"FAIL tools: ffmpeg={ffmpeg} ffprobe={ffprobe} (set FFMPEG_DIR or add them to PATH)")
        return 1
    try:
        probe = ffprobe_json(ffprobe, video)
    except (RuntimeError, json.JSONDecodeError) as e:
        print(f"FAIL probe: {e}")
        return 1
    spec, sidecar = load_expected(video, args)
    print(f"file: {video.as_posix()}")
    print(f"spec: {sidecar.name if sidecar.exists() else 'no sidecar'} -> {json.dumps(spec, sort_keys=True)}")

    results = [
        ("resolution", check_resolution(probe, spec)),
        ("duration", check_duration(probe, spec)),
        ("loudness", check_loudness(ffmpeg, video, probe)),
        ("drift", check_drift(probe)),
        ("contactsheet", check_contact_sheet(ffmpeg, video, probe)),
        ("spellcheck", check_spelling(video, args)),
    ]
    for name, (ok, detail) in results:
        print(f"{'PASS' if ok else 'FAIL'} {name}: {detail}")
    failed = [n for n, (ok, _) in results if not ok]
    print(f"RESULT: {'PASS' if not failed else 'FAIL'} ({len(results) - len(failed)}/{len(results)} checks passed)")
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
