"""The profile hero: the site's drifting dither field around a centred <zg0ul> mark.

Built by build.py (`from hero import hero`)."""
import math

from build import BAYER, HERE, LOGO, REDUCED, THEMES, card, runs, svg, text, width

W, H = 1200, 600
LOOP = 12  # seconds
FRAMES = 8
CELL, GAP = 12, 2


# ---------- the site's drifting field, as a looping crossfade of frames ----------

def _hash(x, y):
    return (math.sin(x * 127.1 + y * 311.7) * 43758.5453) % 1.0


def _noise(x, y):
    xi, yi = math.floor(x), math.floor(y)
    fx, fy = x - xi, y - yi
    ux, uy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = _hash(xi, yi), _hash(xi + 1, yi)
    c, d = _hash(xi, yi + 1), _hash(xi + 1, yi + 1)
    return a + (b - a) * ux + (c - a) * uy + (a - b - c + d) * ux * uy


def fbm(x, y):
    return (_noise(x, y) * 0.5 + _noise(2 * x, 2 * y) * 0.25 + _noise(4 * x, 4 * y) * 0.125) / 0.875


def _smooth(e0, e1, v):
    t = min(max((v - e0) / (e1 - e0), 0), 1)
    return t * t * (3 - 2 * t)


def _rect_dist(px, py, r):
    x0, y0, x1, y1 = r
    dx, dy = max(x0 - px, 0, px - x1), max(y0 - py, 0, py - y1)
    return math.hypot(dx, dy)


def field_frames(text_rects, bias):
    """FRAMES dithered frames of slowly moving fbm noise. The noise origin travels a
    circle, so the last frame flows back into the first. Density fades smoothly to
    zero near text (no hard keep-out box). Two tiers like the site: dim and bright."""
    frames = []
    cols, rows = W // CELL, H // CELL
    for f in range(FRAMES):
        a = 2 * math.pi * f / FRAMES
        ox, oy = 3.0 * math.cos(a), 3.0 * math.sin(a)
        dim, bright = [], []
        for r in range(rows):
            for c in range(cols):
                x, y = c * CELL, r * CELL
                cx, cy = x + CELL / 2, y + CELL / 2
                n = fbm(cx * 0.006 + ox, cy * 0.009 + oy)
                d = _smooth(0.38, 0.78, n) * bias(cx, cy)
                if text_rects:
                    d *= _smooth(14, 90, min(_rect_dist(cx, cy, rr) for rr in text_rects))
                th = (BAYER[r % 4][c % 4] + 0.5) / 16
                if th < d:
                    (bright if th < d - 0.55 else dim).append(f"M{x} {y}h{CELL - GAP}v{CELL - GAP}h-{CELL - GAP}z")
        frames.append(("".join(dim), "".join(bright)))
    return frames


def field_svg(t, frames):
    step = 100 / FRAMES
    css = (f"@keyframes xf{{0%{{opacity:0}}{step * 0.5:.2f}%{{opacity:1}}{step:.2f}%{{opacity:1}}"
           f"{step * 1.5:.2f}%{{opacity:0}}100%{{opacity:0}}}}"
           f".xf{{opacity:0;animation:xf {LOOP}s linear infinite}}")
    out = []
    for i, (dim, bright) in enumerate(frames):
        delay = -LOOP * (i - 0.25) / FRAMES
        out.append(f'<g class="xf" style="animation-delay:{delay:.3f}s">'
                   f'<path d="{dim}" fill="{t["neon"]}" fill-opacity="{t["field_a"]}"/>'
                   f'<path d="{bright}" fill="{t["neon"]}" fill-opacity="{min(1, t["field_a"] * 2.4):.2f}"/></g>')
    # reduced motion: show frame 0 only
    css += REDUCED.format(".xf{animation:none}.xf:first-of-type{opacity:1}")
    return "".join(out), css


# ---------- the wordmark, large, with the nav move ----------

