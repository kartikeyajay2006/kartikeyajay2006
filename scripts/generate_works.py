#!/usr/bin/env python3
"""Selected Work and the Archive, drawn as an exhibition.

Selected Work: each flagship is hung like a piece in a dark gallery. Its real screenshot (from the live site or
its own README) sits under a spotlight that switches on as the plate loads, and beside it is a wall label:
name, what it is, the one proof figure from its own README, what it is made of, its size, and whether its live
demo answered the last health check.

The Archive: the eighteen other projects as a contact sheet, a print each, three to a row.

Called by generate_select.py, which owns the health checks, the history and the repository stats. Nothing
here touches the network.
"""

import base64
import os
import sys
from datetime import timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cinema as C  # noqa: E402

MEDIA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "media")
WORK_DIR = os.environ.get("WORK_DIR", "assets/plates/work")
ARCHIVE_DIR = os.environ.get("ARCHIVE_DIR", "assets/plates/archive")
TZ = timezone(timedelta(hours=5, minutes=30))

# what each flagship proves, split into the figure and the sentence under it (all from the repos' READMEs)
PROOF = {
    "01-aegis": ("31/31", "attacks held against a live host, with 1,211 tests behind them"),
    "02-jky-terminal": ("3,639", "tests: 2,324 for the window, 1,315 for the Rust core"),
    "03-jky-radar": ("157", "direction-aware rules, checked by 558 tests"),
    "04-forgesre": ("17", "MCP tools, each one risk-classed; 79 tests"),
    "05-eraseops": ("0", "records left: a rescan must find none before erasure is certified"),
    "06-evidence-console": ("125+", "tests; every answer cites the second or page it came from"),
    "07-chakraview": ("0.7", "confidence: anything below it waits for a person"),
}
SHOT = {"01-aegis": "aegis", "02-jky-terminal": "jkyterminal", "03-jky-radar": "jkyradar", "04-forgesre": "forgesre",
        "05-eraseops": "eraseops", "06-evidence-console": "evidence", "07-chakraview": "chakraview"}
FOCUS = {"eraseops": "xMidYMid"}     # where to crop a picture that doesn't fit the frame
THUMB = {"JKY-Folder": "jkyfolder", "my-localmcp": "localmcp", "github-ranking": "ghranking", "agent--flow": "agentflow",
         "Multimodel-governance-B2A": "b2a", "RL-model-Negotiation": "dealforge", "GitVeda": "gitveda",
         "AI-Businesses": "merchant", "AI-Video-Editor": "videostudio", "Financial-Health-Score": "finhealth",
         "Cardano-BlockPhantom": "blockphantom", "2nd-Year-MERN-P_S": "shopkart", "codecrafters-shell-java": "jsh",
         "ai-image-classifier": "classifier", "Agentra-Website": "agentra", "blood-group-donor": "bloodconnect",
         "project_ideas--AI-ML-CLUB": "club", "kartikeya-portfolio": "jkyverse"}


def uri(folder, key):
    with open(os.path.join(MEDIA, folder, f"{key}.jpg"), "rb") as f:
        return "data:image/jpeg;base64," + base64.b64encode(f.read()).decode()


def latest(runs, fleet_id):
    if not fleet_id:
        return None
    for run in reversed(runs):
        r = run.get("results", {}).get(fleet_id)
        if r:
            return r
    return None


def fmt_bytes(b):
    return f"{b / 1_000_000:.1f} MB" if b >= 1_000_000 else f"{max(b, 1000) / 1000:.0f} KB"


def lang_line(st):
    langs = [l[0] for l in (st or {}).get("langs", [])[:2]]
    return " · ".join(langs)


