#!/usr/bin/env python3
"""The opening plate: the profile's title card, in BECOMING's light.

A dark room and one beam of light from the top right. The dust in the beam is real: one mote for every day
I contributed in the last twelve months, sized by how much I shipped that day, oldest farthest from the
light. The name comes into focus the way a title does; the dot on the "i" is the film's golden point of light.

Never-fail contract: exits 0 and leaves the existing file alone if anything goes wrong.
"""

import math
import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cinema as C  # noqa: E402

OUT_PATH = os.environ.get("OPENING_PATH", "assets/plates/opening.svg")
W, H = 1000, 540

FIRST, LAST = "Kartikeya", "Yadav"
ROLE = "CO-FOUNDER & CTO, NEYVRO"
LINE = "I build AI agents that act — and prove it, with a person in charge."

# the beam: from a source above the top-right corner, opening toward the lower left
SRC = (958.0, -70.0)
AIM = (250.0, 640.0)
W_SRC, W_END = 70.0, 760.0


def beam_frame():
    ax, ay = AIM[0] - SRC[0], AIM[1] - SRC[1]
    length = math.hypot(ax, ay)
    ux, uy = ax / length, ay / length
    nx, ny = -uy, ux
    return ux, uy, nx, ny, length


def beam_polygon(scale=1.0):
    ux, uy, nx, ny, length = beam_frame()
    a, b = W_SRC * scale / 2, W_END * scale / 2
    ex, ey = SRC[0] + ux * length, SRC[1] + uy * length
    pts = [(SRC[0] + nx * a, SRC[1] + ny * a), (ex + nx * b, ey + ny * b),
           (ex - nx * b, ey - ny * b), (SRC[0] - nx * a, SRC[1] - ny * a)]
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)


def dust(days, p):
    """One mote per active day, placed along the beam by date; size and brightness by that day's count."""
    ux, uy, nx, ny, length = beam_frame()
    active = [(d, c) for d, c in days if c > 0]
    if not active:
        return ""
    peak = max(c for _, c in active)
    n_days = len(days)
    index = {d: i for i, (d, _) in enumerate(days)}
    r = C.rng(2006)
    out = []
    for d, c in active:
        age = 1 - index[d] / max(n_days - 1, 1)          # 0 = today, 1 = a year ago
        t = 0.16 + 0.80 * age                             # newest nearest the light
        half = (W_SRC + (W_END - W_SRC) * t) / 2
        v = (r.random() * 2 - 1) ** 3 * 0.9                # most motes near the axis
        x = SRC[0] + ux * length * t + nx * half * v
        y = SRC[1] + uy * length * t + ny * half * v
        if not (-10 < x < W + 10 and -10 < y < H + 10):
            continue
        k = math.sqrt(c / peak)
        rad = 0.55 + 2.1 * k
        core = 0.30 + 0.62 * k * (1 - 0.55 * abs(v))
        drift = 10 + r.random() * 22
        dx, dy = (r.random() - 0.5) * 18, (r.random() - 0.5) * 12 - 4
        tw = 3.5 + r.random() * 5
        out.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rad:.2f}" fill="{C.GOLD_HI if k > 0.45 else C.IVORY}" '
            f'opacity="{core:.2f}">'
            f'<animateTransform attributeName="transform" type="translate" values="0 0;{dx:.1f} {dy:.1f};0 0" '
            f'dur="{drift:.1f}s" repeatCount="indefinite" calcMode="spline" keyTimes="0;0.5;1" '
            f'keySplines="{C.EASE};{C.EASE}"/>'
            f'<animate attributeName="opacity" values="{core:.2f};{core * 0.45:.2f};{core:.2f}" dur="{tw:.1f}s" '
            f'begin="{r.random() * 4:.1f}s" repeatCount="indefinite"/></circle>')
    return "".join(out)


T_APPEAR, T_GO, T_LAND = 0.2, 0.55, 2.75
P0 = (868.0, 74.0)


def cubic(p0, c1, c2, p1, t):
    u = 1 - t
    return (u ** 3 * p0[0] + 3 * u * u * t * c1[0] + 3 * u * t * t * c2[0] + t ** 3 * p1[0],
            u ** 3 * p0[1] + 3 * u * u * t * c1[1] + 3 * u * t * t * c2[1] + t ** 3 * p1[1])


