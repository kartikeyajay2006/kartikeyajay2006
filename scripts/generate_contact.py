#!/usr/bin/env python3
"""The last plate: assets/plates/contact.svg, and the six channel buttons under it (assets/plates/channels/).

The README ends at a black hole, lit the colour of film: a spinning Keplerian accretion disk (inner rings
faster), its far side bent up and over the shadow into a halo, a photon ring, the approaching side burning
brighter, matter spiralling in and vanishing at the horizon, and starlight smeared into arcs around it.
The near half of every ring is drawn over the shadow and the far half under it, using two half-plane clips.
Under it: who I am, "Let's build.", and what I am open to.

The buttons: an SVG shown through <img> cannot hold a working link, so the plate is decoration and every
button is its own image wrapped in a real <a href> in the README. A point of light runs once round each
button's edge in turn, so it seems to pass from one door to the next. The NEYVRO button carries the
official emblem.

Nothing here reads live data, so no workflow needs to run it: run it by hand after changing it
(python scripts/generate_contact.py, with fonttools and brotli installed for subset fonts).

Never-fail contract: this script always exits 0, and writes files only after every one has rendered.
"""
import base64
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cinema as C  # noqa: E402

OUT_PATH = os.environ.get("CONTACT_PATH", "assets/plates/contact.svg")
CHANNEL_DIR = os.environ.get("CHANNEL_DIR", "assets/plates/channels")
EMBLEM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "media", "neyvro", "ring-64.webp")

CHANNELS = [
    # file, name, under it
    ("neyvro", "NEYVRO", "neyvro.ai"),
    ("github", "GitHub", "@kartikeyajay2006"),
    ("portfolio", "Portfolio", "the night city"),
    ("linkedin", "LinkedIn", "in/kartikeya2006"),
    ("kovidam", "Kovidam", "kovidam.co.in"),
    ("email", "Email", "say hello"),
]

# ------------------------------------------------------------------ the plate: the event horizon
W, H = 1000, 560
HX, HY, RS = 500, 196, 54          # centre and radius of the shadow
TILT = 0.15                        # disk flattening (ry / rx)
R_IN, R_OUT = 70, 340              # inner edge (innermost stable orbit) and outer edge of the disk

WHITE = "#fff6df"
AMBER = "#9a6a34"
EMBER = "#3d2712"


def _ellipse_perim(rx, ry):
    return math.pi * (3 * (rx + ry) - math.sqrt((3 * rx + ry) * (rx + 3 * ry)))


