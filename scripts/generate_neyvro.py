#!/usr/bin/env python3
"""The NEYVRO plate: the company I co-founded and run engineering for, shown as it really is.

NEYVRO's own idea is that the market is a storm and NEYVRO is the ring that turns lightning into a reason.
So the plate is the official lightning ring with the real interface inside it, cycling through Home,
Discovery, Accounts and Tracker (screens from the synthetic demo workspace), while gold dust from the rest of
the profile is drawn into the ring. The live line comes from the 3-hourly health check of neyvro.ai.

Never-fail contract: exits 0 and leaves the existing file alone if anything goes wrong.
"""

import base64
import json
import math
import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cinema as C  # noqa: E402

OUT_PATH = os.environ.get("NEYVRO_PATH", "assets/plates/neyvro.svg")
HISTORY_PATH = os.environ.get("HISTORY_PATH", "data/fleet-history.json")
MEDIA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "media", "neyvro")
TZ = timezone(timedelta(hours=5, minutes=30))
W, H = 1000, 600

HEADLINE = ["Somewhere in here", "is your next", "customer."]
ABOUT = ("NEYVRO finds the companies that fit what you sell, shows why each one matters now with a dated "
         "source, finds the people who decide, and re-checks the ones you track every day.")
ROLE = "I co-founded it with Ankit Pandey and lead the engineering."
STACK = "Next.js · FastAPI · PostgreSQL · AWS"
SCREENS = [("home", "Home", "where your next move is"),
           ("discovery", "Discovery", "companies that fit, each with a reason"),
           ("accounts", "Accounts", "the people who decide"),
           ("tracker", "Tracker", "re-checked every day")]
SLOT = 3.6                       # seconds each screen is on
RING = (706.0, 286.0, 290.0)     # centre and radius of the ring image's circle


def data_uri(name, mime):
    with open(os.path.join(MEDIA, name), "rb") as f:
        return f"data:{mime};base64,{base64.b64encode(f.read()).decode()}"


def live_status():
    try:
        with open(HISTORY_PATH, encoding="utf-8") as f:
            runs = json.load(f).get("runs", [])
        for run in reversed(runs):
            r = run.get("results", {}).get("neyvro")
            if r:
                at = datetime.fromisoformat(run["at"].replace("Z", "+00:00")).astimezone(TZ)
                return r.get("s"), at
    except Exception:  # noqa: BLE001
        pass
    return None, None


def storm():
    """Gold dust spiralling in from the edges and vanishing into the ring."""
    cx, cy, rr = RING
    r = C.rng(17)
    out = []
    for i in range(84):
        a0 = math.radians(r.uniform(-150, 150))
        r0 = rr + r.uniform(120, 300)
        turn = r.uniform(0.7, 1.25)
        pts = []
        for k in range(13):
            t = k / 12
            rad = r0 + (rr * 0.98 - r0) * (t ** 1.4)
            ang = a0 + turn * t
            pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang) * 0.92))
        d = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
        dur = r.uniform(6.5, 11)
        begin = -r.uniform(0, dur)
        size = r.uniform(0.6, 1.7)
        col = C.GOLD_HI if r.random() < 0.35 else C.IVORY
        peak = r.uniform(0.35, 0.85)
        out.append(
            f'<circle r="{size:.2f}" fill="{col}" opacity="0">'
            f'<animateMotion path="{d}" dur="{dur:.2f}s" begin="{begin:.2f}s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0;{peak:.2f};{peak:.2f};0" keyTimes="0;0.2;0.86;1" '
            f'dur="{dur:.2f}s" begin="{begin:.2f}s" repeatCount="indefinite"/></circle>')
    return "".join(out)


