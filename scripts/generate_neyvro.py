#!/usr/bin/env python3
"""The live line under the NEYVRO film: assets/plates/neyvro-live.svg.

The NEYVRO section itself is assets/motion/neyvro.avif: the official lightning ring with the real interface
inside it (Home, Discovery, Accounts and Tracker, from the synthetic demo workspace), rendered once with
three.js. A rendered film cannot know whether the site is up, so this strip under it does: it reads the
3-hourly health check of neyvro.ai from data/fleet-history.json.

No clock time on it. The response time changes each run, but the same 3-hourly commit already carries the
project plates' response times, so it adds no commits.

Never-fail contract: exits 0 and leaves the existing file alone if anything goes wrong.
"""

import base64
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cinema as C  # noqa: E402

OUT_PATH = os.environ.get("NEYVRO_PATH", "assets/plates/neyvro-live.svg")
HISTORY_PATH = os.environ.get("HISTORY_PATH", "data/fleet-history.json")
EMBLEM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "media", "neyvro", "ring-64.webp")
ICONS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "icons", "tools.json")
STACK = ["Next.js", "FastAPI", "PostgreSQL", "AWS"]       # Simple Icons has no AWS mark, so it gets a plain one
W, H = 1000, 64


def live_status():
    """The last result of the neyvro.ai check: ('up' | 'slow' | 'down', ms), or (None, None) before the first."""
    try:
        with open(HISTORY_PATH, encoding="utf-8") as f:
            runs = json.load(f).get("runs", [])
        for run in reversed(runs):
            r = run.get("results", {}).get("neyvro")
            if r:
                return r.get("s"), r.get("ms")
    except Exception:  # noqa: BLE001
        pass
    return None, None


def icons():
    try:
        with open(ICONS_PATH, encoding="utf-8") as f:
            return json.load(f)["icons"]
    except (OSError, KeyError, ValueError):
        return {}


def build():
    state, ms = live_status()
    up = state in ("up", "slow")
    if up:
        took = f"{ms / 1000:.1f} s" if ms and ms >= 1000 else f"{ms} ms" if ms else ""
        status, sub, dot = "Live", f"  ·  answered in {took}" if took else "  ·  checked every 3 hours", C.LIVE
    elif state is None:
        status, sub, dot = "Checked every 3 hours", "", C.GOLD
    else:
        status, sub, dot = "Not answering", "  ·  missed the last check", C.DOWN
    p = C.Plate(W, H, "NEYVRO, live at neyvro.ai",
                f"NEYVRO at neyvro.ai. {status}{sub.replace('  ·  ', ': ')}. Built with {', '.join(STACK)}. Opens neyvro.ai.")
    p.defs.append(f'<linearGradient id="nl" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{C.NEYVRO}" stop-opacity="0"/>'
                  f'<stop offset="0.5" stop-color="{C.NEYVRO}" stop-opacity="0.55"/>'
                  f'<stop offset="1" stop-color="{C.NEYVRO}" stop-opacity="0"/></linearGradient>')
    body = [f'<rect width="{W}" height="{H}" fill="{C.BG}"/>',
            f'<rect x="0" y="0" width="{W}" height="1" fill="url(#nl)"/>']
    x = 56
    try:
        with open(EMBLEM, "rb") as f:
            body.append(f'<image href="data:image/webp;base64,{base64.b64encode(f.read()).decode()}" '
                        f'x="{x}" y="17" width="30" height="30"/>')
        x += 42
    except OSError:
        pass
    body.append(p.text(x, 40, "neyvro.ai", 24, C.SERIF, C.IVORY))
    x += C.width("neyvro.ai", 24, C.SERIF) + 26
    body.append(f'<circle cx="{x}" cy="{H / 2:.1f}" r="3.6" fill="{dot}">{C.loop("opacity", "1;0.4;1", "2.4s")}</circle>')
    body.append(p.runs(x + 12, 37, [(status, C.IVORY, C.SANS, 500), (sub, C.DIM)], 13))
    # what it is built with, each with its own mark
    marks = icons()
    tx = 470
    for name in STACK:
        logo = marks.get(name)
        if logo:
            body.append(f'<path transform="translate({tx:.1f} {H / 2 - 7:.1f}) scale({13 / 24:.4f})" d="{logo["path"]}" fill="{C.IVORY_2}"/>')
        else:
            body.append(f'<rect x="{tx + 2:.1f}" y="{H / 2 - 5:.1f}" width="9" height="9" rx="2" fill="none" stroke="{C.IVORY_2}" stroke-width="1.2"/>')
        body.append(p.text(tx + 19, 37, name, 12.5, C.SANS, C.IVORY_2))
        tx += 19 + C.width(name, 12.5, C.SANS) + 18
    body.append(p.text(W - 72, 37, "Open neyvro.ai", 13.5, C.SANS, C.GOLD_HI, weight=500, anchor="end"))
    body.append(C.arrow(W - 64, 36, 8, C.GOLD, 1.2))
    return p.svg("".join(body))


def main():
    try:
        svg = build()
        if "</svg>" not in svg:
            raise ValueError("sanity check failed")
        C.write(OUT_PATH, svg)
        print(f"Wrote {OUT_PATH} ({len(svg):,} bytes)")
    except Exception as e:  # noqa: BLE001 - never fail the job
        print(f"WARNING: NEYVRO live line not regenerated, keeping the existing file: {e}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
