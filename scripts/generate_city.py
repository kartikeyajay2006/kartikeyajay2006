#!/usr/bin/env python3
"""Commit City: the last twelve months as a city at night.

Every day on my contribution calendar is a building, laid out the way the calendar is (a street of weeks,
seven plots deep), and each one is as tall as what I shipped that day. The oldest week stands nearest; today
is the far end of the street, where a point of light waits on the roof. The busiest day sends up a beam.
Beside the city: contributions, commits, pull requests, public repositories, active days and both streaks.

Called by generate_signal.py with the parsed calendar, every 3 hours. Nothing here touches the network.
"""

import math
import os
import sys
from datetime import date, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cinema as C  # noqa: E402

OUT_PATH = os.environ.get("CITY_OUT", "assets/plates/city.svg")
IST = timezone(timedelta(hours=5, minutes=30))
W, H = 1000, 540

# the street: one step along A is a week (toward the far end), one step along B is a day (toward you)
AX, AY = 10.2, -3.4
BX, BY = 6.4, 4.2
OX, OY = 372.0, 432.0
FOOT = 0.76                    # how much of its plot a building covers
TALL = 158.0                   # the busiest day's height
ROAD_J = 7.7                   # the road in front of the city
BACK_J = -0.7                  # the road behind it

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MONTH_LONG = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
              "November", "December"]


def P(i, j, z=0.0):
    return OX + i * AX + j * BX, OY + i * AY + j * BY - z


def poly(points, fill, extra=""):
    pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
    return f'<polygon points="{pts}" fill="{fill}"{extra}/>'


def mix(a, b, t):
    a = [int(a[k:k + 2], 16) for k in (1, 3, 5)]
    b = [int(b[k:k + 2], 16) for k in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(a, b))


def nice_date(iso):
    d = date.fromisoformat(iso)
    return f"{d.day} {MONTH_LONG[d.month - 1]}"


