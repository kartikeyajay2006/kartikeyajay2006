#!/usr/bin/env python3
"""Three plates in BECOMING's language:

  assets/plates/kovidam.svg  — Kovidam, the company I co-founded before NEYVRO: its real site under the gallery
                               light, with its two products and the live state of kovidam.co.in.
  assets/plates/journey.svg  — the journey as one line: BECOMING's point of light travels it, lighting each
                               milestone as it passes, and comes to rest on NEYVRO.
  assets/plates/honors.svg   — honours as festival laurels, drawn in the film's gold line, then education,
                               roles and certifications.

The copy is curated (career markers are self-reported); the only live values are the health checks that
generate_select.py records every 3 hours.

Never-fail contract: this script always exits 0, and writes a file only after it has rendered.
"""
import base64
import json
import math
import os
import sys
from datetime import timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cinema as C  # noqa: E402

HISTORY_PATH = os.environ.get("HISTORY_PATH", "data/fleet-history.json")
OUT_DIR = os.environ.get("PLATES_DIR", "assets/plates")
MEDIA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "media")
TZ = timezone(timedelta(hours=5, minutes=30))


def health(fleet_id):
    try:
        with open(HISTORY_PATH, encoding="utf-8") as f:
            runs = json.load(f).get("runs", [])
        for run in reversed(runs):
            r = run.get("results", {}).get(fleet_id)
            if r:
                return r
    except Exception:  # noqa: BLE001
        pass
    return None


def jpg(folder, key):
    with open(os.path.join(MEDIA, folder, f"{key}.jpg"), "rb") as f:
        return "data:image/jpeg;base64," + base64.b64encode(f.read()).decode()


# ── Kovidam ────────────────────────────────────────────────────────────────────────────────────────────────
KOVIDAM = {
    "pitch": "AI talent intelligence: hire on what people have actually built.",
    "products": [
        ("Skill Graph", "Who to interview. Pulls each candidate's real work from GitHub and five coding "
                        "platforms, and ranks them with a score that explains itself."),
        ("AI Interview", "How they think. Runs a first-round interview grounded in the resume and hands the "
                         "recruiter a review packet."),
    ],
}


