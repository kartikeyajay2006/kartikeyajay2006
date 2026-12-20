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
import json
import os
import sys
from datetime import timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cinema as C  # noqa: E402

MEDIA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "media")
WORK_DIR = os.environ.get("WORK_DIR", "assets/plates/work")
ARCHIVE_DIR = os.environ.get("ARCHIVE_DIR", "assets/plates/archive")
TZ = timezone(timedelta(hours=5, minutes=30))

# what each flagship proves: three figures, each from that repository's own README or architecture notes
METRICS = {
    "01-aegis": [("31/31", "attacks held against a live host"), ("1,211", "tests"),
                 ("21", "clause-cited formulas in the registry")],
    "02-jky-terminal": [("3,639", "tests: the window and the Rust core"), ("22", "Rust crates"),
                        ("123", "IPC commands, each pinned by name")],
    "03-jky-radar": [("157", "direction-aware rules"), ("558", "tests"), ("7", "contract formats read")],
    "04-forgesre": [("17", "MCP tools, each one risk-classed"), ("79", "tests"),
                    ("0", "shell, raw-SQL or delete tools")],
    "05-eraseops": [("0", "records left after the rescan"), ("2", "stores: PostgreSQL and MinIO"),
                    ("0", "destructive tools the model can see")],
    "06-evidence-console": [("125+", "tests: 90+ backend, 35+ interface"),
                            ("4", "modalities: speech, video, PDF and OCR"), ("2", "stores: pgvector and Neo4j")],
    "07-chakraview": [("0.7", "confidence: below it, a person decides"),
                      ("3", "layers: orchestration, observability, control"), ("3", "nodes per task: plan, execute, review")],
}
# the 3D stage each flagship is shown on (rendered once from its real screenshot; see assets/media/work/stage)
SHOT = {"01-aegis": "aegis", "02-jky-terminal": "jkyterminal", "03-jky-radar": "jkyradar", "04-forgesre": "forgesre",
        "05-eraseops": "eraseops", "06-evidence-console": "evidence", "07-chakraview": "chakraview"}
STAGE_W, STAGE_H = 700, 440                 # how big the stage picture is drawn
# where the screen's corners fall in the stage picture: screen turned right (plates 1, 3, 5, 7) and mirrored
QUAD = {False: [(173.2, 51.8), (566.7, 33.6), (563.4, 316.4), (175.5, 295.0)],
        True: [(133.3, 33.6), (526.8, 51.8), (524.5, 295.0), (136.6, 316.4)]}
ICONS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "icons", "tools.json")
THUMB = {"JKY-Folder": "jkyfolder", "my-localmcp": "localmcp", "github-ranking": "ghranking", "agent--flow": "agentflow",
         "Multimodel-governance-B2A": "b2a", "RL-model-Negotiation": "dealforge", "GitVeda": "gitveda",
         "AI-Businesses": "merchant", "AI-Video-Editor": "videostudio", "Financial-Health-Score": "finhealth",
         "Cardano-BlockPhantom": "blockphantom", "2nd-Year-MERN-P_S": "shopkart", "codecrafters-shell-java": "jsh",
         "ai-image-classifier": "classifier", "Agentra-Website": "agentra", "blood-group-donor": "bloodconnect",
         "project_ideas--AI-ML-CLUB": "club", "kartikeya-portfolio": "jkyverse"}
_ICONS = None


