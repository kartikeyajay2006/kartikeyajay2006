#!/usr/bin/env python3
"""The six channel buttons at the foot of the README (assets/plates/channels/).

The section above them is assets/motion/contact.avif, a dive past a black hole lit the colour of film,
rendered once with three.js (see the README's colophon); nothing here draws it.

An SVG shown through <img> cannot hold a working link, so every button is its own image wrapped in a real
<a href> in the README. A point of light runs once round each button's edge in turn, so it seems to pass
from one door to the next. The NEYVRO button carries the official emblem.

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
        buttons = {kind: build_button(i, kind, name, sub) for i, (kind, name, sub) in enumerate(CHANNELS)}
        if any("</svg>" not in s for s in buttons.values()):
            raise ValueError("sanity check failed")
    except Exception as e:  # noqa: BLE001 - never fail
        print(f"WARNING: buttons not regenerated, keeping the existing files: {e}", file=sys.stderr)
        return 0
    try:
        for kind, svg in buttons.items():
            path = os.path.join(CHANNEL_DIR, f"{kind}.svg")
            C.write(path, svg)
            print(f"Wrote {path} ({len(svg):,} bytes)")
    except OSError as e:
        print(f"WARNING: could not write the contact files: {e}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
