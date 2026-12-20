#!/usr/bin/env python3
"""The live line under the NEYVRO film: assets/plates/neyvro-live.svg.

The NEYVRO section itself is assets/motion/neyvro.avif: the official lightning ring with the real interface
inside it (Home, Discovery, Accounts and Tracker, from the synthetic demo workspace), rendered once with
three.js. A rendered film cannot know whether the site is up, so this strip under it does: it reads the
3-hourly health check of neyvro.ai from data/fleet-history.json.

No clock time on it, on purpose: the file should only change when the site's state does, not every run.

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
W, H = 1000, 64


def live_status():
    """The last result of the neyvro.ai check: 'up', 'slow', 'down', or None before the first one."""
    try:
        with open(HISTORY_PATH, encoding="utf-8") as f:
            runs = json.load(f).get("runs", [])
        for run in reversed(runs):
            r = run.get("results", {}).get("neyvro")
            if r:
                return r.get("s")
    except Exception:  # noqa: BLE001
        pass
    return None


def build():
    state = live_status()
    up = state in ("up", "slow")
    if up:
        status, sub, dot = "Live", "  ·  neyvro.ai answered the last health check; it runs every 3 hours", C.LIVE
    elif state is None:
        status, sub, dot = "Health-checked every 3 hours", "  ·  by this profile's own workflow", C.GOLD
    else:
        status, sub, dot = "Not answering", "  ·  neyvro.ai missed the last 3-hourly health check", C.DOWN
    p = C.Plate(W, H, "NEYVRO, live at neyvro.ai",
                f"NEYVRO at neyvro.ai. {status}{sub.replace('  ·  ', ': ')}. Opens neyvro.ai.")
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