def kovidam():
    W, H = 1000, 420
    p = C.Plate(W, H, "Kovidam — AI talent intelligence, co-founded",
                "Kovidam, which I co-founded as AI engineer: " + KOVIDAM["pitch"] + " Skill Graph and AI Interview. "
                "The real site under a gallery light, with the live state of kovidam.co.in.")
    iw, ih = 520, 325
    ix, iy = W - 44 - iw, (H - ih) / 2 + 4
    p.defs += [C.grain("kg"), C.vignette("kv", 0.72),
               '<filter id="ksb" x="-40%" y="-10%" width="180%" height="130%"><feGaussianBlur stdDeviation="20"/></filter>',
               '<filter id="ksh" x="-20%" y="-20%" width="140%" height="160%"><feGaussianBlur stdDeviation="16"/></filter>',
               f'<linearGradient id="kspot" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{C.GOLD_HI}" stop-opacity="0.28"/>'
               f'<stop offset="0.6" stop-color="{C.GOLD}" stop-opacity="0.06"/><stop offset="1" stop-color="{C.GOLD}" stop-opacity="0"/></linearGradient>',
               f'<clipPath id="kc"><rect x="{ix}" y="{iy}" width="{iw}" height="{ih}" rx="6"/></clipPath>']
    mid = ix + iw / 2
    body = [f'<rect width="{W}" height="{H}" fill="{C.BG}"/>',
            f'<g opacity="0"><animate attributeName="opacity" values="0;0.6;0.15;1" keyTimes="0;0.15;0.3;1" dur="1.4s" '
            f'begin="0.3s" fill="freeze"/><polygon points="{mid - 40:.0f},-20 {mid + 40:.0f},-20 {ix + iw + 70},{H} {ix - 70},{H}" '
            f'fill="url(#kspot)" filter="url(#ksb)"/></g>',
            f'<rect x="{ix + 24}" y="{iy + ih - 20}" width="{iw - 48}" height="40" fill="#000" opacity="0.85" filter="url(#ksh)"/>',
            f'<g clip-path="url(#kc)"><image href="{jpg("work", "kovidam")}" x="{ix}" y="{iy}" width="{iw}" height="{ih}" '
            f'preserveAspectRatio="xMidYMin slice"/></g>'
            f'<rect x="{ix + 0.5}" y="{iy + 0.5}" width="{iw - 1}" height="{ih - 1}" rx="6" fill="none" stroke="{C.LINE_2}"/>']
    x0, lw = 56, ix - 56 - 48
    y = 78
    lab = [p.text(x0 - 2, y, "Kovidam", 46, C.SERIF, C.IVORY),
           p.text(x0, y + 32, "CO-FOUNDER & AI ENGINEER", 12, C.SANS, C.GOLD, weight=500, tracking=0.18)]
    y += 66
    for line in C.wrap(KOVIDAM["pitch"], 15.5, lw):
        lab.append(p.text(x0, y, line, 15.5, C.SANS, C.IVORY_2))
        y += 22.5
    y += 18
    for name, text in KOVIDAM["products"]:
        lab.append(p.text(x0, y, name, 22, C.SERIF, C.GOLD_HI))
        y += 22
        for line in C.wrap(text, 13.5, lw):
            lab.append(p.text(x0, y, line, 13.5, C.SANS, C.DIM))
            y += 19.5
        y += 14
    r = health("kovidam")
    by = iy + ih - 8
    if r and r.get("s") in ("up", "slow"):
        lab.append(f'<circle cx="{x0 + 4}" cy="{by - 4.5}" r="3.4" fill="{C.LIVE}">{C.loop("opacity", "1;0.45;1", "2.4s")}</circle>')
        lab.append(p.runs(x0 + 16, by, [("kovidam.co.in", C.IVORY, C.SANS, 500), (f"  live · {r.get('ms', 0)} ms", C.DIM)], 13.5))
    else:
        lab.append(p.runs(x0, by, [("kovidam.co.in", C.IVORY, C.SANS, 500)], 13.5))
    body.append(f'<g opacity="0">{C.fade_in(1.4, 0.8)}{C.rise(8, 1.4, 0.8)}{"".join(lab)}</g>')
    body += [f'<rect width="{W}" height="{H}" fill="url(#kv)"/>', f'<rect width="{W}" height="{H}" filter="url(#kg)" opacity="0.7"/>']
    return p.svg("".join(body))


# ── Journey ────────────────────────────────────────────────────────────────────────────────────────────────
JOURNEY = [
    ("2022", "Started programming", ""),
    ("2023", "Machine learning", ""),
    ("2024", "AI systems", "models to agents"),
    ("2024", "Young AI", "winner"),
    ("2025", "Auraverse Hackathon", "winner"),
    ("2025", "Cardano Hackathon Asia", "finalist"),
    ("2026", "Mela VC Ventures", "2nd place"),
    ("2026", "Co-founded Kovidam", "AI engineer"),
    ("2026", "AI-ML Club", "Applied AI & Product lead"),
    ("Sep 2026", "Gradient Rush", "winner"),
]


