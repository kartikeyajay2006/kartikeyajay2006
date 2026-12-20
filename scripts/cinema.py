"""One visual language for every image on the profile, taken from BECOMING.

The film is warm black, ivory type and a single point of golden light, with fine gold line drawings. Every
plate here uses the same idea: a dark room, one light, real work in it.

- Ground: warm near-black. No rounded panels, no hairline boxes, no glow outlines: a plate is a frame of film.
- Type: the film's own faces, embedded in each SVG so it renders the same on every machine.
  Instrument Serif for names, titles and figures, Inter Tight for everything you read, JetBrains Mono only
  where something is literally code.
- Colour: ivory and gold. Emerald (the film's green) means "live" and nothing else; crimson means "down".
  NEYVRO's violet appears in exactly one place, its own logo.
- Copy: what it is and the proof, in sentences. No uppercase eyebrow labels on everything, no pills.

Fonts are subset per SVG when fontTools is installed (CI installs it); without it the whole font file is
embedded, so a plate never falls back to a system face.
"""

import base64
import io
import json
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.join(HERE, "..", "assets", "fonts")

# ── palette (BECOMING's theme.ts) ──────────────────────────────────────────────────────────────────────────
BG = "#0b0a09"          # the room
BG_2 = "#121110"        # a step lighter: a surface the light falls on
LINE = "#262320"        # the rare rule
LINE_2 = "#3a3631"

IVORY = "#f2eee5"       # primary type
IVORY_2 = "#cfc8ba"     # body
DIM = "#8a8478"         # captions
FAINT = "#5b564d"       # the quietest text

GOLD = "#c9a96e"        # the light
GOLD_HI = "#ecd5a3"
GOLD_LO = "#8c7246"

LIVE = "#5fa98c"        # emerald, lifted for small text on black
LIVE_LO = "#234c40"
DOWN = "#b65a4a"        # crimson
WAKE = "#c9a96e"

NEYVRO = "#a46bff"      # only inside NEYVRO's own logo

EASE = "0.42 0 0.58 1"
OUT = "0.16 1 0.3 1"    # fast start, long settle: things arriving

SERIF, SERIF_I, SANS, MONO = "serif", "serif-italic", "sans", "mono"
FAMILY = {SERIF: "'Becoming Serif', 'Iowan Old Style', Georgia, serif",
          SERIF_I: "'Becoming Serif Italic', 'Iowan Old Style', Georgia, serif",
          SANS: "'Becoming Sans', 'Helvetica Neue', Arial, sans-serif",
          MONO: "'Becoming Mono', ui-monospace, Menlo, Consolas, monospace"}
FACE = {SERIF: "Becoming Serif", SERIF_I: "Becoming Serif Italic", SANS: "Becoming Sans", MONO: "Becoming Mono"}


# ── text measurement from the real fonts ───────────────────────────────────────────────────────────────────
_METRICS = None


def _metrics():
    global _METRICS
    if _METRICS is None:
        with open(os.path.join(FONT_DIR, "metrics.json"), encoding="utf-8") as f:
            _METRICS = json.load(f)
    return _METRICS


def width(s, size, font=SANS, weight=400, tracking=0.0):
    """Advance width of s in px, from the font's own advance table (kerning ignored, so a hair generous)."""
    m = _metrics()
    key = font if font != SANS else f"sans-{min((400, 500, 600, 700), key=lambda w: abs(w - weight))}"
    table, upm, fallback = m[key]["w"], m[key]["upm"], m[key]["avg"]
    total = sum(table.get(ch, fallback) for ch in str(s))
    return total / upm * size + tracking * size * max(len(str(s)) - 1, 0)


def fit(s, size, max_w, font=SANS, weight=400, floor=9.0, tracking=0.0):
    while size > floor and width(s, size, font, weight, tracking) > max_w:
        size -= 0.25
    return size


def wrap(s, size, max_w, font=SANS, weight=400):
    """Break at ordinary spaces only, so a no-break space (U+00A0) keeps "22 Aug 2026" on one line."""
    lines, cur = [], ""
    for word in (w for w in str(s).split(" ") if w):
        trial = f"{cur} {word}".strip()
        if cur and width(trial, size, font, weight) > max_w:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