def build_plate():
    rnd = C.rng(1307)
    p = C.Plate(W, H, "Let's build: Kartikeya Yadav, co-founder and CTO of NEYVRO",
                "The profile ends at a black hole lit in gold: a white-hot accretion disk spins around a black shadow, "
                "its far side bent up over the top by gravity into a glowing halo, with a thin photon ring and matter "
                "spiralling in until it vanishes at the horizon. Below it: Kartikeya Yadav, co-founder and CTO of "
                "NEYVRO. Let's build. Open to collaborations, opportunities and ambitious builds. The six buttons "
                "directly below this image are real links: NEYVRO, GitHub, Portfolio, LinkedIn, Kovidam and Email.")
    p.defs += [
        f'<clipPath id="bhFar"><rect x="0" y="0" width="{W}" height="{HY}"/></clipPath>',
        f'<clipPath id="bhNear"><rect x="0" y="{HY}" width="{W}" height="{H - HY}"/></clipPath>',
        f'<radialGradient id="bhSpace" cx="0.5" cy="0.36" r="0.8"><stop offset="0" stop-color="#17120b"/>'
        f'<stop offset="0.45" stop-color="{C.BG}"/><stop offset="1" stop-color="#060504"/></radialGradient>',
        f'<linearGradient id="bhDisk" gradientUnits="userSpaceOnUse" x1="{HX - R_OUT}" y1="0" x2="{HX + R_OUT}" y2="0">'
        f'<stop offset="0" stop-color="{WHITE}"/><stop offset="0.22" stop-color="{C.GOLD_HI}"/>'
        f'<stop offset="0.55" stop-color="{C.GOLD}"/><stop offset="0.8" stop-color="{AMBER}"/>'
        f'<stop offset="1" stop-color="{EMBER}"/></linearGradient>',
        f'<linearGradient id="bhDiskU" gradientUnits="userSpaceOnUse" x1="-{R_OUT}" y1="0" x2="{R_OUT}" y2="0">'
        f'<stop offset="0" stop-color="{WHITE}"/><stop offset="0.25" stop-color="#f3e2bd"/>'
        f'<stop offset="0.55" stop-color="{C.GOLD}"/><stop offset="0.8" stop-color="{AMBER}"/>'
        f'<stop offset="1" stop-color="#22160a"/></linearGradient>',
        f'<radialGradient id="bhSheetG" gradientUnits="userSpaceOnUse" cx="0" cy="0" r="{R_OUT}">'
        f'<stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset="{R_IN / R_OUT - 0.01:.3f}" stop-color="#fff" stop-opacity="0"/>'
        f'<stop offset="{R_IN / R_OUT + 0.02:.3f}" stop-color="#fff" stop-opacity="0.95"/><stop offset="0.38" stop-color="#fff" stop-opacity="0.6"/>'
        f'<stop offset="0.65" stop-color="#fff" stop-opacity="0.24"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>',
        f'<mask id="bhSheetM" maskUnits="userSpaceOnUse" x="-{R_OUT + 10}" y="-{R_OUT + 10}" width="{2 * R_OUT + 20}" '
        f'height="{2 * R_OUT + 20}"><circle cx="0" cy="0" r="{R_OUT}" fill="url(#bhSheetG)"/></mask>',
        f'<radialGradient id="bhSheetGn" gradientUnits="userSpaceOnUse" cx="0" cy="0" r="{R_OUT}">'
        f'<stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset="{R_IN / R_OUT - 0.01:.3f}" stop-color="#fff" stop-opacity="0"/>'
        f'<stop offset="{R_IN / R_OUT + 0.02:.3f}" stop-color="#fff" stop-opacity="0.95"/><stop offset="0.34" stop-color="#fff" stop-opacity="0.5"/>'
        f'<stop offset="0.6" stop-color="#fff" stop-opacity="0.07"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>',
        f'<mask id="bhSheetMn" maskUnits="userSpaceOnUse" x="-{R_OUT + 10}" y="-{R_OUT + 10}" width="{2 * R_OUT + 20}" '
        f'height="{2 * R_OUT + 20}"><circle cx="0" cy="0" r="{R_OUT}" fill="url(#bhSheetGn)"/></mask>',
        f'<linearGradient id="bhHalo" gradientUnits="userSpaceOnUse" x1="0" y1="{HY - 110}" x2="0" y2="{HY + 110}">'
        f'<stop offset="0" stop-color="{WHITE}"/><stop offset="0.45" stop-color="{C.GOLD_HI}"/>'
        f'<stop offset="0.7" stop-color="{C.GOLD}" stop-opacity="0.55"/><stop offset="1" stop-color="{AMBER}" stop-opacity="0.25"/>'
        f'</linearGradient>',
        f'<radialGradient id="bhBloom" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="{C.GOLD}" stop-opacity="0.34"/>'
        f'<stop offset="0.5" stop-color="{AMBER}" stop-opacity="0.09"/><stop offset="1" stop-color="{AMBER}" stop-opacity="0"/></radialGradient>',
        '<filter id="bhGlow" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="2.2" result="b"/>'
        '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>',
        '<filter id="bhSoft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="7"/></filter>',
        C.grain("cg"), C.vignette("cv", 0.7),
        f'<linearGradient id="fall" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{C.GOLD}" stop-opacity="0"/>'
        f'<stop offset="1" stop-color="{C.GOLD}" stop-opacity="0.7"/></linearGradient>',
    ]
    b = [f'<rect width="{W}" height="{H}" fill="url(#bhSpace)"/>']

    # ---- stars, and starlight smeared into arcs near the hole
    for i in range(120):
        x, y = rnd.uniform(6, W - 6), rnd.uniform(6, H - 6)
        if math.hypot(x - HX, (y - HY) * 1.4) < 150 or (300 < y < 520 and 180 < x < 820):
            continue
        tw = (C.loop("opacity", "0.9;0.1;0.9", f"{rnd.uniform(2, 6):.1f}s", f"{rnd.uniform(0, 5):.1f}s") if i % 3 == 0 else "")
        b.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rnd.choice((0.45, 0.6, 0.8, 1.0))}" '
                 f'fill="{rnd.choice((WHITE, C.IVORY, C.GOLD_HI))}" opacity="{rnd.uniform(0.25, 0.8):.2f}">{tw}</circle>')
    for i in range(12):
        r = rnd.uniform(118, 170)
        span = rnd.uniform(14, 34)
        a0 = rnd.uniform(188, 352 - span)   # above the hole, clear of the words
        x0, y0 = HX + r * math.cos(math.radians(a0)), HY + r * math.sin(math.radians(a0))
        x1, y1 = HX + r * math.cos(math.radians(a0 + span)), HY + r * math.sin(math.radians(a0 + span))
        b.append(f'<path d="M{x0:.1f},{y0:.1f} A{r:.1f},{r:.1f} 0 0 1 {x1:.1f},{y1:.1f}" fill="none" stroke="{C.IVORY_2}" '
                 f'stroke-width="{rnd.uniform(0.5, 1.1):.2f}" stroke-linecap="round" opacity="0.3">'
                 f'{C.loop("opacity", "0.4;0.06;0.4", f"{rnd.uniform(3, 7):.1f}s", f"{rnd.uniform(0, 4):.1f}s")}</path>')

    # ---- bloom, then the lensed halo (the far side of the disk bent over the shadow)
    b.append(f'<ellipse cx="{HX}" cy="{HY}" rx="350" ry="150" fill="url(#bhBloom)"/>')
    b.append(f'<circle cx="{HX}" cy="{HY}" r="{RS + 26}" fill="none" stroke="url(#bhHalo)" stroke-width="30" opacity="0.5" filter="url(#bhSoft)"/>')
    b.append(f'<circle cx="{HX}" cy="{HY}" r="{RS + 22}" fill="none" stroke="url(#bhHalo)" stroke-width="26" opacity="0.3"/>')
    for i in range(16):
        r = RS + 6 + i * 2.6
        per = 2 * math.pi * r
        dash = " ".join(f"{rnd.uniform(24, 90):.0f} {rnd.uniform(2, 9):.0f}" for _ in range(3))
        dur = 2.0 + i * 0.32
        b.append(f'<circle cx="{HX}" cy="{HY}" r="{r:.1f}" fill="none" stroke="url(#bhHalo)" stroke-width="{1.7 - i * 0.07:.2f}" '
                 f'stroke-dasharray="{dash}" opacity="{0.95 - i * 0.045:.2f}" filter="url(#bhGlow)">'
                 f'<animate attributeName="stroke-dashoffset" values="0;{per:.0f}" dur="{dur:.2f}s" repeatCount="indefinite"/></circle>')

    # ---- the disk: a smooth plasma sheet (face-on, squashed by the tilt, Doppler-tinted left to right),
    # then hairline Keplerian streaks over it. Drawn twice: the far half under the shadow, the near half
    # over it. It turns counter-clockwise on screen, so the left side comes towards us and burns brighter.
    def sheet(mask):
        return (f'<g transform="translate({HX} {HY}) scale(1 {TILT})"><rect x="-{R_OUT + 10}" y="-{R_OUT + 10}" '
                f'width="{2 * R_OUT + 20}" height="{2 * R_OUT + 20}" fill="url(#bhDiskU)" mask="url(#{mask})"/></g>')
    rings = []
    n = 46
    for i in range(n):
        rx = R_IN + 2 + (i / (n - 1)) ** 1.3 * (R_OUT - R_IN - 8)
        ry = rx * TILT
        per = _ellipse_perim(rx, ry)
        dash = " ".join(f"{rnd.uniform(16, 110):.0f} {rnd.uniform(3, 22):.0f}" for _ in range(3))
        dur = 1.5 * (rx / R_IN) ** 1.5         # Kepler: farther rings orbit slower
        sw = 1.7 - 1.15 * i / (n - 1) + rnd.uniform(-0.2, 0.25)
        op = (0.95 - 0.6 * i / (n - 1)) * rnd.uniform(0.7, 1)
        rings.append(f'<ellipse cx="{HX}" cy="{HY}" rx="{rx:.1f}" ry="{ry:.1f}" fill="none" stroke="url(#bhDisk)" '
                     f'stroke-width="{sw:.2f}" stroke-dasharray="{dash}" stroke-linecap="round" opacity="{op:.2f}">'
                     f'<animate attributeName="stroke-dashoffset" values="0;{per:.0f}" dur="{dur:.2f}s" repeatCount="indefinite"/></ellipse>')
    streaks = f'<g filter="url(#bhGlow)">{"".join(rings)}</g>'
    b.append(f'<g clip-path="url(#bhFar)">{sheet("bhSheetM")}{streaks}</g>')

    # a hot spot riding the innermost stable orbit, with a trail; behind the hole on the far side
    def hot_spot():
        rx, ry, dur = R_IN + 8, (R_IN + 8) * TILT, 2.4
        pts = ";".join(f"{HX + rx * math.cos(-2 * math.pi * s / 72):.1f},{HY + ry * math.sin(-2 * math.pi * s / 72):.1f}"
                       for s in range(73))
        out = []
        for k in range(9):
            out.append(f'<circle cx="0" cy="0" r="{3.4 - k * 0.3:.1f}" fill="{WHITE if k == 0 else C.GOLD_HI}" '
                       f'opacity="0" filter="url(#bhGlow)"><set attributeName="opacity" to="{1 - k * 0.1:.2f}" begin="0s"/>'
                       f'<animateMotion values="{pts}" dur="{dur}s" begin="{-k * 0.045:.3f}s" repeatCount="indefinite"/></circle>')
        return "".join(out)
    b.append(hot_spot())

    # matter spiralling in, fading at the horizon
    for k in range(26):
        a0 = rnd.uniform(0, 2 * math.pi)
        r0 = rnd.uniform(200, 340)
        turns = rnd.uniform(1.4, 2.4)
        pts = []
        for s in range(61):
            t = s / 60
            r = r0 * (1 - t) ** 1.6 + (RS + 2) * (1 - (1 - t) ** 1.6)
            a = a0 - turns * 2 * math.pi * t ** 0.8
            pts.append(f"{HX + r * math.cos(a):.1f},{HY + r * math.sin(a) * TILT:.1f}")
        dur = rnd.uniform(5, 9)
        col = rnd.choice((WHITE, C.GOLD_HI, C.GOLD))
        b.append(f'<circle r="{rnd.uniform(0.9, 1.8):.1f}" fill="{col}" opacity="0" filter="url(#bhGlow)">'
                 f'<set attributeName="opacity" to="0.9" begin="0s"/>'
                 f'<animateMotion path="M{" L".join(pts)}" dur="{dur:.2f}s" begin="{-rnd.uniform(0, dur):.2f}s" repeatCount="indefinite"/>'
                 f'</circle>')

    # ---- the shadow and its photon ring
    b.append(f'<circle cx="{HX}" cy="{HY}" r="{RS}" fill="#000"/>')
    b.append(f'<circle cx="{HX}" cy="{HY}" r="{RS + 1.6}" fill="none" stroke="{WHITE}" stroke-width="1.8" filter="url(#bhGlow)">'
             f'{C.loop("opacity", "1;0.6;1", "1.6s")}</circle>')
    b.append(f'<circle cx="{HX}" cy="{HY}" r="{RS - 3}" fill="none" stroke="{C.GOLD}" stroke-width="0.8" opacity="0.35"/>')
    # near halves of the disk (and the hot spot) pass in front of the shadow
    b.append(f'<g clip-path="url(#bhNear)">{sheet("bhSheetMn")}{streaks}{hot_spot()}</g>')
    # the lensed underside of the disk: a thin arc hugging the bottom of the shadow
    a0, a1 = math.radians(28), math.radians(152)
    b.append(f'<path d="M{HX + (RS + 3) * math.cos(a0):.1f},{HY + (RS + 3) * math.sin(a0):.1f} '
             f'A{RS + 3},{RS + 3} 0 0 1 {HX + (RS + 3) * math.cos(a1):.1f},{HY + (RS + 3) * math.sin(a1):.1f}" fill="none" '
             f'stroke="{C.GOLD_HI}" stroke-width="1.4" stroke-linecap="round" filter="url(#bhGlow)">'
             f'{C.loop("opacity", "0.85;0.45;0.85", "1.6s")}</path>')

    # ---- the words
    b.append(f'<g opacity="0">{C.fade_in(1.4, 0.4)}'
             + p.runs(HX, 352, [("KARTIKEYA YADAV", C.IVORY_2, C.SANS, 500), (" \u00a0·\u00a0 ", C.FAINT, C.SANS),
                                ("CO-FOUNDER & CTO, NEYVRO", C.GOLD, C.SANS, 500)], 12.5, C.SANS, anchor="middle",
                      extra=f'letter-spacing="{0.22 * 12.5:.2f}"') + "</g>")
    b.append(f'<g opacity="0">{C.fade_in(1.6, 0.8)}{C.rise(10, 1.6, 0.8)}'
             + p.text(HX, 438, "Let’s build.", 92, C.SERIF, C.IVORY, anchor="middle", tracking=-0.012) + "</g>")
    b.append(f'<g opacity="0">{C.fade_in(1.4, 1.5)}'
             + p.text(HX, 482, "Open to collaborations, opportunities and ambitious builds.", 23, C.SERIF_I, C.IVORY_2,
                      anchor="middle") + "</g>")
    # a point of light falls towards the buttons below
    b.append(f'<g opacity="0">{C.fade_in(1, 2.2)}'
             f'<line x1="{HX}" y1="506" x2="{HX}" y2="548" stroke="url(#fall)" stroke-width="1"/>'
             f'<circle cx="{HX}" cy="506" r="2.2" fill="{WHITE}">'
             f'<animate attributeName="cy" values="506;548;548" keyTimes="0;0.6;1" dur="2.4s" begin="2.2s" '
             f'calcMode="spline" keySplines="{C.EASE};0 0 1 1" repeatCount="indefinite"/>'
             f'<animate attributeName="opacity" values="0;1;1;0;0" keyTimes="0;0.1;0.5;0.62;1" dur="2.4s" begin="2.2s" '
             f'repeatCount="indefinite"/></circle></g>')

    b += [f'<rect width="{W}" height="{H}" fill="url(#cv)"/>',
          f'<rect width="{W}" height="{H}" filter="url(#cg)" opacity="0.9"/>']
    return p.svg("".join(b))