def journey():
    W, H = 1000, 400
    p = C.Plate(W, H, "Journey, 2022 to now: started programming, then machine learning and AI systems, five "
                      "hackathon results, co-founded Kovidam, and now co-founder and CTO of NEYVRO",
                "A single line from 2022 to now. " + "; ".join(f"{y} {t} {s}".strip() for y, t, s in JOURNEY)
                + ". Now: co-founder and CTO of NEYVRO, neyvro.ai. BECOMING's point of light travels the line and "
                  "rests on NEYVRO.")
    ay = 206
    xs0, xs1 = 96, 790
    n = len(JOURNEY)
    step = (xs1 - xs0) / (n - 1)
    xn = 916                        # NEYVRO, set apart at the end of the line
    t0, t_end = 0.6, 5.6            # the point's journey, linear so it meets each milestone on time
    length = xn - xs0
    p.defs += [C.grain("jg"), C.vignette("jv", 0.6),
               f'<linearGradient id="jl" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{C.GOLD}" stop-opacity="0.15"/>'
               f'<stop offset="1" stop-color="{C.GOLD}" stop-opacity="0.9"/></linearGradient>',
               f'<radialGradient id="jh"><stop offset="0" stop-color="{C.GOLD_HI}" stop-opacity="0.55"/>'
               f'<stop offset="0.35" stop-color="{C.GOLD}" stop-opacity="0.16"/><stop offset="1" stop-color="{C.GOLD}" stop-opacity="0"/></radialGradient>',
               f'<radialGradient id="jpool" cx="{xn / W:.3f}" cy="{ay / H:.3f}" r="0.35"><stop offset="0" stop-color="{C.GOLD}" stop-opacity="0.10"/>'
               f'<stop offset="1" stop-color="{C.GOLD}" stop-opacity="0"/></radialGradient>']
    body = [f'<rect width="{W}" height="{H}" fill="{C.BG}"/>',
            f'<rect width="{W}" height="{H}" fill="url(#jpool)" opacity="0">{C.fade_in(2, t_end - 0.4)}</rect>',
            f'<path d="M{xs0} {ay}H{W - 30}" stroke="{C.LINE}" stroke-width="1"/>',
            f'<path d="M{xs0} {ay}H{xn}" stroke="url(#jl)" stroke-width="1.4" stroke-dasharray="{length}" '
            f'stroke-dashoffset="{length}"><animate attributeName="stroke-dashoffset" from="{length}" to="0" '
            f'dur="{t_end - t0}s" begin="{t0}s" fill="freeze"/></path>']

    for i, (year, title, sub) in enumerate(JOURNEY):
        x = xs0 + i * step
        at = t0 + (t_end - t0) * (x - xs0) / length
        up = i % 2 == 0
        win = sub in ("winner", "2nd place", "finalist")
        tick = (ay - 12, ay - 40) if up else (ay + 12, ay + 40)
        node = (f'<circle cx="{x:.1f}" cy="{ay}" r="3.6" fill="{C.BG}" stroke="{C.LINE_2}" stroke-width="1.2"/>'
                f'<circle cx="{x:.1f}" cy="{ay}" r="3.6" fill="{C.GOLD if win else C.IVORY_2}" opacity="0">{C.fade_in(0.5, at)}</circle>'
                f'<path d="M{x:.1f} {tick[0]}V{tick[1]}" stroke="{C.LINE_2}" opacity="0">{C.fade_in(0.6, at)}</path>')
        lines = C.wrap(title, 14, step * 1.75, C.SANS, 500)[:2]
        block = 22 + len(lines) * 18 + (16 if sub else 0)
        ty = (ay - 52 - block) if up else (ay + 66)
        cap = [p.text(x, ty, year, 15, C.SERIF, C.GOLD, anchor="middle")]
        for k, line in enumerate(lines):
            cap.append(p.text(x, ty + 22 + k * 18, line, 14, C.SANS, C.IVORY, weight=500, anchor="middle"))
        if sub:
            cap.append(p.text(x, ty + 22 + len(lines) * 18, sub, 12.5, C.SANS, C.DIM, anchor="middle"))
        body.append(node + f'<g opacity="0">{C.fade_in(0.8, at)}{"".join(cap)}</g>')

    # NEYVRO: where the light comes to rest
    body.append(f'<g opacity="0">{C.fade_in(1.2, t_end)}'
                + p.text(xn, ay - 128, "NOW", 11.5, C.SANS, C.GOLD, weight=500, anchor="middle", tracking=0.2)
                + p.text(xn, ay - 90, "NEYVRO", 34, C.SERIF, C.IVORY, anchor="middle")
                + p.text(xn, ay - 64, "Co-founder & CTO", 14, C.SANS, C.IVORY, weight=500, anchor="middle")
                + p.text(xn, ay - 44, "neyvro.ai", 13, C.SANS, C.GOLD_HI, anchor="middle")
                + "</g>")
    halo = 34
    body.append(f'<g opacity="0">{C.fade_in(0.5, t0 - 0.3)}<g>'
                f'<animateTransform attributeName="transform" type="translate" from="0 0" to="{length} 0" dur="{t_end - t0}s" '
                f'begin="{t0}s" fill="freeze"/>'
                f'<circle cx="{xs0}" cy="{ay}" r="{halo}" fill="url(#jh)">{C.loop("r", f"{halo};{halo * 1.3:.0f};{halo}", "4.8s")}</circle>'
                f'<circle cx="{xs0}" cy="{ay}" r="9" fill="{C.GOLD}" opacity="0.3"/>'
                f'<circle cx="{xs0}" cy="{ay}" r="4.6" fill="#fff6df">{C.loop("opacity", "1;0.8;1", "4.8s")}</circle></g></g>')
    body += [f'<rect width="{W}" height="{H}" fill="url(#jv)"/>', f'<rect width="{W}" height="{H}" filter="url(#jg)" opacity="0.7"/>']
    return p.svg("".join(body))


