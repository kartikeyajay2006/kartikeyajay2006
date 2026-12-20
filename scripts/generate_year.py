#!/usr/bin/env python3
"""The year, as a long-exposure photograph of the night sky.

Point a camera at the pole star, leave the shutter open, and every star draws an arc. Here each arc is one day
of the last twelve months: the oldest day nearest the pole, today on the outside. A day with no contributions
leaves no trail; the more I shipped, the longer and brighter that day's arc. The sky turns slowly, as it does.

Data: the same merged contribution calendar the rest of the profile uses (generate_signal.parse).
"""

import math
import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cinema as C  # noqa: E402

OUT_PATH = os.environ.get("YEAR_PATH", "assets/plates/year.svg")
W, H = 1000, 500
POLE = (640.0, 150.0)


def build(d):
    days = [(date.fromisoformat(x["date"]), x["contributionCount"]) for w in d["weeks"] for x in w["contributionDays"]]
    n = len(days)
    peak = max(c for _, c in days) or 1
    total, active = d["total"], d["active_days"]
    p = C.Plate(W, H, f"The year as star trails: {total:,} contributions on {active} days",
                f"A long-exposure night sky. Each arc around the pole star is one day of the last {n}: oldest at the "
                f"centre, today on the outside, and the more I contributed that day the longer and brighter its arc. "
                f"{total:,} contributions on {active} active days, a longest streak of {d['longest_streak']} days, "
                f"{d['commits']:,} commits.")
    r0, r1 = 26.0, 640.0
    rnd = C.rng(365)
    arcs = []
    for i, (day, c) in enumerate(days):
        if c <= 0:
            continue
        k = math.sqrt(c / peak)
        r = r0 + (r1 - r0) * (i / (n - 1)) ** 0.9
        sweep = math.radians(14 + 150 * k)
        start = rnd.uniform(0, 2 * math.pi)
        a1 = start + sweep
        x0, y0 = POLE[0] + r * math.cos(start), POLE[1] + r * math.sin(start)
        x1, y1 = POLE[0] + r * math.cos(a1), POLE[1] + r * math.sin(a1)
        large = 1 if sweep > math.pi else 0
        length = r * sweep
        col = C.GOLD_HI if k > 0.55 else (C.IVORY if k > 0.25 else "#b9c3cf")
        op = 0.22 + 0.7 * k
        sw = 0.7 + 0.9 * k
        delay = 0.2 + 2.6 * (i / n)
        arcs.append(f'<path d="M{x0:.1f} {y0:.1f}A{r:.1f} {r:.1f} 0 {large} 1 {x1:.1f} {y1:.1f}" stroke="{col}" '
                    f'stroke-width="{sw:.2f}" stroke-opacity="{op:.2f}" fill="none" stroke-linecap="round" '
                    f'stroke-dasharray="{length:.1f} {length + 4:.1f}" stroke-dashoffset="{length:.1f}">'
                    f'{C.once("stroke-dashoffset", f"{length:.1f}", 0, 2.4 + 1.6 * k, delay, "0.25 0.1 0.25 1")}</path>')
    p.defs += [C.grain("yg"), C.vignette("yv", 0.75),
               f'<radialGradient id="sky" cx="{POLE[0] / W:.3f}" cy="{POLE[1] / H:.3f}" r="0.9">'
               f'<stop offset="0" stop-color="#16140f"/><stop offset="1" stop-color="{C.BG}"/></radialGradient>',
               '<linearGradient id="land" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0d0c0a"/>'
               '<stop offset="1" stop-color="#050504"/></linearGradient>',
               f'<linearGradient id="glowline" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{C.GOLD}" stop-opacity="0.22"/>'
               f'<stop offset="1" stop-color="{C.GOLD}" stop-opacity="0"/></linearGradient>',
               f'<radialGradient id="polar"><stop offset="0" stop-color="{C.GOLD_HI}" stop-opacity="0.6"/>'
               f'<stop offset="1" stop-color="{C.GOLD}" stop-opacity="0"/></radialGradient>']

    turn = (f'<animateTransform attributeName="transform" type="rotate" from="0 {POLE[0]} {POLE[1]}" '
            f'to="360 {POLE[0]} {POLE[1]}" dur="600s" repeatCount="indefinite"/>')
    body = [f'<rect width="{W}" height="{H}" fill="url(#sky)"/>',
            f'<g>{turn}{"".join(arcs)}</g>',
            f'<circle cx="{POLE[0]}" cy="{POLE[1]}" r="16" fill="url(#polar)">{C.loop("r", "14;19;14", "5s")}</circle>',
            f'<circle cx="{POLE[0]}" cy="{POLE[1]}" r="1.8" fill="#fff6df"/>']

    # the land: a low ridge with a faint glow along it, so the sky reads as a sky
    rnd2 = C.rng(7)
    pts = []
    x = 0
    while x <= W:
        y = 404 + 16 * math.sin(x / 140) + 9 * math.sin(x / 47 + 1.3) + rnd2.uniform(-2, 2)
        pts.append((x, y))
        x += 10
    ridge = " ".join(f"{x:.0f},{y:.1f}" for x, y in pts)
    body.append(f'<polygon points="0,{H} {ridge} {W},{H}" fill="url(#land)"/>')
    body.append(f'<polyline points="{ridge}" fill="none" stroke="url(#glowline)" stroke-width="10" opacity="0.6"/>')

    # the reading, set on the land
    lab = [p.text(48, 452, f"{total:,}", 46, C.SERIF, C.IVORY),
           p.text(48 + C.width(f"{total:,}", 46, C.SERIF) + 14, 452, "contributions in the last year", 15, C.SANS, C.IVORY_2),
           p.text(48, 478, f"{active} active days  ·  longest streak {d['longest_streak']} days  ·  "
                           f"{d['commits']:,} commits  ·  {d['prs']} pull requests", 13, C.SANS, C.DIM)]
    cap = ["One arc per day, oldest at the pole, today on the outside.",
           "The longer and brighter the arc, the more I shipped that day."]
    for k, line in enumerate(cap):
        lab.append(p.text(W - 44, 456 + k * 19, line, 12.5, C.SANS, C.DIM, anchor="end"))
    body.append(f'<g opacity="0">{C.fade_in(1.6, 1.6)}{"".join(lab)}</g>')
    body += [f'<rect width="{W}" height="{H}" fill="url(#yv)"/>', f'<rect width="{W}" height="{H}" filter="url(#yg)" opacity="0.8"/>']
    return p.svg("".join(body))


def main():
    try:
        import generate_signal as sig
        d = sig.parse(sig.fetch(), sig.fetch_public_calendar())
        svg = build(d)
        if "</svg>" not in svg:
            raise ValueError("sanity check failed")
        C.write(OUT_PATH, svg)
        print(f"Wrote {OUT_PATH} ({len(svg):,} bytes)")
    except Exception as e:  # noqa: BLE001 - never fail the job
        print(f"WARNING: year plate not regenerated, keeping the existing file: {e}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