# ── a flagship plate ───────────────────────────────────────────────────────────────────────────────────────
def work_plate(proj, idx, st, health):
    slug = proj["slug"]
    big = idx == 0
    W, H = 1000, (460 if big else 400)
    flip = idx % 2 == 1                      # alternate the side the work hangs on
    fig, fig_line = PROOF[slug]
    p = C.Plate(W, H, f"{proj['name']} — {proj['pitch']}",
                f"{proj['name']}. {proj['pitch']} {fig} {fig_line}. Built with {', '.join(proj['stack'])}. "
                f"A screenshot of the real product under a gallery spotlight. Opens the repository.")

    iw, ih = (600, 384) if big else (560, 350)
    ix = (W - 44 - iw) if flip else 44
    iy = (H - ih) / 2 + 6
    lx = 56 if flip else ix + iw + 52
    lw = (ix - 52 - lx) if flip else (W - 48 - lx)

    beam_top = ix + iw / 2
    p.defs += [
        C.grain(f"g{idx}"), C.vignette(f"v{idx}", 0.72),
        f'<filter id="sb{idx}" x="-40%" y="-10%" width="180%" height="130%"><feGaussianBlur stdDeviation="20"/></filter>',
        f'<filter id="sh{idx}" x="-20%" y="-20%" width="140%" height="160%"><feGaussianBlur stdDeviation="16"/></filter>',
        f'<linearGradient id="spot{idx}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{C.GOLD_HI}" stop-opacity="0.30"/>'
        f'<stop offset="0.55" stop-color="{C.GOLD}" stop-opacity="0.07"/><stop offset="1" stop-color="{C.GOLD}" stop-opacity="0"/></linearGradient>',
        f'<radialGradient id="pool{idx}" cx="0.5" cy="0" r="0.9"><stop offset="0" stop-color="#fff3d6" stop-opacity="0.16"/>'
        f'<stop offset="1" stop-color="#fff3d6" stop-opacity="0"/></radialGradient>',
        f'<clipPath id="c{idx}"><rect x="{ix}" y="{iy:.1f}" width="{iw}" height="{ih}" rx="6"/></clipPath>',
    ]
    body = [f'<rect width="{W}" height="{H}" fill="{C.BG}"/>']

    # the spotlight, switching on with a small stutter as the plate loads, then breathing
    cone = (f'<polygon points="{beam_top - 40:.0f},-20 {beam_top + 40:.0f},-20 {ix + iw + 70:.0f},{H} {ix - 70:.0f},{H}" '
            f'fill="url(#spot{idx})" filter="url(#sb{idx})"/>')
    body.append(f'<g opacity="0"><animate attributeName="opacity" values="0;0.55;0.1;0.9;0.75;1" '
                f'keyTimes="0;0.12;0.2;0.34;0.45;1" dur="1.6s" begin="0.3s" fill="freeze"/>'
                f'<g>{C.loop("opacity", "1;0.82;1", "8s", "2s")}{cone}</g></g>')

    # motes in the light
    r = C.rng(idx * 31 + 7)
    motes = []
    for _ in range(26):
        t = r.random()
        y = 10 + t * (H - 30)
        half = 40 + (iw / 2 + 30) * t
        x = beam_top + (r.random() * 2 - 1) * half
        if ix < x < ix + iw and iy < y < iy + ih:
            continue
        rad = r.uniform(0.5, 1.5)
        dur = r.uniform(9, 20)
        motes.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rad:.2f}" fill="{C.GOLD_HI}" opacity="{r.uniform(0.25, 0.7):.2f}">'
                     f'<animateTransform attributeName="transform" type="translate" values="0 0;{r.uniform(-12, 12):.1f} '
                     f'{r.uniform(-14, 6):.1f};0 0" dur="{dur:.1f}s" repeatCount="indefinite"/></circle>')
    body.append(f'<g opacity="0">{C.fade_in(2, 1.2)}{"".join(motes)}</g>')

    # the work itself: a soft shadow, the real screenshot, the light pooling on its top edge
    shot = SHOT[slug]
    body.append(f'<rect x="{ix + 24}" y="{iy + ih - 20:.1f}" width="{iw - 48}" height="40" fill="#000" opacity="0.85" filter="url(#sh{idx})"/>')
    body.append(f'<g clip-path="url(#c{idx})"><rect x="{ix}" y="{iy:.1f}" width="{iw}" height="{ih}" fill="#111"/>'
                f'<image href="{uri("work", shot)}" x="{ix}" y="{iy:.1f}" width="{iw}" height="{ih}" '
                f'preserveAspectRatio="{FOCUS.get(shot, "xMidYMin")} slice"/>'
                f'<rect x="{ix}" y="{iy:.1f}" width="{iw}" height="{ih}" fill="url(#pool{idx})"/>'
                f'<rect x="{ix}" y="{iy:.1f}" width="{iw}" height="{ih}" fill="#000" opacity="0.5">'
                f'{C.once("opacity", 0.5, 0.0, 1.4, 0.5)}</rect></g>'
                f'<rect x="{ix + 0.5}" y="{iy + 0.5:.1f}" width="{iw - 1}" height="{ih - 1}" rx="6" fill="none" stroke="{C.LINE_2}"/>')

    # the wall label
    y = iy + (36 if big else 30)
    lab = [p.text(lx, y, f"{idx + 1:02d}", 16, C.SERIF, C.GOLD)]
    y += 50 if big else 44
    tsize = C.fit(proj["name"], 52 if big else 44, lw, C.SERIF)
    lab.append(p.text(lx - 2, y, proj["name"], tsize, C.SERIF, C.IVORY))
    y += 30
    for line in C.wrap(proj["pitch"], 15.5, lw):
        lab.append(p.text(lx, y, line, 15.5, C.SANS, C.IVORY_2))
        y += 22.5
    y += 26
    fsize = 64 if big else 56
    lab.append(p.text(lx - 2, y + fsize * 0.72, fig, fsize, C.SERIF, C.GOLD_HI))
    y += fsize * 0.72 + 24
    for line in C.wrap(fig_line, 13.5, lw):
        lab.append(p.text(lx, y, line, 13.5, C.SANS, C.DIM))
        y += 19.5

    # bottom of the label: what it is made of, how big, and is it up
    by = iy + ih - 8
    made = ", ".join(proj["stack"])
    lab.append(p.text(lx, by - 26, made, 13, C.SANS, C.IVORY_2))
    size = f"{fmt_bytes(st['bytes'])} of code · {st['commits']:,} commits" if st else ""
    if health and health.get("s") in ("up", "slow"):
        ms = health.get("ms") or 0
        state = [("Live", C.LIVE, C.SANS, 600), (f"  {ms / 1000:.1f} s" if ms >= 1000 else f"  {ms} ms", C.DIM)]
        dot = C.LIVE
    elif health:
        state, dot = [("Demo asleep", C.DIM, C.SANS, 500)], C.FAINT
    else:
        state, dot = [("Open source", C.IVORY, C.SANS, 500)], None
    lab.append(p.text(lx, by, size, 12.5, C.SANS, C.FAINT))
    sx = lx + lw
    tw = sum(C.width(s[0], 12.5, C.SANS, s[3] if len(s) > 3 else 400) for s in state)
    if dot:
        lab.append(f'<circle cx="{sx - tw - 10:.1f}" cy="{by - 4.2:.1f}" r="3.2" fill="{dot}">{C.loop("opacity", "1;0.45;1", "2.4s")}</circle>')
        lab.append(p.runs(sx, by, state, 12.5, anchor="end"))
    else:
        lab.append(p.runs(sx - 14, by, state, 12.5, anchor="end"))
        lab.append(C.arrow(sx - 9, by - 1, 8, C.GOLD, 1.2))
    body.append(f'<g opacity="0">{C.fade_in(1.4, 0.9)}{C.rise(8, 1.4, 0.9)}{"".join(lab)}</g>')

    body += [f'<rect width="{W}" height="{H}" fill="url(#v{idx})"/>',
             f'<rect width="{W}" height="{H}" filter="url(#g{idx})" opacity="0.7"/>']
    return p.svg("".join(body))


