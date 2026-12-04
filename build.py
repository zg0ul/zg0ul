"""Builds the zg0ul GitHub profile assets (dark + light SVGs).

    pip install fonttools
    GITHUB_TOKEN=... python build.py          # everything, stats from the GitHub API
    python build.py --no-stats                # skip the stats card

Text is converted to outlines (Chakra Petch, fonts/), because an SVG shown
through <img> cannot load web fonts. Every animation is CSS inside the SVG and
stops under prefers-reduced-motion.
"""
import datetime as dt
import json
import math
import os
import re
import sys
import urllib.request
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

HERE = Path(__file__).resolve().parent
OUT = HERE / "assets"
FONTS = {w: TTFont(HERE / f"fonts/ChakraPetch-{w}.ttf") for w in ("Bold", "SemiBold", "Medium")}
BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))

THEMES = {
    "dark": dict(ground="#0a0b0f", surface="#0e1015", well="#161922", ink="#f4f5f2", body="#c6c9c3",
                 dim="#9fa29c", faint="#8f928c", neon="#74c56b", on_neon="#0a0b0f",
                 line="#f4f5f2", line_a=0.08, strong_a=0.16, field_a=0.34),
    "light": dict(ground="#fafafa", surface="#ffffff", well="#e9eae7", ink="#111311", body="#363a35",
                  dim="#4b4f4a", faint="#5c605b", neon="#2c6e27", on_neon="#fafafa",
                  line="#111311", line_a=0.10, strong_a=0.20, field_a=0.16),
}

# Logo paths. logo.json is copied from the site's ZMark.tsx; refresh it with
# `python build.py --logo path/to/ZMark.tsx` if the mark ever changes.
if "--logo" in sys.argv:
    _src = Path(sys.argv[sys.argv.index("--logo") + 1]).read_text()
    (HERE / "logo.json").write_text(json.dumps(dict(re.findall(r'(\w+):\s*"([^"]+)"', _src.split("};", 1)[0])), indent=1))
LOGO = json.loads((HERE / "logo.json").read_text())


# ---------- text ----------