def build(data):
    weeks = data["weeks"]
    max_day = max(data["max_day"], 1)
    p = C.Plate(W, H, "Commit City: the last twelve months as a city at night",
                f"Commit City. Every day of the last twelve months is a building on a street of weeks, as tall as "
                f"what I shipped that day; today is the far end, where a point of light waits on the roof. "
                f"{C.fmt_int(data['total'])} contributions, {C.fmt_int(data['commits'])} commits, "
                f"{C.fmt_int(data['prs'])} pull requests, {data['repos']} public repositories, "
                f"{data['active_days']} active days, a {data['longest_streak']}-day longest streak and a "
                f"{data['current_streak']}-day current streak. The busiest day, {nice_date(data['peak_day']['date'])}, "
                f"had {data['peak_day']['contributionCount']} contributions. Redrawn from the GitHub API every 3 hours.")

    a_ang = math.degrees(math.atan2(AY, AX))
    b_ang = math.degrees(math.atan2(BY, BX))
    p.defs += [
        C.grain("cg"), C.vignette("cv", 0.7),
        # lit windows, set in rows that follow each face of a building
        f'<pattern id="wb" width="2.6" height="3.4" patternUnits="userSpaceOnUse" patternTransform="skewY({b_ang:.2f})">'
        f'<rect x="0.5" y="0.6" width="1.1" height="1.5" fill="#ffd894"/></pattern>',
        f'<pattern id="wa" width="2.8" height="3.4" patternUnits="userSpaceOnUse" patternTransform="skewY({a_ang:.2f})">'
        f'<rect x="0.6" y="0.6" width="1.1" height="1.5" fill="#f0c27a"/></pattern>',
        f'<radialGradient id="cground" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="{C.GOLD}" stop-opacity="0.16"/>'
        f'<stop offset="0.6" stop-color="{C.GOLD}" stop-opacity="0.04"/><stop offset="1" stop-color="{C.GOLD}" stop-opacity="0"/></radialGradient>',
        # the light that switches the city on, oldest week first
        '<linearGradient id="csweep" x1="0" y1="0" x2="1" y2="0"><stop offset="0.86" stop-color="#fff"/>'
        '<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>',
        f'<linearGradient id="cband" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{C.GOLD_HI}" stop-opacity="0"/>'
        f'<stop offset="0.8" stop-color="{C.GOLD_HI}" stop-opacity="0.22"/><stop offset="1" stop-color="{C.GOLD_HI}" stop-opacity="0"/></linearGradient>',
        f'<linearGradient id="cbeam" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="{C.GOLD_HI}" stop-opacity="0.85"/>'
        f'<stop offset="0.25" stop-color="{C.GOLD}" stop-opacity="0.3"/><stop offset="1" stop-color="{C.GOLD}" stop-opacity="0"/></linearGradient>',
        '<filter id="cblur" x="-50%" y="-10%" width="200%" height="120%"><feGaussianBlur stdDeviation="3"/></filter>',
    ]
    body = [f'<rect width="{W}" height="{H}" fill="{C.BG}"/>']

    # ── the city
    n = len(weeks)
    cx, cy = P(n / 2, 3.5)
    city = [f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{n * 6.2:.0f}" ry="70" fill="url(#cground)" '
            f'transform="rotate({a_ang:.2f} {cx:.1f} {cy:.1f})"/>']
    # the road behind, drawn first so the buildings stand in front of it
    bx0, by0 = P(-1, BACK_J)
    bx1, by1 = P(n + 1, BACK_J)
    city.append(f'<line x1="{bx0:.1f}" y1="{by0:.1f}" x2="{bx1:.1f}" y2="{by1:.1f}" stroke="{C.LINE}" stroke-width="1"/>')
    back_cars = []
    r = C.rng(11)
    for k in range(4):
        dur = r.uniform(16, 26)
        back_cars.append(f'<circle r="1.1" fill="{C.GOLD}" opacity="0.6"><animateMotion path="M{bx1:.1f},{by1:.1f} L{bx0:.1f},{by0:.1f}" '
                         f'dur="{dur:.1f}s" begin="{-r.uniform(0, dur):.1f}s" repeatCount="indefinite"/></circle>')
    city.append("".join(back_cars))

    plots = []
    today = None
    peak = None
    for i, w in enumerate(weeks):
        for d in w["contributionDays"]:
            j = d["weekday"]
            plots.append((i * AY + j * BY, i, j, d))
            today = (i, j, d)
    plots.sort(key=lambda t: (t[0], -t[1]))
    peak_date = data["peak_day"]["date"]
    for _, i, j, d in plots:
        c = d["contributionCount"]
        i0, j0 = i + (1 - FOOT) / 2, j + (1 - FOOT) / 2
        i1, j1 = i0 + FOOT, j0 + FOOT
        if c <= 0:
            city.append(poly([P(i0, j0), P(i1, j0), P(i1, j1), P(i0, j1)], "#16130f"))
            continue
        t = (c / max_day) ** 0.5
        h = 3.0 + TALL * (c / max_day) ** 0.62
        roof = mix("#4a3c28", C.GOLD_HI, t)
        front = mix("#1a1511", "#5c4a30", t)
        side = mix("#120f0c", "#3a2f20", t)
        a_face = [P(i0, j0), P(i0, j1), P(i0, j1, h), P(i0, j0, h)]
        b_face = [P(i0, j1), P(i1, j1), P(i1, j1, h), P(i0, j1, h)]
        top = [P(i0, j0, h), P(i1, j0, h), P(i1, j1, h), P(i0, j1, h)]
        city.append(poly(a_face, side) + poly(b_face, front) + poly(top, roof))
        if h > 9:
            wo = 0.18 + 0.6 * t
            city.append(poly(b_face, "url(#wb)", f' opacity="{wo:.2f}"') + poly(a_face, "url(#wa)", f' opacity="{wo * 0.55:.2f}"'))
        if d["date"] == peak_date:
            peak = (i, j, h, c)

    # the road in front, with cars, and the months along it
    fx0, fy0 = P(-1, ROAD_J)
    fx1, fy1 = P(n + 1, ROAD_J)
    city.append(f'<line x1="{fx0:.1f}" y1="{fy0:.1f}" x2="{fx1:.1f}" y2="{fy1:.1f}" stroke="{C.LINE_2}" stroke-width="1"/>')
    cars = []
    for k in range(7):
        dur = r.uniform(12, 22)
        fwd = k % 2 == 0
        a, b = ((fx0, fy0), (fx1, fy1)) if fwd else ((fx1, fy1 + 3), (fx0, fy0 + 3))
        cars.append(f'<g><animateMotion path="M{a[0]:.1f},{a[1]:.1f} L{b[0]:.1f},{b[1]:.1f}" dur="{dur:.1f}s" '
                    f'begin="{-r.uniform(0, dur):.1f}s" repeatCount="indefinite"/>'
                    f'<circle r="3.2" fill="{C.GOLD}" opacity="0.18"/><circle r="1.2" fill="{C.GOLD_HI if fwd else "#e9897a"}"/></g>')
    months = []
    seen = None
    for i, w in enumerate(weeks):
        first = w["contributionDays"][0]["date"]
        m = int(first[5:7])
        if m != seen:
            if seen is not None:
                mx, my = P(i, ROAD_J + 1.2)
                months.append(f'<text x="{mx:.1f}" y="{my:.1f}" font-family="{C.FAMILY[C.SANS]}" font-size="10.5" '
                              f'fill="{C.FAINT}" transform="rotate({a_ang:.2f} {mx:.1f} {my:.1f})">{MONTHS[m - 1]}</text>')
                p.mark(C.SANS, MONTHS[m - 1])
            seen = m

    # the city switches on from the oldest week to today
    x_lo, x_hi = P(0, 7)[0] - 20, P(n, 0)[0] + 30
    span = x_hi - x_lo
    p.defs.append(f'<mask id="cmask"><rect x="{x_lo - span:.1f}" y="0" width="{span * 1.18:.1f}" height="{H}" fill="url(#csweep)">'
                  f'<animateTransform attributeName="transform" type="translate" from="0 0" to="{span:.1f} 0" dur="3.4s" '
                  f'begin="0.4s" calcMode="spline" keyTimes="0;1" keySplines="0.45 0 0.3 1" fill="freeze"/></rect></mask>')
    body.append(f'<g mask="url(#cmask)">{"".join(city)}</g>')
    edge = x_lo - span + span * 1.18 * 0.93          # the middle of the mask's soft edge, where the light is
    p.defs.append(f'<linearGradient id="cvfade" gradientUnits="userSpaceOnUse" x1="0" y1="30" x2="0" y2="{H - 20}">'
                  f'<stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset="0.3" stop-color="#fff"/>'
                  f'<stop offset="0.78" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
                  f'<mask id="cvm"><rect width="{W}" height="{H}" fill="url(#cvfade)"/></mask>')
    body.append(f'<g mask="url(#cvm)"><rect x="{edge - 128:.1f}" y="30" width="160" height="{H - 50}" fill="url(#cband)" opacity="0">'
                f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;0.1;0.85;1" dur="3.4s" begin="0.4s" fill="freeze"/>'
                f'<animateTransform attributeName="transform" type="translate" from="0 0" to="{span:.1f} 0" dur="3.4s" '
                f'begin="0.4s" calcMode="spline" keyTimes="0;1" keySplines="0.45 0 0.3 1" fill="freeze"/></rect></g>')
    body.append(f'<g opacity="0">{C.fade_in(1.2, 3.2)}{"".join(cars)}{"".join(months)}</g>')

    # the busiest day sends up a beam
    if peak:
        i, j, h, c = peak
        px, py = P(i + 0.5, j + 0.5, h)
        bh = min(py - 40, 190)
        body.append(f'<g opacity="0">{C.fade_in(1.4, 3.6)}'
                    f'<rect x="{px - 5:.1f}" y="{py - bh:.1f}" width="10" height="{bh:.1f}" fill="url(#cbeam)" filter="url(#cblur)">'
                    f'{C.loop("opacity", "1;0.6;1", "5s")}</rect>'
                    f'<rect x="{px - 0.7:.1f}" y="{py - bh:.1f}" width="1.4" height="{bh:.1f}" fill="url(#cbeam)"/>'
                    f'<circle cx="{px:.1f}" cy="{py:.1f}" r="2.4" fill="#fff6df"/></g>')
        lx = px + 16 if px < 820 else px - 16
        anchor = "start" if px < 820 else "end"
        ly = max(py - bh + 34, 64)
        lab = [p.text(lx, ly, f"{c}", 30, C.SERIF, C.GOLD_HI, anchor=anchor),
               p.text(lx, ly + 20, f"{nice_date(data['peak_day']['date'])}, the busiest day", 12, C.SANS, C.DIM, anchor=anchor)]
        body.append(f'<g opacity="0">{C.fade_in(1.0, 4.0)}{"".join(lab)}</g>')

    # today: the point of light on the last roof
    if today:
        i, j, d = today
        c = d["contributionCount"]
        h = 0 if c <= 0 else 3.0 + TALL * (c / max_day) ** 0.62
        tx, ty = P(i + 0.5, j + 0.5, h)
        g, el = C.point_of_light(round(tx, 1), round(ty - 4, 1), r=2.6, halo=18, begin="3.8s", gid="ctoday")
        p.defs.append(g)
        body.append(el)
        body.append(f'<g opacity="0">{C.fade_in(1.0, 4.2)}'
                    + p.text(tx + 12, ty - 14, "today", 12, C.SANS, C.IVORY_2) + '</g>')

    # ── the figures
    x0 = 56
    side_ = []
    side_.append(p.text(x0 - 2, 86, "Commit City", 40, C.SERIF, C.IVORY))
    y = 114
    for line in C.wrap("A building for every day of the last twelve months, as tall as what I shipped that day.", 14, 270):
        side_.append(p.text(x0, y, line, 14, C.SANS, C.DIM))
        y += 20
    body.append(f'<g opacity="0">{C.fade_in(0.9, 0.3)}{C.rise(8, 0.9, 0.3)}{"".join(side_)}</g>')

    hero = [p.text(x0 - 3, 236, C.fmt_int(data["total"]), 86, C.SERIF, C.GOLD_HI),
            p.text(x0, 262, "contributions in twelve months", 13.5, C.SANS, C.IVORY_2),
            f'<rect x="{x0}" y="284" width="268" height="1" fill="{C.LINE_2}"/>']
    body.append(f'<g opacity="0">{C.fade_in(1.0, 0.9)}{C.rise(10, 1.0, 0.9)}{"".join(hero)}</g>')

    stats = [(C.fmt_int(data["commits"]), "", "commits"),
             (C.fmt_int(data["prs"]), "", "pull requests"),
             (str(data["repos"]), "", "public repositories"),
             (str(data["active_days"]), "", "active days"),
             (str(data["longest_streak"]), " days", "longest streak"),
             (str(data["current_streak"]), " days" if data["current_streak"] != 1 else " day", "current streak")]
    for k, (num, unit, label) in enumerate(stats):
        col, row = k % 2, k // 2
        sx, sy = x0 + col * 150, 334 + row * 64
        parts = [(num, C.IVORY, C.SERIF)] + ([(unit, C.DIM, C.SANS)] if unit else [])
        cell = [p.runs(sx, sy, parts[:1], 32), ]
        if unit:
            cell.append(p.text(sx + C.width(num, 32, C.SERIF) + 5, sy, unit.strip(), 13, C.SANS, C.DIM))
        cell.append(p.text(sx, sy + 19, label, 12, C.SANS, C.DIM))
        body.append(f'<g opacity="0">{C.fade_in(0.8, 1.4 + k * 0.12)}{C.rise(8, 0.8, 1.4 + k * 0.12)}{"".join(cell)}</g>')

    synced = data["synced"].astimezone(IST)
    foot = f"From the GitHub API · redrawn every 3 hours · {synced.day} {MONTHS[synced.month - 1]}, {synced:%H:%M} IST"
    body.append(f'<g opacity="0">{C.fade_in(1, 2.4)}'
                f'<circle cx="{x0 + 3}" cy="{H - 37.8}" r="3" fill="{C.LIVE}">{C.loop("opacity", "1;0.4;1", "2.4s")}</circle>'
                + p.text(x0 + 13, H - 34, foot, 11, C.SANS, C.FAINT) + '</g>')

    body += [f'<rect width="{W}" height="{H}" fill="url(#cv)"/>',
             f'<rect width="{W}" height="{H}" filter="url(#cg)" opacity="0.55"/>']
    return p.svg("".join(body))


if __name__ == "__main__":
    # preview from a saved GraphQL response: SIGNAL_FIXTURE=path python scripts/generate_city.py
    import generate_signal as S
    data = S.parse(S.fetch(), S.fetch_public_calendar())
    C.write(OUT_PATH, build(data))
    print("wrote", OUT_PATH)