# ------------------------------------------------------------------ the buttons
BW, BH = 124, 52
LAP = 7.2              # seconds for the light to visit all six buttons


def emblem():
    try:
        with open(EMBLEM, "rb") as f:
            return base64.b64encode(f.read()).decode()
    except OSError:
        return ""


def build_button(i, kind, name, sub):
    p = C.Plate(BW, BH, f"{name}: {sub}")
    r = 10
    per = 2 * (BW - 2 - 2 * r) + 2 * (BH - 2 - 2 * r) + 2 * math.pi * r
    t0, t1 = i / len(CHANNELS), (i + 1) / len(CHANNELS)
    seg = 46
    x_text = 16
    body = [f'<rect x="0.5" y="0.5" width="{BW - 1}" height="{BH - 1}" rx="{r + 0.5}" fill="#100e0c" stroke="{C.LINE_2}"/>']
    if kind == "neyvro":
        data = emblem()
        if data:
            body.append(f'<image href="data:image/webp;base64,{data}" x="10" y="13" width="26" height="26"/>')
            x_text = 42
    # the light running once round the edge, in its turn
    body.append(f'<rect x="1" y="1" width="{BW - 2}" height="{BH - 2}" rx="{r}" fill="none" stroke="{C.GOLD_HI}" '
                f'stroke-width="1.3" stroke-linecap="round" stroke-dasharray="{seg} {per - seg:.1f}" '
                f'stroke-dashoffset="{per:.1f}" opacity="0">'
                f'<animate attributeName="stroke-dashoffset" values="{per:.1f};{per:.1f};0;0" '
                f'keyTimes="0;{t0:.4f};{t1:.4f};1" dur="{LAP}s" repeatCount="indefinite"/>'
                f'<animate attributeName="opacity" values="0;0;1;1;0;0" '
                f'keyTimes="0;{t0:.4f};{t0 + 0.01:.4f};{t1 - 0.01:.4f};{t1:.4f};1" dur="{LAP}s" repeatCount="indefinite"/></rect>')
    name_size = C.fit(name, 20, BW - x_text - 24, C.SERIF)
    sub_size = C.fit(sub, 10.5, BW - x_text - 10, C.SANS)
    body.append(p.text(x_text, 25, name, name_size, C.SERIF, C.IVORY))
    body.append(p.text(x_text, 40, sub, sub_size, C.SANS, C.GOLD if kind == "neyvro" else C.DIM))
    body.append(C.arrow(BW - 19, 19, 6.5, C.GOLD, sw=1.2))
    return p.svg("".join(body))


def main():
    try:
        plate = build_plate()
        buttons = {kind: build_button(i, kind, name, sub) for i, (kind, name, sub) in enumerate(CHANNELS)}
        if "</svg>" not in plate or any("</svg>" not in s for s in buttons.values()):
            raise ValueError("sanity check failed")
    except Exception as e:  # noqa: BLE001 - never fail
        print(f"WARNING: contact plate not regenerated, keeping the existing files: {e}", file=sys.stderr)
        return 0
    try:
        C.write(OUT_PATH, plate)
        print(f"Wrote {OUT_PATH} ({len(plate):,} bytes)")
        for kind, svg in buttons.items():
            path = os.path.join(CHANNEL_DIR, f"{kind}.svg")
            C.write(path, svg)
            print(f"Wrote {path} ({len(svg):,} bytes)")
    except OSError as e:
        print(f"WARNING: could not write the contact files: {e}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