def travel(x1, y1, size):
    """The point appears high in the beam, glides to the i, lands with a ripple and a thin anamorphic streak."""
    c1, c2 = (720.0, 18.0), (430.0, y1 - 70)
    pts = [cubic(P0, c1, c2, (x1, y1), i / 200) for i in range(201)]
    length = sum(math.dist(pts[i], pts[i + 1]) for i in range(200))
    rel = (f"M0 0C{c1[0] - P0[0]:.1f} {c1[1] - P0[1]:.1f} {c2[0] - P0[0]:.1f} {c2[1] - P0[1]:.1f} "
           f"{x1 - P0[0]:.1f} {y1 - P0[1]:.1f}")
    absd = f"M{P0[0]} {P0[1]}C{c1[0]} {c1[1]} {c2[0]} {c2[1]} {x1:.1f} {y1:.1f}"
    glide = "0.62 0 0.3 1"
    dur = T_LAND - T_GO
    r, halo = size * 0.036, size * 0.22
    trail = (f'<path d="{absd}" fill="none" stroke="url(#trail)" stroke-width="1.3" stroke-linecap="round" '
             f'stroke-dasharray="{length:.1f} {length + 10:.1f}" stroke-dashoffset="{length:.1f}" opacity="0.9">'
             f'<animate attributeName="stroke-dashoffset" from="{length:.1f}" to="0" dur="{dur:.2f}s" begin="{T_GO}s" '
             f'calcMode="spline" keyTimes="0;1" keySplines="{glide}" fill="freeze"/>'
             f'<animate attributeName="opacity" from="0.9" to="0" dur="1.6s" begin="{T_LAND - 0.2:.2f}s" fill="freeze"/></path>')
    point = (f'<g opacity="0">{C.fade_in(0.7, T_APPEAR)}<g>'
             f'<animateMotion path="{rel}" dur="{dur:.2f}s" begin="{T_GO}s" calcMode="spline" keyPoints="0;1" '
             f'keyTimes="0;1" keySplines="{glide}" fill="freeze"/>'
             f'<circle cx="{P0[0]}" cy="{P0[1]}" r="{halo:.1f}" fill="url(#halo)">'
             f'{C.loop("r", f"{halo:.1f};{halo * 1.28:.1f};{halo:.1f}", "4.8s")}</circle>'
             f'<circle cx="{P0[0]}" cy="{P0[1]}" r="{r * 1.9:.1f}" fill="{C.GOLD}" opacity="0.32"/>'
             f'<circle cx="{P0[0]}" cy="{P0[1]}" r="{r:.1f}" fill="#fff6df">{C.loop("opacity", "1;0.8;1", "4.8s")}</circle>'
             f'</g></g>')
    ripple = (f'<circle cx="{x1:.1f}" cy="{y1:.1f}" r="{r:.1f}" fill="none" stroke="{C.GOLD_HI}" stroke-width="1" opacity="0">'
              f'<animate attributeName="r" from="{r:.1f}" to="{size * 0.5:.1f}" dur="1.5s" begin="{T_LAND}s" '
              f'calcMode="spline" keyTimes="0;1" keySplines="{C.OUT}" fill="freeze"/>'
              f'<animate attributeName="opacity" values="0;0.7;0" keyTimes="0;0.08;1" dur="1.5s" begin="{T_LAND}s" '
              f'fill="freeze"/></circle>')
    streak = (f'<ellipse cx="{x1:.1f}" cy="{y1:.1f}" rx="40" ry="1.4" fill="url(#flare)" opacity="0">'
              f'<animate attributeName="opacity" values="0;0.9;0" keyTimes="0;0.2;1" dur="2.2s" begin="{T_LAND - 0.05:.2f}s" fill="freeze"/>'
              f'<animate attributeName="rx" values="30;330;260" keyTimes="0;0.3;1" dur="2.2s" begin="{T_LAND - 0.05:.2f}s" '
              f'fill="freeze"/></ellipse>')
    return trail + streak + ripple + point


def bokeh():
    """A few big, soft, out-of-focus motes close to the lens: depth in front of the beam."""
    r = C.rng(19)
    out = []
    for _ in range(9):
        t = 0.12 + r.random() * 0.75
        x = SRC[0] + (AIM[0] - SRC[0]) * t + (r.random() - 0.5) * 260
        y = SRC[1] + (AIM[1] - SRC[1]) * t + (r.random() - 0.5) * 120
        rad = 9 + r.random() * 22
        op = 0.05 + r.random() * 0.07
        dur = 26 + r.random() * 20
        dx, dy = (r.random() - 0.5) * 60, (r.random() - 0.5) * 34
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rad:.1f}" fill="url(#bokeh)" opacity="{op:.3f}">'
                   f'<animateTransform attributeName="transform" type="translate" values="0 0;{dx:.1f} {dy:.1f};0 0" '
                   f'dur="{dur:.1f}s" repeatCount="indefinite" calcMode="spline" keyTimes="0;0.5;1" '
                   f'keySplines="{C.EASE};{C.EASE}"/></circle>')
    return f'<g opacity="0">{C.fade_in(4, 1.2)}{"".join(out)}</g>'