# ── an archive print ───────────────────────────────────────────────────────────────────────────────────────
def archive_tile(proj, i, health):
    W, H = 330, 272
    p = C.Plate(W, H, f"{proj['name']} — {proj['pitch']}",
                f"{proj['name']}. {proj['pitch']} Built with {', '.join(proj['stack'])}. Opens the repository.")
    iw, ih = W, 184
    p.defs += [f'<clipPath id="a{i}"><rect width="{iw}" height="{ih}"/></clipPath>',
               f'<linearGradient id="af{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0.6" stop-color="{C.BG}" stop-opacity="0"/>'
               f'<stop offset="1" stop-color="{C.BG}" stop-opacity="0.9"/></linearGradient>']
    body = [f'<rect width="{W}" height="{H}" fill="{C.BG}"/>',
            f'<g clip-path="url(#a{i})"><image href="{uri("archive", THUMB[proj["repo"]])}" width="{iw}" height="{ih}" '
            f'preserveAspectRatio="xMidYMin slice"/><rect width="{iw}" height="{ih}" fill="url(#af{i})"/></g>']
    if health and health.get("s") in ("up", "slow"):
        body.append(f'<rect x="{W - 62}" y="10" width="52" height="20" rx="3" fill="{C.BG}" opacity="0.82"/>'
                    f'<circle cx="{W - 51}" cy="20" r="3" fill="{C.LIVE}">{C.loop("opacity", "1;0.45;1", "2.4s")}</circle>'
                    + p.text(W - 15, 24.5, "Live", 11.5, C.SANS, C.IVORY, weight=500, anchor="end"))
    name = proj.get("title") or proj["name"]
    body.append(p.text(14, ih + 30, name, C.fit(name, 23, W - 40, C.SERIF), C.SERIF, C.IVORY))
    body.append(C.arrow(W - 22, ih + 25, 8, C.GOLD, 1.2))
    lines = C.wrap(proj["pitch"], 13, W - 28)[:2]
    for k, line in enumerate(lines):
        body.append(p.text(14, ih + 52 + k * 18, line, 13, C.SANS, C.IVORY_2 if k == 0 else C.IVORY_2))
    return p.svg("".join(body))


def build_all(runs, stats, roster, rack):
    work = {}
    for idx, proj in enumerate(roster):
        work[f"{proj['slug']}.svg"] = work_plate(proj, idx, stats.get(proj["repo"]), latest(runs, proj.get("fleet")))
    archive = {}
    for i, proj in enumerate(rack):
        archive[f"{i + 1:02d}-{THUMB[proj['repo']]}.svg"] = archive_tile(proj, i, latest(runs, proj.get("fleet")))
    return {WORK_DIR: work, ARCHIVE_DIR: archive}


if __name__ == "__main__":
    # preview from the committed history and stats, without running checks
    import json
    import generate_select as S
    with open(S.HISTORY_PATH, encoding="utf-8") as f:
        runs = json.load(f).get("runs", [])
    with open(S.STATS_PATH, encoding="utf-8") as f:
        stats = json.load(f)
    out = build_all(runs, stats, S.ROSTER, S.RACK)
    for folder, files in out.items():
        for name, svg in files.items():
            C.write(os.path.join(folder, name), svg)
    print("preview written:", {k: len(v) for k, v in out.items()})
