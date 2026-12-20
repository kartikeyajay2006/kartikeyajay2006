"""The toolkit: every tool in my public code, as a wall of real logos.

Six layers of a system, a row each. Every tool found in my public repositories' manifests gets a tile: its own
logo (Simple Icons, CC0), its name, how many repositories use it, and a bar for that share. A line of light reads
the wall from left to right as the plate loads, then the seven flagships take turns: for each, only the tools it
really uses stay lit, in gold, and the caption says how many. Under the wall, the languages by bytes of code.

Called by generate_stack.py with its scan; draws only.
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cinema as C  # noqa: E402

ICONS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "icons", "tools.json")
LAYER_NAME = {"INTERFACE": "Interface", "BACKEND": "Backend", "AGENTS": "Agents", "MODELS": "Models",
              "DATA": "Data", "DELIVERY": "Delivery"}
LANG_TONE = [C.GOLD_HI, C.GOLD, "#a8905f", "#8c7a56", "#6f6350", "#5a524a", "#46413c"]
SLOT0, SLOT = 4.0, 3.2
LIT_BG = "#221b11"


def icons():
    try:
        with open(ICONS_PATH, encoding="utf-8") as f:
            return json.load(f).get("icons", {})
    except (OSError, ValueError):
        return {}


def monogram(name):
    parts = [w for w in name.split() if w]
    if len(parts) > 1:
        return (parts[0][0] + parts[1][0]).upper()
    return name[:2].title()


def draw(layers, langs, data, trace):
    W = 1000
    x_label, x_tiles, x_end = 48, 212, W - 48
    TW, TH, GAP, PER = 75, 78, 8, 9
    logos = icons()
    n_repos = len(data["repos"])
    n_tools = sum(len(t) for _, _, t in layers)
    manifests = sum(r.get("manifests", 0) for r in data["repos"].values())
    rows = [(LAYER_NAME.get(name, name.title()), sub, tools) for name, sub, tools in layers if tools]
    peak = max(len(r) for _, _, tools in rows for _, r in tools) or 1

    # geometry first, so the plate knows its height
    top = 176
    placed, y = [], top
    for name, sub, tools in rows:
        lines = (len(tools) + PER - 1) // PER
        placed.append((name, sub, tools, y))
        y += lines * (TH + GAP) - GAP + 28
    grid_end = y - 28
    H = grid_end + 118

    flag = [(name, set(data["repos"].get(repo, {}).get("tools", []))) for name, repo in trace if repo in data["repos"]]
    on_wall = set(t for _, _, ts in rows for t, _ in ts)
    p = C.Plate(W, H, f"The toolkit: {n_tools} tools across {n_repos} public repositories",
                f"A wall of real logos: every tool found in the manifests of my {n_repos} public repositories, in six "
                f"layers, each with the number of repositories that use it. "
                + " ".join(f"{name}: " + ", ".join(f"{t} ({len(r)})" for t, r in tools) + "." for name, sub, tools in rows)
                + " Then each flagship lights only the tools it uses: "
                + "; ".join(f"{name}, {len(used & on_wall)}" for name, used in flag) + ".")
    p.defs += [C.grain("tg"), C.vignette("tv", 0.55),
               f'<linearGradient id="scan" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{C.GOLD}" stop-opacity="0"/>'
               f'<stop offset="0.8" stop-color="{C.GOLD_HI}" stop-opacity="0.22"/><stop offset="1" stop-color="#fff3d6" stop-opacity="0.9"/></linearGradient>',
               f'<linearGradient id="tl" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{C.GOLD}" stop-opacity="0.22"/>'
               f'<stop offset="1" stop-color="{C.GOLD}" stop-opacity="0"/></linearGradient>']

    # the flagship cycle: an "everything" slot, then one per flagship
    cycle = SLOT0 + SLOT * len(flag)
    bounds = [(0.0, SLOT0 / cycle)] + [((SLOT0 + i * SLOT) / cycle, (SLOT0 + (i + 1) * SLOT) / cycle) for i in range(len(flag))]
    eps = 0.3 / cycle
    begin = "3.2s"

    def anim(attr, per_slot):
        vals, times = [], []
        for (a, _b), v in zip(bounds, per_slot):
            if not times:
                vals.append(v)
                times.append(0.0)
            else:
                vals.append(vals[-1])
                times.append(max(a - eps, times[-1] + 1e-4))
                vals.append(v)
                times.append(a)
        vals += [per_slot[-1], per_slot[0]]
        times += [1 - eps, 1.0]
        return (f'<animate attributeName="{attr}" values="{";".join(str(v) for v in vals)}" '
                f'keyTimes="{";".join(f"{t:.4f}" for t in times)}" dur="{cycle:.1f}s" begin="{begin}" repeatCount="indefinite"/>')

    body = [f'<rect width="{W}" height="{H}" fill="{C.BG}"/>']

    # ── the headline: how many tools, read from how much ────────────────────────────────────────────────────
    big = str(n_tools)
    bw = C.width(big, 104, C.SERIF)
    body.append(f'<g opacity="0">{C.fade_in(1.0, 0.1)}{C.rise(10, 1.0, 0.1)}'
                + p.text(x_label - 4, 120, big, 104, C.SERIF, C.GOLD_HI)
                + p.text(x_label + bw + 18, 84, "tools in my public code", 31, C.SERIF, C.IVORY)
                + p.text(x_label + bw + 20, 113, f"read from {manifests} manifests across {n_repos} public repositories", 14.5, C.SANS, C.DIM)
                + "</g>")
    # the caption on the right: what is lit now
    caps = [("Every tool", "the number is how many repositories use it")]
    caps += [(name, f"uses {len(used & on_wall)} of these {n_tools}") for name, used in flag]
    for k, (title, line) in enumerate(caps):
        a, b = bounds[k]
        if k == 0:
            vals, times = "1;1;0;0;1", f"0;{b - eps:.4f};{b:.4f};{1 - eps:.4f};1"
        else:
            vals, times = "0;0;1;1;0;0", f"0;{a - eps:.4f};{a:.4f};{b - eps:.4f};{b:.4f};1"
        body.append(f'<g opacity="{1 if k == 0 else 0}"><animate attributeName="opacity" values="{vals}" keyTimes="{times}" '
                    f'dur="{cycle:.1f}s" begin="{begin}" repeatCount="indefinite"/>'
                    + p.text(x_end, 84, title, 30, C.SERIF, C.GOLD_HI if k else C.IVORY, anchor="end")
                    + p.text(x_end, 113, line, 14.5, C.SANS, C.IVORY_2 if k else C.DIM, anchor="end")
                    + "</g>")
    body.append(f'<path d="M{x_label} 146H{x_end}" stroke="{C.LINE}" stroke-width="1"/>')

    # ── the wall ─────────────────────────────────────────────────────────────────────────────────────────
    scan_t0, scan_dur = 0.5, 2.2
    for r_i, (name, sub, tools, y0) in enumerate(placed):
        body.append(f'<g opacity="0">{C.fade_in(0.8, 0.3 + r_i * 0.08)}'
                    + p.text(x_label, y0 + 30, name, 24, C.SERIF, C.IVORY)
                    + p.text(x_label, y0 + 51, sub, 12, C.SANS, C.DIM) + "</g>")
        for i, (tool, repos) in enumerate(tools):
            n = len(repos)
            col, line = i % PER, i // PER
            x = x_tiles + col * (TW + GAP)
            y = y0 + line * (TH + GAP)
            lit_seq = [True] + [tool in used for _, used in flag]
            appear = scan_t0 + scan_dur * (x - x_tiles) / (x_end - x_tiles) + 0.05
            tile = [f'<rect x="{x}" y="{y}" width="{TW}" height="{TH}" rx="3" fill="{C.BG_2}">'
                    f'{anim("fill", [C.BG_2] + [LIT_BG if u else C.BG_2 for u in lit_seq[1:]])}</rect>',
                    f'<rect x="{x}" y="{y}" width="{TW}" height="{TH * 0.55:.0f}" rx="3" fill="url(#tl)" opacity="0">'
                    f'{anim("opacity", [0] + [1 if u else 0 for u in lit_seq[1:]])}</rect>']
            cx = x + TW / 2
            fill_seq = [C.IVORY] + [C.GOLD_HI if u else C.IVORY for u in lit_seq[1:]]
            logo = logos.get(tool)
            if logo:
                s = 26 / 24
                tile.append(f'<path transform="translate({cx - 13:.1f} {y + 13}) scale({s:.4f})" d="{logo["path"]}" '
                            f'fill="{C.IVORY}" opacity="0.94">{anim("fill", fill_seq)}</path>')
            else:
                mono = monogram(tool)
                tile.append(p.text(cx, y + 38, mono, 25, C.SERIF, C.IVORY, anchor="middle",
                                   inner=anim("fill", fill_seq)))
            size = C.fit(tool, 11, TW - 8, C.SANS)
            tile.append(p.text(cx, y + 58, tool, size, C.SANS, C.IVORY_2, anchor="middle"))
            tile.append(p.text(x + TW - 7, y + 17, str(n), 14, C.SERIF, C.GOLD, anchor="end"))
            bw_ = max(3.0, (TW - 20) * n / peak)
            tile.append(f'<rect x="{x + 10}" y="{y + TH - 10}" width="{TW - 20}" height="2" fill="{C.LINE}"/>'
                        f'<rect x="{x + 10}" y="{y + TH - 10}" width="0" height="2" fill="{C.GOLD_LO}">'
                        f'{C.once("width", 0, f"{bw_:.1f}", 1.2, appear + 0.2)}'
                        f'{anim("fill", [C.GOLD_LO] + [C.GOLD_HI if u else C.GOLD_LO for u in lit_seq[1:]])}</rect>')
            body.append(f'<g opacity="0">{C.fade_in(0.5, appear)}{C.rise(8, 0.6, appear)}'
                        f'<g>{anim("opacity", [1] + [1 if u else 0.22 for u in lit_seq[1:]])}{"".join(tile)}</g></g>')

    # the line of light that reads the wall as the plate loads
    body.append(f'<rect x="{x_tiles - 90}" y="{top - 14}" width="90" height="{grid_end - top + 28}" fill="url(#scan)" opacity="0">'
                f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;0.08;0.9;1" dur="{scan_dur + 0.3:.1f}s" begin="{scan_t0}s" fill="freeze"/>'
                f'<animateTransform attributeName="transform" type="translate" from="0 0" to="{x_end - x_tiles + 90} 0" '
                f'dur="{scan_dur + 0.3:.1f}s" begin="{scan_t0}s" fill="freeze"/></rect>')

    # ── the foundation: languages by bytes ──────────────────────────────────────────────────────────────
    fy = grid_end + 52
    body.append(f'<path d="M{x_label} {grid_end + 22}H{x_end}" stroke="{C.LINE}" stroke-width="1"/>')
    total = sum(b for _, b in langs) or 1
    top_langs = langs[:6]
    rest = total - sum(b for _, b in top_langs)
    parts = [(n_, b) for n_, b in top_langs] + ([("Other", rest)] if rest > 0 else [])
    body.append(p.text(x_label, fy + 4, "Languages", 24, C.SERIF, C.IVORY))
    body.append(p.text(x_label, fy + 25, "by bytes of code", 12, C.SANS, C.DIM))
    x = x_tiles
    span = x_end - x_tiles
    labels = []
    for k, (lname, b) in enumerate(parts):
        w = span * b / total
        body.append(f'<rect x="{x:.1f}" y="{fy - 8}" width="{max(w - 2, 1):.1f}" height="8" fill="{LANG_TONE[min(k, len(LANG_TONE) - 1)]}" '
                    f'opacity="0"><animate attributeName="opacity" from="0" to="1" dur="0.8s" begin="{2.4 + k * 0.12:.2f}s" fill="freeze"/></rect>')
        pct = 100 * b / total
        if w > 62:
            logo = logos.get(lname)
            lx = x
            if logo:
                labels.append(f'<path transform="translate({x:.1f} {fy + 9}) scale({13 / 24:.4f})" d="{logo["path"]}" fill="{C.IVORY_2}"/>')
                lx = x + 18
            labels.append(p.runs(lx, fy + 20, [(lname, C.IVORY_2, C.SANS), (f" {pct:.0f}%", C.DIM, C.SANS)], 12.5))
        x += w
    body += labels
    body += [f'<rect width="{W}" height="{H}" fill="url(#tv)"/>', f'<rect width="{W}" height="{H}" filter="url(#tg)" opacity="0.6"/>']
    return p.svg("".join(body)), (n_repos, n_tools, manifests)