# ── a plate: collects the characters each face draws, then embeds only those glyphs ─────────────────────────
class Plate:
    def __init__(self, w, h, title, desc=""):
        self.w, self.h, self.title, self.desc = w, h, title, desc
        self.used = {}
        self.defs = []

    def mark(self, font, s):
        self.used.setdefault(font, set()).update(str(s))

    def text(self, x, y, s, size, font=SANS, fill=IVORY, weight=400, anchor="start", tracking=0.0,
             opacity=None, extra="", inner=""):
        """One line of text. s is plain text; inner (raw, pre-escaped markup) is appended after it."""
        self.mark(font, s)
        attrs = [f'x="{x:.1f}"', f'y="{y:.1f}"', f'font-family="{FAMILY[font]}"', f'font-size="{size:g}"',
                 f'fill="{fill}"']
        if weight != 400:
            attrs.append(f'font-weight="{weight}"')
        if anchor != "start":
            attrs.append(f'text-anchor="{anchor}"')
        if tracking:
            attrs.append(f'letter-spacing="{tracking * size:.2f}"')
        if opacity is not None:
            attrs.append(f'opacity="{opacity}"')
        if extra:
            attrs.append(extra)
        return f'<text {" ".join(attrs)}>{esc(s)}{inner}</text>'

    def runs(self, x, y, parts, size, font=SANS, anchor="start", extra=""):
        """Mixed runs on one line: parts = [(text, fill, font, weight), ...]."""
        spans = []
        for p in parts:
            t, fill = p[0], p[1]
            f = p[2] if len(p) > 2 and p[2] else font
            wgt = p[3] if len(p) > 3 else 400
            self.mark(f, t)
            fw = f' font-weight="{wgt}"' if wgt != 400 else ""
            spans.append(f'<tspan font-family="{FAMILY[f]}" fill="{fill}"{fw}>{esc(t)}</tspan>')
        a = f' text-anchor="{anchor}"' if anchor != "start" else ""
        return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size:g}" font-family="{FAMILY[font]}"{a} {extra}>'
                + "".join(spans) + "</text>")

    def svg(self, body):
        style = font_css(self.used)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
                f'viewBox="0 0 {self.w} {self.h}" role="img" aria-labelledby="t d">'
                f'<title id="t">{esc(self.title)}</title><desc id="d">{esc(self.desc)}</desc>'
                f'<style>{style}</style><defs>{"".join(self.defs)}</defs>{body}</svg>')


def font_css(used):
    out = []
    for font, chars in sorted(used.items()):
        data = _subset(font, chars)
        weight = "100 900" if font == SANS else "400"
        out.append(f"@font-face{{font-family:'{FACE[font]}';src:url(data:font/woff2;base64,{data}) "
                   f"format('woff2');font-weight:{weight};font-style:normal}}")
    return "".join(out)


def _subset(font, chars):
    path = os.path.join(FONT_DIR, f"{font}.woff2")
    try:
        from fontTools import subset
        from fontTools.ttLib import TTFont
        opts = subset.Options()
        opts.flavor = "woff2"
        opts.layout_features = ["kern", "liga", "tnum", "pnum", "calt", "ccmp", "locl"]
        opts.name_IDs = []
        opts.notdef_outline = True
        f = TTFont(path, recalcTimestamp=False)  # no save-time stamp: same glyphs, same bytes, no empty commits
        sub = subset.Subsetter(options=opts)
        sub.populate(text="".join(sorted(chars | {" "})))
        sub.subset(f)
        buf = io.BytesIO()
        f.flavor = "woff2"
        f.save(buf)
        return base64.b64encode(buf.getvalue()).decode()
    except Exception:
        with open(path, "rb") as fh:
            return base64.b64encode(fh.read()).decode()


# ── small helpers ──────────────────────────────────────────────────────────────────────────────────────────
def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def kt(n):
    return ";".join(f"{i / (n - 1):.4f}" for i in range(n))


def loop(attr, values, dur, begin="0s", spline=EASE):
    n = len(values.split(";"))
    return (f'<animate attributeName="{attr}" values="{values}" keyTimes="{kt(n)}" calcMode="spline" '
            f'keySplines="{";".join([spline] * (n - 1))}" dur="{dur}" begin="{begin}" repeatCount="indefinite"/>')


def _t(v):
    return f"{v:.2f}s" if isinstance(v, (int, float)) else v


def once(attr, frm, to, dur, begin, spline=OUT):
    """Animate once on load and hold the end value (the opening moves of a plate)."""
    dur, begin = _t(dur), _t(begin)
    return (f'<animate attributeName="{attr}" from="{frm}" to="{to}" dur="{dur}" begin="{begin}" '
            f'calcMode="spline" keyTimes="0;1" keySplines="{spline}" fill="freeze"/>')


