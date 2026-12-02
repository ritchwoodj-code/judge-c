"""Draw evals/chart.svg: pass@1 per model and tier, read from evals/full/summary.json.

Usage:
  python3 -I evals/chart.py [--summary JSON] [--out SVG] [--check]

Every bar height and value label comes from the summary's tiers block as passes / n, so the chart
never holds a hand-typed number. The SVG uses the Judge-C brand: cream #fdf8ee, amber #D4900A,
Bricolage Grotesque for the title and DM Sans for labels, a light theme, no gradients and no shadows.
evals/calibration.py reuses the brand helpers below.

--check redraws the chart and exits 1 when the file on disk differs. Errors exit 2.
Standard library only.
"""

import argparse
import json
import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CREAM = "#fdf8ee"
AMBER = "#D4900A"
INK = "#2b2418"
RULE = "#e4d9c3"
TITLE_FONT = "'Bricolage Grotesque', 'DM Sans', sans-serif"
BODY_FONT = "'DM Sans', sans-serif"
TIERS = ("easy", "medium", "hard")
# Series colors run from light sand to the brand amber. The last model, the frontier tier, always gets amber.
SERIES = ("#c9b38a", "#7a5c2e", AMBER)


def esc(text):
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def svg_open(width, height, label):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}" role="img" aria-label="{esc(label)}">',
            f'<rect x="0" y="0" width="{width}" height="{height}" fill="{CREAM}"/>']


def text(x, y, body, size=13, anchor="start", font=BODY_FONT, weight=400, fill=INK):
    return (f'<text x="{x:g}" y="{y:g}" font-family="{font}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}">{esc(body)}</text>')


def fmt(value):
    return f"{float(value):.3f}"


def series_colors(count):
    """One color per series, ending on amber, so the last model always carries the accent."""
    return [SERIES[(len(SERIES) - count + i) % len(SERIES)] for i in range(count)]


def tier_rates(summary):
    """{tier: {model: Fraction(passes, n)}} for every tier in TIERS, models in summary order."""
    models = list(summary["models"])
    out = {}
    for tier in TIERS:
        cells = summary["tiers"][tier]
        out[tier] = {m: Fraction(cells[m]["passes"], cells[m]["n"]) for m in models}
    return models, out


def render(summary, source):
    models, rates = tier_rates(summary)
    width, height = 720, 420
    left, right, top, bottom = 64, 24, 88, 64
    plot_w, plot_h = width - left - right, height - top - bottom
    base = top + plot_h
    colors = series_colors(len(models))
    out = svg_open(width, height, f"pass@1 per model and tier from {source}")
    out.append(text(left, 36, "pass@1 per model and tier", size=22, font=TITLE_FONT, weight=700))
    out.append(text(left, 58, f"Drawn by evals/chart.py from {source}. A pass means score 1.0.", size=12))
    for k in range(5):
        value = Fraction(k, 4)
        y = base - float(value) * plot_h
        out.append(f'<line x1="{left}" y1="{y:g}" x2="{width - right}" y2="{y:g}" stroke="{RULE}" stroke-width="1"/>')
        out.append(text(left - 8, y + 4, f"{float(value):.2f}", size=11, anchor="end"))
    group_w = plot_w / len(TIERS)
    bar_w = group_w * 0.7 / len(models)
    for g, tier in enumerate(TIERS):
        x0 = left + g * group_w + group_w * 0.15
        for i, model in enumerate(models):
            rate = rates[tier][model]
            h = float(rate) * plot_h
            x = x0 + i * bar_w
            out.append(f'<rect x="{x:.2f}" y="{base - h:.2f}" width="{bar_w - 4:.2f}" height="{h:.2f}" '
                       f'fill="{colors[i]}"><title>{esc(model)} {tier}: {fmt(rate)}</title></rect>')
            out.append(text(x + (bar_w - 4) / 2, base - h - 6, fmt(rate), size=11, anchor="middle"))
        out.append(text(left + g * group_w + group_w / 2, base + 22, tier, size=13, anchor="middle", weight=500))
    lx = left
    for i, model in enumerate(models):
        out.append(f'<rect x="{lx}" y="{height - 26}" width="12" height="12" fill="{colors[i]}"/>')
        out.append(text(lx + 18, height - 16, model, size=12))
        lx += 200
    out.append("</svg>")
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--summary", type=Path, default=ROOT / "evals" / "full" / "summary.json")
    ap.add_argument("--out", type=Path, default=ROOT / "evals" / "chart.svg")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
    try:
        summary = json.loads(args.summary.read_text(encoding="utf-8"))
        source = args.summary.resolve().relative_to(ROOT).as_posix() if args.summary.resolve().is_relative_to(ROOT) \
            else args.summary.name
        svg = render(summary, source)
    except (OSError, KeyError, ValueError, ZeroDivisionError) as exc:
        print(f"chart: {exc}", file=sys.stderr)
        return 2
    data = svg.encode("utf-8")
    if args.check:
        ok = args.out.is_file() and args.out.read_bytes() == data
        print(f"CHECK {'PASS' if ok else 'FAIL'} {args.out.name}")
        return 0 if ok else 1
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_bytes(data)
    print(f"WROTE {args.out.name} models={len(summary['models'])} tiers={len(TIERS)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