def text(value, x, baseline, size, weight="Medium", tracking=0.0):
    """Outline `value`; returns (path d, end x)."""
    font = FONTS[weight]
    glyphs, cmap = font.getGlyphSet(), font.getBestCmap()
    scale = size / font["head"].unitsPerEm
    pen = SVGPathPen(glyphs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
    for ch in value:
        glyph = glyphs[cmap[ord(ch)]]
        glyph.draw(TransformPen(pen, (scale, 0, 0, -scale, x, baseline)))
        x += glyph.width * scale + tracking * size
    return pen.getCommands(), x


def width(value, size, weight="Medium", tracking=0.0):
    return text(value, 0, 0, size, weight, tracking)[1] - tracking * size


def runs(parts, x, baseline, size, weight="Medium"):
    """Inline runs of (string, fill) on one line."""
    out = []
    for value, fill in parts:
        d, x = text(value, x, baseline, size, weight)
        out.append(f'<path d="{d}" fill="{fill}"/>')
    return "".join(out), x


def svg(w, h, label, style, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{label}">\n<title>{label}</title>\n'
            f"<style>{style}</style>\n{body}\n</svg>\n")


def card(w, h, t, inner):
    return (f'<defs><clipPath id="card"><rect width="{w}" height="{h}" rx="24"/></clipPath></defs>'
            f'<g clip-path="url(#card)"><rect width="{w}" height="{h}" fill="{t["ground"]}"/>{inner}</g>'
            f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="23.5" fill="none" '
            f'stroke="{t["line"]}" stroke-opacity="{t["strong_a"]}"/>')


REDUCED = "@media (prefers-reduced-motion: reduce) {{ {} }}"


# ---------- small pieces ----------

ARROW = "M5 12h14M12 5l7 7-7 7"  # lucide ArrowRight


def button(t, label, primary):
    size, h = 20, 56
    tw = width(label, size)
    w = round(tw + 56 + (32 if primary else 0))
    d, _ = text(label, 28, 35, size)
    if primary:
        body = (f'<rect width="{w}" height="{h}" rx="28" fill="{t["neon"]}"/><path d="{d}" fill="{t["on_neon"]}"/>'
                f'<g class="nudge"><path d="{ARROW}" transform="translate({28 + tw + 10} 16)" fill="none" '
                f'stroke="{t["on_neon"]}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></g>')
        style = ("@keyframes nudge{0%,70%,100%{transform:none}80%{transform:translateX(4px)}}"
                 ".nudge{animation:nudge 3s cubic-bezier(.2,.8,.2,1) infinite}" + REDUCED.format(".nudge{animation:none}"))
    else:
        body = (f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="27" fill="{t["surface"]}" '
                f'stroke="{t["line"]}" stroke-opacity="{t["strong_a"]}" stroke-width="2"/><path d="{d}" fill="{t["ink"]}"/>')
        style = ""
    return svg(w, h, label, style, body)


def heading(t, label):
    size = 52
    words = label.rstrip(".")
    d, x = text(words, 4, 52, size, "Bold", -0.035)
    dot, x = text(".", x, 52, size, "Bold")
    w = math.ceil(x + 4)
    return svg(w, 68, label, "", f'<path d="{d}" fill="{t["ink"]}"/><path d="{dot}" fill="{t["neon"]}"/>')


def signature(t):
    """The nav wordmark loop: <zg0ul> collapses to <Z> and opens again."""
    h = 72
    w = round(h * 1080 / 375)
    style = (".rest{animation:rest 7s infinite}.rb{animation:rb 7s cubic-bezier(.7,0,.2,1) infinite}"
             "@keyframes rest{0%,45%,72%,100%{opacity:1}48%,69%{opacity:0}}"
             "@keyframes rb{0%,48%,70%,100%{transform:none}53%,65%{transform:translateX(-588px)}}"
             + REDUCED.format(".rest,.rb{animation:none}"))
    body = (f'<svg width="{w}" height="{h}" viewBox="10 55 1080 375" fill="{t["neon"]}">'
            f'<path d="{LOGO["leftBracket"]}"/><path d="{LOGO["z"]}"/>'
            f'<g class="rest"><path d="{LOGO["g"]}"/><path d="{LOGO["zero"]}"/><polygon points="{LOGO["slash"]}"/>'
            f'<path d="{LOGO["u"]}"/><path d="{LOGO["l"]}"/></g>'
            f'<g class="rb"><path d="{LOGO["rightBracket"]}"/></g></svg>')
    return svg(w, h, "zg0ul", style, body)


# ---------- stats ----------

def fetch_calendar():
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        sys.exit("GITHUB_TOKEN is not set (locally: GITHUB_TOKEN=$(gh auth token) python build.py)")
    query = ('{user(login:"zg0ul"){contributionsCollection{contributionCalendar{totalContributions '
             'weeks{contributionDays{contributionCount date contributionLevel}}}}}}')
    req = urllib.request.Request("https://api.github.com/graphql", json.dumps({"query": query}).encode(),
                                 {"Authorization": f"bearer {token}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as res:
        data = json.load(res)
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]


LEVEL = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}


def stats(t, cal):
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    active = sum(1 for d in days if d["contributionCount"])
    streak = best = 0
    for d in days:
        streak = streak + 1 if d["contributionCount"] else 0
        best = max(best, streak)
    busiest = max(days, key=lambda d: d["contributionCount"])

    W, X = 1200, 72
    figures = [(f'{cal["totalContributions"]:,}', "contributions in the past year"),
               (f"{active}", "days with a contribution"),
               (f"{best}", "days, longest streak")]
    out = []
    for i, (num, cap) in enumerate(figures):
        x = X + i * 360
        d, _ = text(num, x, 132, 76, "Bold", -0.035)
        c, _ = text(cap, x, 172, 20)
        out.append(f'<path d="{d}" fill="{t["ink"]}"/><path d="{c}" fill="{t["dim"]}"/>')

    weeks = cal["weeks"]
    step = (W - 2 * X) / len(weeks)
    size = step - 4
    top = 236
    fills = [t["well"]] + [t["neon"]] * 4
    alpha = [1, 0.28, 0.5, 0.75, 1]
    cells, months, last_month = [], [], None
    for wi, week in enumerate(weeks):
        x = X + wi * step
        first = dt.date.fromisoformat(week["contributionDays"][0]["date"])
        if first.month != last_month and first.day <= 7 and wi < len(weeks) - 2:
            m, _ = text(first.strftime("%b"), x, top - 14, 16)
            months.append(f'<path d="{m}" fill="{t["faint"]}"/>')
            last_month = first.month
        for d in week["contributionDays"]:
            row = dt.date.fromisoformat(d["date"]).isoweekday() % 7
            lv = LEVEL[d["contributionLevel"]]
            cells.append(f'<rect x="{x:.1f}" y="{top + row * step:.1f}" width="{size:.1f}" height="{size:.1f}" '
                         f'rx="2" fill="{fills[lv]}" fill-opacity="{alpha[lv]}"/>')
    today = days[-1]
    wi, row = len(weeks) - 1, dt.date.fromisoformat(today["date"]).isoweekday() % 7
    tx, ty = X + wi * step + size / 2, top + row * step + size / 2
    ping = (f'<rect class="halo" x="{tx - size / 2:.1f}" y="{ty - size / 2:.1f}" width="{size:.1f}" height="{size:.1f}" rx="2" '
            f'fill="none" stroke="{t["neon"]}" stroke-width="1.5"/>')
    bottom = top + 7 * step + 20
    note, _ = text(f'Busiest day: {busiest["contributionCount"]} contributions on '
                   f'{dt.date.fromisoformat(busiest["date"]).strftime("%-d %b %Y")}.', X, bottom + 26, 18)
    H = round(bottom + 70)
    inner = "".join(out) + "".join(months) + "".join(cells) + ping + f'<path d="{note}" fill="{t["faint"]}"/>'
    style = ("@keyframes halo{0%{transform:scale(1);opacity:.9}70%,100%{transform:scale(2.4);opacity:0}}"
             ".halo{transform-box:fill-box;transform-origin:center;animation:halo 2s cubic-bezier(.2,.8,.2,1) infinite}"
             + REDUCED.format(".halo{animation:none;opacity:0}"))
    label = (f'{cal["totalContributions"]:,} contributions in the past year, {active} days with a contribution, '
             f"longest streak {best} days.")
    return svg(W, H, label, style, card(W, H, t, inner))


# ---------- main ----------

def write(name, theme, content):
    (OUT / f"{name}-{theme}.svg").write_text(content)


def main():
    OUT.mkdir(exist_ok=True)
    cal = None if "--no-stats" in sys.argv else fetch_calendar()
    for theme, t in THEMES.items():
        if "--stats-only" not in sys.argv:
            from hero import hero  # needs no API; kept out of --stats-only
            write("hero", theme, hero(t))
            write("btn-work", theme, button(t, "See my work", True))
            write("btn-resume", theme, button(t, "Download résumé", False))
            for key, label in (("now", "Building now."), ("work", "Things I’ve built."),
                               ("tools", "What I reach for."), ("hours", "Where the hours go.")):
                write(f"h-{key}", theme, heading(t, label))
            write("signature", theme, signature(t))
        if cal:
            write("stats", theme, stats(t, cal))


if __name__ == "__main__":
    main()
