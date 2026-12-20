"""The toolkit, set as a type specimen.

Six layers of a system, each a line of type. Every tool found in my public repositories' manifests is set at a
size that grows with the number of repositories that use it, with that count beside it. A spotlight then walks
through the seven flagships: for each, only the tools it really uses stay lit, in gold. Under it, the languages
by bytes of code.

Called by generate_stack.py with its scan; draws only.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cinema as C  # noqa: E402

LAYER_NAME = {"INTERFACE": "Interface", "BACKEND": "Backend", "AGENTS": "Agents", "MODELS": "Models",
              "DATA": "Data", "DELIVERY": "Delivery"}
LANG_TONE = [C.GOLD_HI, C.GOLD, "#a8905f", "#8c7a56", "#6f6350", "#5a524a", "#46413c"]
SLOT0, SLOT = 4.0, 3.4


def draw(layers, langs, data, trace):
    W = 1000
    x_label, x_words, x_end = 48, 212, W - 44
    row_h, top = 62, 70
    n_repos = len(data["repos"])
    n_tools = sum(len(t) for _, _, t in layers)
    manifests = sum(r.get("manifests", 0) for r in data["repos"].values())
    rows = [(LAYER_NAME.get(name, name.title()), sub, tools) for name, sub, tools in layers if tools]
    H = top + len(rows) * row_h + 150
    peak = max(len(r) for _, _, tools in rows for _, r in tools) or 1

    p = C.Plate(W, H, f"The toolkit: {n_tools} tools across {n_repos} public repositories",
                f"Every tool found in the manifests of my {n_repos} public repositories, set as a type specimen in "
                f"six layers, each tool sized by how many repositories use it. "
                + " ".join(f"{name}: " + ", ".join(f"{t} ({len(r)})" for t, r in tools[:8]) + "." for name, sub, tools in rows)
                + " A spotlight lights the tools each flagship uses in turn.")
    p.defs += [C.grain("tg"), C.vignette("tv", 0.6)]

    # timeline: an "all" slot, then one slot per flagship
    flag = [(name, set(t for t in data["repos"].get(repo, {}).get("tools", []))) for name, repo in trace
            if repo in data["repos"]]
    cycle = SLOT0 + SLOT * len(flag)
    bounds = [(0.0, SLOT0 / cycle)] + [((SLOT0 + i * SLOT) / cycle, (SLOT0 + (i + 1) * SLOT) / cycle) for i in range(len(flag))]
    eps = 0.25 / cycle

    def anim(attr, per_slot):
        """Step through one value per slot, with a short cross-fade at each boundary."""
        vals, times = [], []
        for (a, b), v in zip(bounds, per_slot):
            if not times:
                vals.append(v)
                times.append(0.0)
            else:
                vals.append(vals[-1])
                times.append(max(a - eps, times[-1] + 1e-4))
                vals.append(v)
                times.append(a)
        vals.append(per_slot[-1])
        times.append(1 - eps)
        vals.append(per_slot[0])
        times.append(1.0)
        return (f'<animate attributeName="{attr}" values="{";".join(str(v) for v in vals)}" '
                f'keyTimes="{";".join(f"{t:.4f}" for t in times)}" dur="{cycle:.1f}s" begin="2s" repeatCount="indefinite"/>')

    body = [f'<rect width="{W}" height="{H}" fill="{C.BG}"/>']
    for i, (name, sub, tools) in enumerate(rows):
        y = top + i * row_h
        base = y + 30
        body.append(p.text(x_label, base - 2, name, 25, C.SERIF, C.IVORY))
        body.append(p.text(x_label, base + 18, sub, 12, C.SANS, C.DIM))
        if i:
            body.append(f'<path d="M{x_label} {y - 6}H{x_end}" stroke="{C.LINE}" stroke-width="1"/>')
        x = x_words
        shown = 0
        for tool, repos in tools:
            n = len(repos)
            size = 15 + 15 * math.sqrt(n / peak)
            label_w = C.width(tool, size, C.SERIF)
            num = str(n)
            num_w = C.width(num, 11, C.SANS, 600)
            more_w = 64
            if x + label_w + num_w + 6 > x_end - (more_w if shown < len(tools) - 1 else 0):
                break
            core = n >= 5
            col = C.IVORY if core else (C.IVORY_2 if n >= 2 else C.DIM)
            lit = [col] + [C.GOLD_HI if tool in used else col for _, used in flag]
            op = ["1"] + ["1" if tool in used else "0.22" for _, used in flag]
            body.append(f'<g>{anim("opacity", op)}'
                        f'<text x="{x:.1f}" y="{base:.1f}" font-family="{C.FAMILY[C.SERIF]}" font-size="{size:.1f}" '
                        f'fill="{col}">{anim("fill", lit)}{C.esc(tool)}</text>'
                        f'<text x="{x + label_w + 2:.1f}" y="{base - size * 0.42:.1f}" font-family="{C.FAMILY[C.SANS]}" '
                        f'font-size="11" font-weight="600" fill="{C.GOLD}">{num}</text></g>')
            p.mark(C.SERIF, tool)
            p.mark(C.SANS, num)
            x += label_w + num_w + 22
            shown += 1
        if shown < len(tools):
            rest = len(tools) - shown
            body.append(p.text(x, base, f"+{rest} more", 12.5, C.SANS, C.FAINT))

    # the spotlight caption: which flagship is lit
    cy = top + len(rows) * row_h + 22
    body.append(f'<path d="M{x_label} {cy - 22}H{x_end}" stroke="{C.LINE}" stroke-width="1"/>')
    caps = [("Every tool in my public repositories", f"{n_tools} tools · {n_repos} repositories · {manifests} manifests read")]
    caps += [(name, f"lights the {len(used & set(t for _, _, ts in rows for t, _ in ts))} tools on this page it really uses")
             for name, used in flag]
    for k, (title, line) in enumerate(caps):
        a, b = bounds[k]
        if k == 0:
            vals, times = "1;1;0;0;1", f"0;{b - eps:.4f};{b:.4f};{1 - eps:.4f};1"
        else:
            vals, times = "0;0;1;1;0;0", f"0;{a - eps:.4f};{a:.4f};{b - eps:.4f};{b:.4f};1"
        body.append(f'<g opacity="{1 if k == 0 else 0}"><animate attributeName="opacity" values="{vals}" keyTimes="{times}" '
                    f'dur="{cycle:.1f}s" begin="2s" repeatCount="indefinite"/>'
                    + p.runs(x_label, cy + 12, [(title, C.GOLD_HI if k else C.IVORY, C.SERIF), ("   " + line, C.DIM, C.SANS)], 21)
                    + "</g>")

    # the foundation: languages by bytes
    fy = cy + 52
    total = sum(b for _, b in langs) or 1
    top_langs = langs[:6]
    rest = total - sum(b for _, b in top_langs)
    parts = [(n, b) for n, b in top_langs] + ([("Other", rest)] if rest > 0 else [])
    body.append(p.text(x_label, fy + 4, "Languages", 13, C.SANS, C.GOLD, weight=500))
    x = x_words
    span = x_end - x_words
    labels = []
    for k, (name, b) in enumerate(parts):
        w = span * b / total
        body.append(f'<rect x="{x:.1f}" y="{fy - 6}" width="{max(w - 2, 1):.1f}" height="6" fill="{LANG_TONE[min(k, len(LANG_TONE) - 1)]}" '
                    f'opacity="0"><animate attributeName="opacity" from="0" to="1" dur="0.8s" begin="{0.6 + k * 0.12:.2f}s" fill="freeze"/></rect>')
        pct = 100 * b / total
        if w > 58:
            labels.append(p.runs(x, fy + 22, [(name, C.IVORY_2, C.SANS), (f" {pct:.0f}%", C.DIM, C.SANS)], 12))
        x += w
    body += labels
    body += [f'<rect width="{W}" height="{H}" fill="url(#tv)"/>', f'<rect width="{W}" height="{H}" filter="url(#tg)" opacity="0.7"/>']
    return p.svg("".join(body)), (n_repos, n_tools, manifests)