def icons():
    global _ICONS
    if _ICONS is None:
        with open(ICONS_PATH, encoding="utf-8") as f:
            _ICONS = json.load(f)["icons"]
    return _ICONS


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
def work_plate(proj, idx, st, health, total=7):
    """The work on a dark stage: its real screen, lit from above, standing on black glass; beside it a label
    with three figures that prove it, what it is made of, how big it is and whether it is up."""
    slug = proj["slug"]
    W, H = 1000, 440
    flip = idx % 2 == 1                      # alternate the side the work stands on
    metrics = METRICS[slug]
    p = C.Plate(W, H, f"{proj['name']} — {proj['pitch']}",
                f"{proj['name']}. {proj['pitch']} " + ". ".join(f"{f} {l}" for f, l in metrics) +
                f". Built with {', '.join(proj['stack'])}. Its real screen on a lit stage. Opens the repository.")

    sx = (W - 640) if flip else -60          # the stage picture; its screen faces the label
    quad = [(sx + x, y) for x, y in QUAD[flip]]
    qx0, qx1 = min(x for x, _ in quad), max(x for x, _ in quad)
    lx = 56 if flip else 556
    lw = (qx0 - 44 - lx) if flip else (W - 50 - lx)

    pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in quad)
    p.defs += [
        C.grain(f"g{idx}"), C.vignette(f"v{idx}", 0.66),
        # the stage picture melts into the page at its sides
        f'<linearGradient id="ef{idx}" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
        f'<stop offset="0.14" stop-color="#fff"/><stop offset="0.86" stop-color="#fff"/>'
        f'<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>',
        f'<mask id="em{idx}"><rect x="{sx}" y="0" width="{STAGE_W}" height="{STAGE_H}" fill="url(#ef{idx})"/></mask>',
        f'<clipPath id="q{idx}"><polygon points="{pts}"/></clipPath>',
        # a glint: a soft band of light that crosses the glass now and then
        f'<linearGradient id="gl{idx}" x1="0" y1="0" x2="1" y2="0.35"><stop offset="0.35" stop-color="#fff3d6" stop-opacity="0"/>'
        f'<stop offset="0.5" stop-color="#fff3d6" stop-opacity="0.13"/><stop offset="0.65" stop-color="#fff3d6" stop-opacity="0"/>'
        f'</linearGradient>',
        f'<radialGradient id="hl{idx}" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="{C.GOLD_HI}" stop-opacity="0.16"/>'
        f'<stop offset="1" stop-color="{C.GOLD}" stop-opacity="0"/></radialGradient>',
    ]
    body = [f'<rect width="{W}" height="{H}" fill="{C.BG}"/>']

    # the stage, switching on with a small stutter as the plate loads
    shot = uri("work/stage", SHOT[slug])
    body.append(f'<g mask="url(#em{idx})" opacity="0"><animate attributeName="opacity" values="0;0.5;0.12;0.85;0.7;1" '
                f'keyTimes="0;0.14;0.22;0.38;0.5;1" dur="1.5s" begin="0.2s" fill="freeze"/>'
                f'<image href="{shot}" x="{sx}" y="0" width="{STAGE_W}" height="{STAGE_H}"/></g>')
    # the glint, every nine seconds, only on the glass
    gw = qx1 - qx0
    body.append(f'<g clip-path="url(#q{idx})"><rect x="{qx0 - gw:.1f}" y="0" width="{gw:.1f}" height="{H}" fill="url(#gl{idx})">'
                f'<animateTransform attributeName="transform" type="translate" values="0 0;{gw * 2:.1f} 0;{gw * 2:.1f} 0" '
                f'keyTimes="0;0.2;1" dur="9s" begin="{2.4 + idx * 0.7:.1f}s" repeatCount="indefinite" calcMode="spline" '
                f'keySplines="{C.EASE};0 0 1 1"/></rect></g>')

    # motes drifting in the light above the screen
    r = C.rng(idx * 31 + 7)
    cx = (qx0 + qx1) / 2
    motes = []
    for _ in range(18):
        x = cx + r.uniform(-1, 1) * (gw / 2 + 40)
        y = r.uniform(6, 60)
        dur = r.uniform(9, 20)
        motes.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r.uniform(0.5, 1.4):.2f}" fill="{C.GOLD_HI}" '
                     f'opacity="{r.uniform(0.2, 0.6):.2f}"><animateTransform attributeName="transform" type="translate" '
                     f'values="0 0;{r.uniform(-12, 12):.1f} {r.uniform(-6, 14):.1f};0 0" dur="{dur:.1f}s" '
                     f'repeatCount="indefinite"/></circle>')
    body.append(f'<g opacity="0">{C.fade_in(2, 1.4)}{"".join(motes)}</g>')

    # ── the label
    lab = []
    y = 64
    lab.append(p.runs(lx, y, [(f"{idx + 1:02d}", C.GOLD, C.SERIF), (f"  /  {total:02d}", C.FAINT, C.SERIF)], 16))
    y += 56
    lab.append(p.text(lx - 2, y, proj["name"], C.fit(proj["name"], 50, lw, C.SERIF), C.SERIF, C.IVORY))
    y += 32
    for line in C.wrap(proj["pitch"], 15.5, lw)[:2]:
        lab.append(p.text(lx, y, line, 15.5, C.SANS, C.IVORY_2))
        y += 22.5
    label = f'<g opacity="0">{C.fade_in(0.9, 1.2)}{C.rise(8, 0.9, 1.2)}{"".join(lab)}</g>'

    # the three figures: a hairline, then each number rolls up into its slot
    my = 206
    fig = [f'<rect x="{lx}" y="{my}" width="{lw:.1f}" height="1" fill="{C.LINE_2}"/>',
           f'<rect x="{lx}" y="{my}" width="0" height="1" fill="{C.GOLD}">{C.once("width", 0, lw, 1.1, 1.5)}</rect>']
    colw = lw / 3
    for k, (num, text) in enumerate(metrics):
        x = lx + k * colw
        base = my + 58
        size = C.fit(num, 40, colw - 14, C.SERIF)
        p.defs.append(f'<clipPath id="m{idx}_{k}"><rect x="{x - 4:.1f}" y="{my + 6}" width="{colw:.1f}" height="{base - my + 6}"/></clipPath>')
        begin = 1.7 + k * 0.14
        fig.append(f'<g clip-path="url(#m{idx}_{k})"><g transform="translate(0 50)">'
                   f'<animateTransform attributeName="transform" type="translate" from="0 50" to="0 0" dur="0.8s" '
                   f'begin="{begin:.2f}s" calcMode="spline" keyTimes="0;1" keySplines="{C.OUT}" fill="freeze"/>'
                   + p.text(x, base, num, size, C.SERIF, C.GOLD_HI) + '</g></g>')
        ly = base + 22
        words = []
        for line in C.wrap(text, 12, colw - 16)[:3]:
            words.append(p.text(x, ly, line, 12, C.SANS, C.DIM))
            ly += 16.5
        fig.append(f'<g opacity="0">{C.fade_in(0.8, begin + 0.3)}{"".join(words)}</g>')
        if k:
            fig.append(f'<rect x="{x - 12:.1f}" y="{my + 22}" width="1" height="64" fill="{C.LINE}" opacity="0">'
                       f'{C.fade_in(0.8, 1.7)}</rect>')
    figures = "".join(fig)

    # what it is made of: each tool with its own mark
    tools = []
    ty = 352
    tx = lx
    for name in proj["stack"]:
        logo = icons().get(name)
        if logo:
            tools.append(f'<path transform="translate({tx:.1f} {ty - 11}) scale({13 / 24:.4f})" d="{logo["path"]}" fill="{C.IVORY_2}"/>')
        else:
            tools.append(f'<rect x="{tx + 2:.1f}" y="{ty - 9}" width="9" height="9" rx="2" fill="none" stroke="{C.IVORY_2}" stroke-width="1.2"/>')
        tools.append(p.text(tx + 19, ty, name, 13, C.SANS, C.IVORY_2))
        tx += 19 + C.width(name, 13, C.SANS) + 20

    # the foot of the label: how big, and is it up
    by = 392
    foot = [f'<rect x="{lx}" y="{by - 22}" width="{lw:.1f}" height="1" fill="{C.LINE}"/>']
    size = f"{fmt_bytes(st['bytes'])} of code · {st['commits']:,} commits" if st else ""
    if health and health.get("s") in ("up", "slow"):
        ms = health.get("ms") or 0
        state = [("Live", C.LIVE, C.SANS, 600), (f"  {ms / 1000:.1f} s" if ms >= 1000 else f"  {ms} ms", C.DIM)]
        dot = C.LIVE
    elif health:
        state, dot = [("Demo asleep", C.DIM, C.SANS, 500)], C.FAINT
    else:
        state, dot = [("Open source", C.IVORY, C.SANS, 500)], None
    foot.append(p.text(lx, by, size, 12.5, C.SANS, C.FAINT))
    ex = lx + lw
    tw = sum(C.width(s[0], 12.5, C.SANS, s[3] if len(s) > 3 else 400) for s in state)
    if dot:
        foot.append(f'<circle cx="{ex - tw - 10:.1f}" cy="{by - 4.2:.1f}" r="3.2" fill="{dot}">{C.loop("opacity", "1;0.45;1", "2.4s")}</circle>')
        foot.append(p.runs(ex, by, state, 12.5, anchor="end"))
    else:
        foot.append(p.runs(ex - 14, by, state, 12.5, anchor="end"))
        foot.append(C.arrow(ex - 9, by - 1, 8, C.GOLD, 1.2))
    rest = f'<g opacity="0">{C.fade_in(0.9, 2.3)}{"".join(tools)}{"".join(foot)}</g>'

    body += [label, figures, rest,
             f'<rect width="{W}" height="{H}" fill="url(#v{idx})" pointer-events="none"/>',
             f'<rect width="{W}" height="{H}" filter="url(#g{idx})" opacity="0.6"/>']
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