def fade_in(dur, begin, frm=0, to=1):
    return once("opacity", frm, to, dur, begin)


def rise(dy, dur, begin):
    dur, begin = _t(dur), _t(begin)
    return (f'<animateTransform attributeName="transform" type="translate" from="0 {dy}" to="0 0" dur="{dur}" '
            f'begin="{begin}" calcMode="spline" keyTimes="0;1" keySplines="{OUT}" fill="freeze" additive="sum"/>')


def grain(fid="grain", opacity=0.07, seed=3):
    """Film grain: fine noise, screen-blended, so the black reads as a projected frame, not a flat fill."""
    return (f'<filter id="{fid}" x="0" y="0" width="100%" height="100%">'
            f'<feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="{seed}" stitchTiles="stitch"/>'
            f'<feColorMatrix values="0 0 0 0 0.95  0 0 0 0 0.9  0 0 0 0 0.82  0 0 0 {opacity} 0"/></filter>')


def vignette(gid="vig", strength=0.78):
    return (f'<radialGradient id="{gid}" cx="50%" cy="46%" r="75%">'
            f'<stop offset="55%" stop-color="#000" stop-opacity="0"/>'
            f'<stop offset="100%" stop-color="#000" stop-opacity="{strength}"/></radialGradient>')


def arrow(x, y, size, col, sw=1.2, diag=True):
    """A drawn arrow (the film's faces have no arrow glyphs)."""
    s = size
    if diag:
        return (f'<path d="M{x:.1f} {y:.1f}l{s:.1f} {-s:.1f}M{x + s * 0.28:.1f} {y - s:.1f}H{x + s:.1f}V{y - s * 0.72:.1f}" '
                f'fill="none" stroke="{col}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"/>')
    return (f'<path d="M{x:.1f} {y:.1f}h{s:.1f}M{x + s * 0.66:.1f} {y - s * 0.34:.1f}l{s * 0.34:.1f} {s * 0.34:.1f}'
            f'l{-s * 0.34:.1f} {s * 0.34:.1f}" fill="none" stroke="{col}" stroke-width="{sw}" '
            f'stroke-linecap="round" stroke-linejoin="round"/>')


def point_of_light(cx, cy, r=3.2, halo=26, begin="0s", breathe_dur="4.8s", gid="pol"):
    """BECOMING's golden point of light: a hot core, a soft halo, breathing."""
    return (f'<radialGradient id="{gid}"><stop offset="0" stop-color="{GOLD_HI}" stop-opacity="0.55"/>'
            f'<stop offset="0.35" stop-color="{GOLD}" stop-opacity="0.16"/>'
            f'<stop offset="1" stop-color="{GOLD}" stop-opacity="0"/></radialGradient>',
            f'<g opacity="0">{fade_in("1.6s", begin)}'
            f'<circle cx="{cx}" cy="{cy}" r="{halo}" fill="url(#{gid})">{loop("r", f"{halo};{halo * 1.25:.1f};{halo}", breathe_dur)}</circle>'
            f'<circle cx="{cx}" cy="{cy}" r="{r * 1.9:.1f}" fill="{GOLD}" opacity="0.35"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#fff6df">{loop("opacity", "1;0.82;1", breathe_dur)}</circle></g>')


def rng(seed):
    return random.Random(seed)


def write(path, svg):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(svg)
    os.replace(tmp, path)


def fmt_int(n):
    return f"{n:,}"


# ── one-off: build metrics.json from the font files (run locally; the result is committed) ──────────────────
def build_metrics():
    from fontTools.ttLib import TTFont
    from fontTools.varLib import instancer
    out = {}

    def table(f):
        cmap, hmtx = f.getBestCmap(), f["hmtx"].metrics
        w = {chr(c): hmtx[g][0] for c, g in cmap.items() if c < 0x2200}
        return {"upm": f["head"].unitsPerEm, "w": w, "avg": round(sum(w.values()) / len(w))}

    for name in (SERIF, SERIF_I, MONO):
        out[name] = table(TTFont(os.path.join(FONT_DIR, f"{name}.woff2")))
    for wgt in (400, 500, 600, 700):
        f = TTFont(os.path.join(FONT_DIR, "sans.woff2"))
        out[f"sans-{wgt}"] = table(instancer.instantiateVariableFont(f, {"wght": wgt}))
    with open(os.path.join(FONT_DIR, "metrics.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, separators=(",", ":"), ensure_ascii=False)
    print("metrics written")


if __name__ == "__main__":
    import sys
    if "--metrics" in sys.argv:
        build_metrics()