def build():
    p = C.Plate(W, H, "NEYVRO — co-founder and CTO",
                f"NEYVRO, which I co-founded and lead engineering for as CTO. {' '.join(HEADLINE)} {ABOUT} "
                f"The official lightning ring holds the real interface, cycling through Home, Discovery, Accounts "
                f"and Tracker in the synthetic demo workspace. Live at neyvro.ai.")
    cx, cy, rr = RING
    n = len(SCREENS)
    cycle = SLOT * n

    sw, sh = 508.0, 353.0
    sx, sy = cx - 268.0, cy - sh / 2 - 6   # left edge covers the n of the emblem's own wordmark

    p.defs += [
        C.grain(), C.vignette(strength=0.7),
        f'<clipPath id="scr"><rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" rx="9"/></clipPath>',
        '<filter id="shadow" x="-20%" y="-20%" width="140%" height="160%"><feGaussianBlur stdDeviation="18"/></filter>',
        '<filter id="flash"><feComponentTransfer><feFuncR type="linear" slope="1.9"/><feFuncG type="linear" slope="1.7"/>'
        '<feFuncB type="linear" slope="1.5"/></feComponentTransfer></filter>',
        f'<radialGradient id="glow" cx="{cx / W:.3f}" cy="{cy / H:.3f}" r="0.42">'
        f'<stop offset="0" stop-color="{C.NEYVRO}" stop-opacity="0.16"/><stop offset="1" stop-color="{C.NEYVRO}" stop-opacity="0"/></radialGradient>',
        f'<linearGradient id="rim" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{C.NEYVRO}" stop-opacity="0"/>'
        f'<stop offset="0.5" stop-color="#c9b3ff" stop-opacity="0.75"/><stop offset="1" stop-color="{C.NEYVRO}" stop-opacity="0"/></linearGradient>',
        f'<linearGradient id="fadeL" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{C.BG}"/>'
        f'<stop offset="1" stop-color="{C.BG}" stop-opacity="0"/></linearGradient>',
    ]

    ring = data_uri("ring.webp", "image/webp")
    word = data_uri("wordmark.webp", "image/webp")
    size = rr * 2 / 0.835     # the ring's circle fills ~83% of the emblem image
    ix, iy = cx - size / 2, cy - size / 2

    body = [f'<rect width="{W}" height="{H}" fill="{C.BG}"/>',
            f'<rect width="{W}" height="{H}" fill="url(#glow)"/>']

    # the ring: steady, with lightning flickers on a few irregular beats
    flick = "0.86;0.97;0.84;1;0.9;0.86;0.95;0.86"
    body.append(
        f'<g opacity="0">{C.fade_in(2.2, 0.2)}'
        f'<image href="{ring}" x="{ix:.1f}" y="{iy:.1f}" width="{size:.1f}" height="{size:.1f}">'
        f'<animate attributeName="opacity" values="{flick}" dur="5.3s" repeatCount="indefinite"/></image>'
        f'<image href="{ring}" x="{ix:.1f}" y="{iy:.1f}" width="{size:.1f}" height="{size:.1f}" filter="url(#flash)" opacity="0">'
        f'<animate attributeName="opacity" values="0;0;0.75;0;0.4;0;0;0" keyTimes="0;0.62;0.64;0.67;0.69;0.72;0.9;1" '
        f'dur="7.7s" repeatCount="indefinite"/></image></g>')
    body.append(f'<g opacity="0">{C.fade_in(3, 0.8)}{storm()}</g>')

    # the interface, floating in the ring
    body.append(f'<rect x="{sx + 20}" y="{sy + sh - 30}" width="{sw - 40}" height="60" fill="#000" opacity="0.8" filter="url(#shadow)"/>')
    shots = []
    for k, (key, _, _) in enumerate(SCREENS):
        uri = data_uri(f"{key}.jpg", "image/jpeg")
        a, b = k / n, (k + 1) / n
        fade = 0.6 / cycle
        if k == 0:
            vals, times = "1;1;0;0;1", f"0;{b - fade:.4f};{b:.4f};{1 - fade:.4f};1"
        else:
            vals, times = "0;0;1;1;0;0", f"0;{a - fade:.4f};{a:.4f};{b - fade:.4f};{b:.4f};1"
        shots.append(
            f'<image href="{uri}" x="{sx}" y="{sy}" width="{sw}" height="{sh}" preserveAspectRatio="xMidYMin slice" '
            f'opacity="{1 if k == 0 else 0}"><animate attributeName="opacity" values="{vals}" keyTimes="{times}" '
            f'dur="{cycle}s" repeatCount="indefinite"/></image>')
    body.append(f'<g opacity="0">{C.fade_in(1.6, 1.0)}{C.rise(14, 1.8, 1.0)}'
                f'<g clip-path="url(#scr)"><rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" fill="#0d0c12"/>{"".join(shots)}</g>'
                f'<rect x="{sx + 0.5}" y="{sy + 0.5}" width="{sw - 1}" height="{sh - 1}" rx="9" fill="none" stroke="#3b3550"/>'
                f'<rect x="{sx + 40}" y="{sy}" width="{sw - 80}" height="1.2" fill="url(#rim)"/></g>')

    # caption under the screen: which screen, and a progress line per screen
    cap_y = sy + sh + 34
    caps, bars = [], []
    bw, gap = 54.0, 8.0
    bx0 = sx + 2
    for k, (_, name, line) in enumerate(SCREENS):
        a, b = k / n, (k + 1) / n
        fade = 0.4 / cycle
        if k == 0:
            vals, times = "1;1;0;0;1", f"0;{b - fade:.4f};{b:.4f};{1 - fade:.4f};1"
        else:
            vals, times = "0;0;1;1;0;0", f"0;{max(a - fade, 0):.4f};{a:.4f};{b - fade:.4f};{b:.4f};1"
        caps.append(f'<g opacity="{1 if k == 0 else 0}"><animate attributeName="opacity" values="{vals}" keyTimes="{times}" '
                    f'dur="{cycle}s" repeatCount="indefinite"/>'
                    + p.runs(sx + 2, cap_y + 28, [(name, C.IVORY, C.SANS, 600), ("  " + line, C.IVORY_2)], 14)
                    + "</g>")
        x = bx0 + k * (bw + gap)
        bars.append(f'<rect x="{x:.1f}" y="{cap_y - 1}" width="{bw}" height="2" rx="1" fill="{C.LINE_2}"/>'
                    f'<rect x="{x:.1f}" y="{cap_y - 1}" width="0" height="2" rx="1" fill="{C.GOLD}">'
                    f'<animate attributeName="width" values="0;0;{bw};{bw};0" keyTimes="0;{a:.4f};{b:.4f};{b + 0.0001 if b < 1 else 1:.4f};1" '
                    f'dur="{cycle}s" repeatCount="indefinite"/></rect>')
    body.append(f'<g opacity="0">{C.fade_in(1.4, 1.8)}{"".join(bars)}{"".join(caps)}'
                + p.text(sx + sw - 2, cap_y + 3, "Real interface · synthetic demo workspace", 12, C.SANS, C.DIM, anchor="end")
                + "</g>")

    # the left column: logo, role, the product's own headline, what it does, what I do
    body.append(f'<rect x="0" y="0" width="470" height="{H}" fill="url(#fadeL)" opacity="0.9"/>')
    x0 = 64
    left = [f'<image href="{word}" x="{x0 - 4}" y="62" width="196" height="39.2"/>',
            p.text(x0, 140, "CO-FOUNDER & CTO", 12.5, C.SANS, C.GOLD, weight=500, tracking=0.18)]
    y = 196
    for line in HEADLINE:
        left.append(p.text(x0 - 2, y, line, 43, C.SERIF, C.IVORY))
        y += 45
    y += 14
    for line in C.wrap(ABOUT, 15.5, 352):
        left.append(p.text(x0, y, line, 15.5, C.SANS, C.IVORY_2))
        y += 23
    y += 12
    for line in C.wrap(ROLE, 15.5, 352):
        left.append(p.text(x0, y, line, 15.5, C.SANS, C.IVORY, weight=500))
        y += 23

    # no clock time on this plate: it is the heaviest file, and it should only change when the site does
    state, at = live_status()
    up = state in ("up", "slow")
    dot = C.LIVE if up or state is None else C.DOWN
    status = "Live at neyvro.ai" if up or state is None else "neyvro.ai did not answer the last check"
    when = "  ·  checked every 3 hours" if at else ""
    sy2 = H - 62
    left.append(f'<circle cx="{x0 + 4}" cy="{sy2 - 5}" r="3.6" fill="{dot}">{C.loop("opacity", "1;0.4;1", "2.4s")}</circle>')
    left.append(p.runs(x0 + 16, sy2, [(status, C.IVORY, C.SANS, 500), (when, C.DIM)], 14))
    left.append(p.text(x0, sy2 + 26, STACK, 13, C.SANS, C.FAINT))
    body.append(f'<g opacity="0">{C.fade_in(1.8, 0.4)}{C.rise(8, 1.8, 0.4)}{"".join(left)}</g>')

    body += [f'<rect width="{W}" height="{H}" fill="url(#vig)"/>',
             f'<rect width="{W}" height="{H}" filter="url(#grain)" opacity="0.8"/>']
    return p.svg("".join(body))


def main():
    try:
        svg = build()
        if "</svg>" not in svg:
            raise ValueError("sanity check failed")
        C.write(OUT_PATH, svg)
        print(f"Wrote {OUT_PATH} ({len(svg):,} bytes)")
    except Exception as e:  # noqa: BLE001 - never fail the job
        print(f"WARNING: NEYVRO plate not regenerated, keeping the existing file: {e}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