# ── Honors ─────────────────────────────────────────────────────────────────────────────────────────────────
HONORS = [("WINNER", ["Gradient Rush", "Hackathon"], "September 2026"),
          ("2ND PLACE", ["Mela VC", "Ventures"], "2026"),
          ("WINNER", ["Auraverse", "Hackathon"], "2025"),
          ("FINALIST", ["Cardano", "Hackathon Asia"], "2025"),
          ("WINNER", ["Young AI"], "2024")]
EDUCATION = [("BITS Pilani", "B.Tech, Computer Science & Engineering")]
ROLES = [("NEYVRO", "Co-founder & CTO", True),
         ("Kovidam", "Co-founder & AI engineer", False),
         ("AI-ML Club", "Applied AI & Product Track Lead", False)]
CERTS = [("AWS Certified Cloud Practitioner", "2025"), ("Google AI Essentials", "2025")]


def leaf(x, y, ang, length, width):
    """An almond leaf from (x, y) pointing along ang (radians), as a closed path."""
    dx, dy = math.cos(ang), math.sin(ang)
    nx, ny = -dy, dx
    tx, ty = x + dx * length, y + dy * length
    mx, my = x + dx * length * 0.5, y + dy * length * 0.5
    return (f"M{x:.1f} {y:.1f}Q{mx + nx * width:.1f} {my + ny * width:.1f} {tx:.1f} {ty:.1f}"
            f"Q{mx - nx * width:.1f} {my - ny * width:.1f} {x:.1f} {y:.1f}Z")