def build(days, stats):
    active = stats["active_days"]
    p = C.Plate(W, H, f"{FIRST} {LAST} — co-founder and CTO of NEYVRO",
                f"{FIRST} {LAST}. Co-founder and CTO of NEYVRO. {LINE} A beam of light falls from the top right "
                f"through dust; every mote is one of the {active} days I contributed in the last year.")
    x0 = 70
    size = 156
    y1, y2 = 236, 380

    # name geometry: kerning is switched off on the name so the dot of the i lands exactly
    w_kart = C.width("Kart", size, C.SERIF)
    i_cx = x0 + w_kart + 0.1135 * size
    i_cy = y1 - 0.6575 * size
    i_cx -= 4  # letter-spacing -1 moves each later glyph left by 1px: the dot sits after four glyphs

    p.defs += [
        C.grain(), C.vignette(),
        '<filter id="soft" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="16"/></filter>',
        '<filter id="softer" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="9"/></filter>',
        f'<filter id="focus" x="-10%" y="-30%" width="120%" height="160%"><feGaussianBlur stdDeviation="0">'
        f'<animate attributeName="stdDeviation" values="14;0" dur="2.6s" begin="{T_LAND - 0.25:.2f}s" calcMode="spline" '
        f'keyTimes="0;1" keySplines="{C.OUT}" fill="freeze"/></feGaussianBlur></filter>',
        f'<linearGradient id="beam" gradientUnits="userSpaceOnUse" x1="{SRC[0]}" y1="{SRC[1]}" x2="{AIM[0]}" y2="{AIM[1]}">'
        f'<stop offset="0" stop-color="{C.GOLD_HI}" stop-opacity="0.40"/>'
        f'<stop offset="0.5" stop-color="{C.GOLD}" stop-opacity="0.085"/>'
        f'<stop offset="1" stop-color="{C.GOLD}" stop-opacity="0"/></linearGradient>',
        f'<linearGradient id="lit" gradientUnits="userSpaceOnUse" x1="{x0}" y1="{y2}" x2="{x0 + 560}" y2="{y1 - 120}">'
        f'<stop offset="0" stop-color="#b9b1a3"/><stop offset="0.55" stop-color="{C.IVORY}"/>'
        f'<stop offset="1" stop-color="#fffaf0"/></linearGradient>',
        f'<radialGradient id="flare" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="{C.GOLD_HI}" stop-opacity="0.9"/>'
        f'<stop offset="0.25" stop-color="{C.GOLD}" stop-opacity="0.35"/><stop offset="1" stop-color="{C.GOLD}" stop-opacity="0"/></radialGradient>',
        f'<linearGradient id="trail" gradientUnits="userSpaceOnUse" x1="{P0[0]}" y1="{P0[1]}" x2="{i_cx:.1f}" y2="{i_cy:.1f}">'
        f'<stop offset="0" stop-color="{C.GOLD}" stop-opacity="0"/><stop offset="1" stop-color="{C.GOLD_HI}" stop-opacity="0.85"/></linearGradient>',
        f'<radialGradient id="halo"><stop offset="0" stop-color="{C.GOLD_HI}" stop-opacity="0.55"/>'
        f'<stop offset="0.35" stop-color="{C.GOLD}" stop-opacity="0.16"/><stop offset="1" stop-color="{C.GOLD}" stop-opacity="0"/></radialGradient>',
        f'<radialGradient id="bokeh"><stop offset="0" stop-color="{C.GOLD_HI}" stop-opacity="0.9"/>'
        f'<stop offset="0.7" stop-color="{C.GOLD}" stop-opacity="0.5"/><stop offset="1" stop-color="{C.GOLD}" stop-opacity="0"/></radialGradient>',
        f'<radialGradient id="pool" cx="30%" cy="72%" r="60%"><stop offset="0" stop-color="{C.GOLD}" stop-opacity="0.035"/>'
        f'<stop offset="1" stop-color="{C.GOLD}" stop-opacity="0"/></radialGradient>',
    ]
    body = [f'<rect width="{W}" height="{H}" fill="{C.BG}"/>',
            f'<rect width="{W}" height="{H}" fill="url(#pool)"/>']

    # the light: a wide soft cone and a tighter core, breathing and swaying a little from its source
    sway = (f'<animateTransform attributeName="transform" type="rotate" values="0 {SRC[0]} {SRC[1]};-1.4 {SRC[0]} {SRC[1]};'
            f'0.6 {SRC[0]} {SRC[1]};0 {SRC[0]} {SRC[1]}" keyTimes="0;0.4;0.75;1" dur="21s" repeatCount="indefinite" '
            f'calcMode="spline" keySplines="{C.EASE};{C.EASE};{C.EASE}"/>')
    body.append(
        f'<g opacity="0">{C.fade_in(3.0, 0.3)}<g>{sway}'
        f'<polygon points="{beam_polygon(1.0)}" fill="url(#beam)" filter="url(#soft)">{C.loop("opacity", "1;0.78;1", "9s")}</polygon>'
        f'<polygon points="{beam_polygon(0.42)}" fill="url(#beam)" filter="url(#softer)" opacity="0.8">'
        f'{C.loop("opacity", "0.8;0.55;0.8", "6.5s", "1.3s")}</polygon>'
        f'{dust(days, p)}</g></g>')
    body.append(bokeh())

    # the name, coming into focus once the light has landed
    p.mark(C.SERIF, FIRST.replace("i", "ı") + LAST)
    body.append(
        f'<g filter="url(#focus)" opacity="0">{C.fade_in(2.2, T_LAND - 0.25)}'
        f'<g>{C.rise(10, 2.6, T_LAND - 0.25)}'
        f'<text x="{x0}" y="{y1}" font-family="{C.FAMILY[C.SERIF]}" font-size="{size}" fill="url(#lit)" '
        f'style="font-kerning:none" letter-spacing="-1">{C.esc(FIRST.replace("i", "ı"))}</text>'
        f'<text x="{x0}" y="{y2}" font-family="{C.FAMILY[C.SERIF]}" font-size="{size}" fill="url(#lit)" '
        f'style="font-kerning:none" letter-spacing="-1">{C.esc(LAST)}</text></g></g>')

    # BECOMING's point of light travels down the beam and becomes the dot of the i
    body.append(travel(i_cx, i_cy, size))

    # the film's title rule and subtitle, then the one line
    ry = y2 + 46
    body.append(
        f'<path d="M{x0 + 2} {ry}h120" stroke="{C.GOLD}" stroke-width="1" stroke-dasharray="120" stroke-dashoffset="120">'
        f'{C.once("stroke-dashoffset", 120, 0, 1.4, T_LAND + 1.6)}</path>')
    body.append(f'<g opacity="0">{C.fade_in(1.4, T_LAND + 1.9)}'
                + p.text(x0 + 2, ry + 30, ROLE, 13.5, C.SANS, C.GOLD, weight=500, tracking=0.16) + "</g>")
    body.append(f'<g opacity="0">{C.fade_in(1.6, T_LAND + 2.3)}{C.rise(6, 1.6, T_LAND + 2.3)}'
                + p.text(x0, ry + 72, LINE, 25, C.SERIF, C.IVORY_2) + "</g>")

    cap = f"Every mote in the light is a day I shipped: {active} of the last {stats['n_days']}."
    body.append(f'<g opacity="0">{C.fade_in(2, T_LAND + 3.0)}'
                + p.text(W - 40, H - 30, cap, 13, C.SANS, C.DIM, anchor="end") + "</g>")

    body += [f'<rect width="{W}" height="{H}" fill="url(#vig)"/>',
             f'<rect width="{W}" height="{H}" filter="url(#grain)" opacity="0.9"/>']
    return p.svg("".join(body))


def days_of(d):
    """(days, stats) from generate_signal.parse: the same merged calendar the rest of the profile uses."""
    days = [(date.fromisoformat(dd["date"]), dd["contributionCount"]) for w in d["weeks"] for dd in w["contributionDays"]]
    return days, d


def main():
    try:
        import generate_signal as sig  # sibling script
        days, stats = days_of(sig.parse(sig.fetch(), sig.fetch_public_calendar()))
        if len(days) < 300:
            raise ValueError(f"calendar came back short ({len(days)} days)")
        svg = build(days, stats)
        if "</svg>" not in svg:
            raise ValueError("sanity check failed")
        C.write(OUT_PATH, svg)
        print(f"Wrote {OUT_PATH} ({len(svg):,} bytes)")
    except Exception as e:  # noqa: BLE001 - never fail the job
        print(f"WARNING: opening plate not regenerated, keeping the existing file: {e}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