def wordmark(t, x, y, h, cls="wm", centre=False):
    w = h * 1080 / 375
    css = (f".{cls}-rest{{animation:{cls}-rest {LOOP}s infinite}}"
           f".{cls}-rb{{animation:{cls}-rb {LOOP}s cubic-bezier(.7,0,.2,1) infinite}}"
           f"@keyframes {cls}-rest{{0%,38%,62%,100%{{opacity:1}}40.5%,59.5%{{opacity:0}}}}"
           f"@keyframes {cls}-rb{{0%,40%,60%,100%{{transform:none}}43%,57%{{transform:translateX({-294 if centre else -588}px)}}}}"
           # centred: the left half slides right as the bracket slides left, so <Z> stays centred
           + (f".{cls}-l{{animation:{cls}-l {LOOP}s cubic-bezier(.7,0,.2,1) infinite}}"
              f"@keyframes {cls}-l{{0%,40%,60%,100%{{transform:none}}43%,57%{{transform:translateX(294px)}}}}" if centre else "")
           + REDUCED.format(f".{cls}-rest,.{cls}-rb,.{cls}-l{{animation:none}}"))
    body = (f'<svg x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h}" viewBox="10 55 1080 375" fill="{t["neon"]}">'
            f'<g class="{cls}-l"><path d="{LOGO["leftBracket"]}"/><path d="{LOGO["z"]}"/></g>'
            f'<g class="{cls}-rest"><path d="{LOGO["g"]}"/><path d="{LOGO["zero"]}"/>'
            f'<polygon points="{LOGO["slash"]}"/><path d="{LOGO["u"]}"/><path d="{LOGO["l"]}"/></g>'
            f'<g class="{cls}-rb"><path d="{LOGO["rightBracket"]}"/></g></svg>')
    return body, css, w


PING = ("@keyframes halo{0%{transform:scale(1);opacity:.9}70%,100%{transform:scale(3.2);opacity:0}}"
        ".halo{transform-box:fill-box;transform-origin:center;animation:halo 1.8s cubic-bezier(.2,.8,.2,1) infinite}"
        + REDUCED.format(".halo{animation:none;opacity:0}"))


def ping(t, x, y):
    return (f'<circle class="halo" cx="{x}" cy="{y}" r="5" fill="none" stroke="{t["neon"]}" stroke-width="2"/>'
            f'<circle cx="{x}" cy="{y}" r="5" fill="{t["neon"]}"/>')


LEDE1 = lambda t: [("Full-stack engineer. I build ", t["dim"]), ("web platforms,", t["ink"])]
LEDE2 = lambda t: [("mobile apps", t["ink"]), (" and ", t["dim"]), ("the AI inside them.", t["ink"])]


# ---------- B: centred, the mark as the hero ----------

def hero(t):
    mh = 150
    mw = mh * 1080 / 375
    mark, mark_css, _ = wordmark(t, (W - mw) / 2, 62, mh, "bm", centre=True)
    size = 84
    nw = width("Mohammad Zgoul.", size, "Bold", -0.04)
    nx0 = (W - nw) / 2
    name, nx = text("Mohammad Zgoul", nx0, 330, size, "Bold", -0.04)
    dot, nx = text(".", nx, 330, size, "Bold")
    w1 = sum(width(s, 30) for s, _ in LEDE1(t))
    w2 = sum(width(s, 30) for s, _ in LEDE2(t))
    l1, _ = runs(LEDE1(t), (W - w1) / 2, 400, 30)
    l2, _ = runs(LEDE2(t), (W - w2) / 2, 444, 30)
    loc = "Amman, Jordan"
    lw = width(loc, 22) + 22
    lx = (W - lw) / 2
    loc_d, _ = text(loc, lx + 22, 516, 22)
    rects = [((W - mw) / 2 - 6, 56, (W + mw) / 2 + 6, 220), (nx0 - 6, 262, nx + 6, 352),
             ((W - max(w1, w2)) / 2 - 6, 372, (W + max(w1, w2)) / 2 + 6, 454), (lx - 6, 494, lx + lw + 6, 524)]
    bias = lambda x, y: 0.3 + 0.7 * _smooth(80, 560, abs(x - W / 2))
    field, field_css = field_svg(t, field_frames(rects, bias))
    inner = (field + mark + f'<path d="{name}" fill="{t["ink"]}"/><path d="{dot}" fill="{t["neon"]}"/>' + l1 + l2
             + ping(t, lx + 6, 509) + f'<path d="{loc_d}" fill="{t["dim"]}"/>')
    return svg(W, H, "Mohammad Zgoul. Full-stack engineer. I build web platforms, mobile apps and the AI inside them. Amman, Jordan.",
               field_css + mark_css + PING, card(W, H, t, inner))