def laurel(cx, cy, r, begin):
    """Two mirrored branches of a festival laurel, in the film's fine gold line, drawn in on load."""
    paths, stems = [], []
    n = 11
    for side in (-1, 1):
        stem = []
        for k in range(n + 1):
            a = math.radians(104 - k * 14.5)                  # from under the text, up and round the side
            stem.append((cx - side * r * math.cos(a) * 0.86, cy + r * math.sin(a)))
        stems.append("M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in stem))
        for k in range(1, n + 1):
            px, py = stem[k]
            qx, qy = stem[k - 1]
            tang = math.atan2(py - qy, px - qx)
            size = 15 - k * 0.62
            paths.append(leaf(px, py, tang - side * math.radians(40), size * 1.25, size * 0.38))
            if k < n:
                paths.append(leaf(px, py, tang + side * math.radians(40), size * 1.05, size * 0.32))
    d = " ".join(paths)
    sd = " ".join(stems)
    return (f'<path d="{sd}" fill="none" stroke="{C.GOLD}" stroke-width="1" stroke-dasharray="400" stroke-dashoffset="400">'
            f'{C.once("stroke-dashoffset", 400, 0, 2.2, begin, "0.3 0 0.2 1")}</path>'
            f'<path d="{d}" fill="{C.GOLD}" fill-opacity="0" stroke="{C.GOLD}" stroke-width="1" stroke-linejoin="round" '
            f'stroke-dasharray="1400" stroke-dashoffset="1400">'
            f'{C.once("stroke-dashoffset", 1400, 0, 2.8, begin, "0.3 0 0.2 1")}'
            f'{C.once("fill-opacity", 0, 0.14, 1.4, begin + 1.8)}'
            f'<animate attributeName="stroke" values="{C.GOLD};#fff1cc;{C.GOLD}" dur="1.8s" begin="{begin + 4:.1f}s;'
            f'{begin + 4:.1f}s+11s;{begin + 4:.1f}s+22s;{begin + 4:.1f}s+33s"/></path>')


def honors():
    W, H = 1000, 540
    p = C.Plate(W, H, "Honours, education, roles and certifications",
                "Honours: " + "; ".join(f"{' '.join(e)}, {r.lower()}, {d}" for r, e, d in HONORS)
                + ". Education: B.Tech in Computer Science and Engineering, BITS Pilani. Roles: co-founder and CTO, "
                  "NEYVRO (neyvro.ai); co-founder and AI engineer, Kovidam; Applied AI & Product Track Lead, AI-ML Club. "
                  "Certifications: AWS Certified Cloud Practitioner and Google AI Essentials, 2025.")
    p.defs += [C.grain("hg"), C.vignette("hv", 0.6)]
    body = [f'<rect width="{W}" height="{H}" fill="{C.BG}"/>']
    n = len(HONORS)
    cw = (W - 80) / n
    cy = 136
    for i, (result, event, date) in enumerate(HONORS):
        cx = 40 + cw * (i + 0.5)
        begin = 0.3 + i * 0.35
        r_w = 70
        body.append(laurel(cx, cy, r_w, begin))
        g = [p.text(cx, cy - 36, result, 10.5, C.SANS, C.GOLD, weight=600, anchor="middle", tracking=0.2)]
        ey = cy - 6 if len(event) == 2 else cy + 6
        for k, line in enumerate(event):
            g.append(p.text(cx, ey + k * 22, line, C.fit(line, 20, 100, C.SERIF), C.SERIF, C.IVORY, anchor="middle"))
        g.append(p.text(cx, cy + r_w + 30, date, 12, C.SANS, C.DIM, anchor="middle"))
        body.append(f'<g opacity="0">{C.fade_in(1.2, begin + 0.9)}{"".join(g)}</g>')

    top = 318
    body.append(f'<path d="M48 {top - 34}H{W - 48}" stroke="{C.LINE}"/>')
    cols = [56, 372, 688]
    out = []
    for x, head in zip(cols, ("Education", "Roles", "Certifications")):
        out.append(p.text(x, top, head, 13, C.SANS, C.GOLD, weight=500))
    for school, degree in EDUCATION:
        out.append(p.text(cols[0], top + 40, school, 27, C.SERIF, C.IVORY))
        out.append(p.text(cols[0], top + 64, degree, 14, C.SANS, C.IVORY_2))
    y = top + 38
    for org, role, lead in ROLES:
        size = 23 if lead else 20
        out.append(p.text(cols[1], y, org, size, C.SERIF, C.GOLD_HI if lead else C.IVORY))
        if lead:
            out.append(p.text(cols[1] + C.width(org, size, C.SERIF) + 12, y, "neyvro.ai", 13, C.SANS, C.GOLD))
        out.append(p.text(cols[1], y + 21, role, 13.5, C.SANS, C.IVORY_2))
        y += 54
    y = top + 38
    for cert, year in CERTS:
        lines = C.wrap(cert, 15, 250, C.SANS, 500)
        for k, line in enumerate(lines):
            out.append(p.text(cols[2], y + k * 20, line, 15, C.SANS, C.IVORY, weight=500))
        y += 20 * len(lines)
        out.append(p.text(cols[2], y, year, 13, C.SANS, C.DIM))
        y += 36
    body.append(f'<g opacity="0">{C.fade_in(1.4, 2.4)}{"".join(out)}</g>')
    body += [f'<rect width="{W}" height="{H}" fill="url(#hv)"/>', f'<rect width="{W}" height="{H}" filter="url(#hg)" opacity="0.7"/>']
    return p.svg("".join(body))


def main():
    for name, fn in (("kovidam.svg", kovidam), ("journey.svg", journey), ("honors.svg", honors)):
        path = os.path.join(OUT_DIR, name)
        try:
            svg = fn()
            if "<svg" in svg and "</svg>" in svg:
                C.write(path, svg)
                print(f"Wrote {path} ({len(svg):,} bytes)")
        except Exception as e:  # noqa: BLE001
            print(f"WARNING: {path} not regenerated: {e}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
