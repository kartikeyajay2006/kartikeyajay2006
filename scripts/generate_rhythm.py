#!/usr/bin/env python3
"""The hours: assets/plates/hours.svg, when the code actually gets written.

Every commit I authored on the default branch of each of my public, non-fork repositories, placed as
one dot on a 24-hour dial at the minute of the day it was made (IST). Dots in the same few minutes
stack outward, so the dense hours reach furthest. Midnight is at the top, the night is the upper half
of the dial, the day the lower. A point of light goes round once every 24 seconds, a second an hour,
and lights each hour's dots as it passes.

Beside the dial, nothing is self-declared; all of it is computed from the same commits:
  - the busiest hour of the day, and the share of commits made between 22:00 and 05:00;
  - the busiest three hours in a row (also lit on the dial's rim);
  - the longest sitting: consecutive commits no more than 90 minutes apart, longest span wins;
  - the share of commits made on a Saturday or Sunday.

Stdlib-only for the data. Reads GH_TOKEN (the same GH_CONTRIB_PAT the other workflows use) and
GH_LOGIN from the environment.

Local preview without the API: set RHYTHM_FIXTURE to a JSON list of {"repo", "at", "msg"} commits.
Set RHYTHM_DUMP to a path to save the fetched commits in that same format.

Never-fail contract: this script always exits 0. Any problem is logged to stderr and the existing
plate is kept as it was.
"""
import json
import math
import os
import sys
import time
import urllib.error
import urllib.request
from collections import Counter
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cinema as C  # noqa: E402

LOGIN = os.environ.get("GH_LOGIN", "kartikeyajay2006")
TOKEN = os.environ.get("GH_TOKEN", "")
FIXTURE = os.environ.get("RHYTHM_FIXTURE", "")
DUMP = os.environ.get("RHYTHM_DUMP", "")
OUT_PATH = os.environ.get("HOURS_PATH", "assets/plates/hours.svg")
# Pin "now" for reproducible local previews (ISO timestamp); CI leaves it unset.
NOW = os.environ.get("RHYTHM_NOW", "")

TZ = timezone(timedelta(hours=5, minutes=30))
TZ_NAME = "IST"
SESSION_GAP = timedelta(minutes=90)
MAX_PAGES_PER_REPO = 20

# Long repository names read better as the product they ship.
DISPLAY = {
    "Multimodal-Data-Management-Pipeline-for-RAG-Ready-Systems": "Multimodal Evidence Console",
    "Sovereign-On_Premise-Agentic-AI-Workbench": "AEGIS",
    "Agent_that_act-Hackathon": "ForgeSRE",
    "Wispr_goa_task": "EraseOps",
    "multi-layer_orchestation": "Chakraview",
    "agent--flow": "AgentFlow OS",
    "Multimodel-governance-B2A": "B2A Governance",
    "RL-model-Negotiation": "DealForge",
    "2nd-Year-MERN-P_S": "ShopKart",
    "codecrafters-shell-java": "jsh",
    "Cardano-BlockPhantom": "BlockPhantom",
    "AI-Businesses": "AI Merchant Copilot",
    "AI-Video-Editor": "AI Video Studio",
    "jky-terminal": "JKY Terminal",
    "Kovidam-Skill-Graph": "Kovidam Skill Graph",
    "kovidam-AI-Interview": "Kovidam AI Interview",
    "Full-Agentic-AI-basics-to-advance-": "Agentic AI, basics to advanced",
}

HISTORY = ("history(first: 100, after: $after, author: {id: $id}) "
           "{ pageInfo { hasNextPage endCursor } nodes { authoredDate messageHeadline } }")
USER_Q = "query($login: String!) { user(login: $login) { id } }"
REPOS_Q = """
query($login: String!, $id: ID!, $cursor: String, $after: String) {
  user(login: $login) {
    repositories(ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false, first: 10, after: $cursor,
                 orderBy: {field: PUSHED_AT, direction: DESC}) {
      pageInfo { hasNextPage endCursor }
      nodes { name defaultBranchRef { target { ... on Commit { %s } } } }
    }
  }
}""" % HISTORY
MORE_Q = """
query($owner: String!, $name: String!, $id: ID!, $after: String) {
  repository(owner: $owner, name: $name) { defaultBranchRef { target { ... on Commit { %s } } } }
}""" % HISTORY


class FetchError(Exception):
    pass


# ------------------------------------------------------------------ data
def gql(query, variables):
    body = json.dumps({"query": query, "variables": variables}).encode("utf-8")
    last_err = None
    for attempt in range(3):
        req = urllib.request.Request(
            "https://api.github.com/graphql", data=body, method="POST",
            headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json",
                     "User-Agent": f"{LOGIN}-rhythm-generator"},
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
            if payload.get("errors"):
                raise FetchError(f"GraphQL returned errors: {payload['errors']}")
            return payload["data"]
        except urllib.error.HTTPError as e:
            last_err = FetchError(f"HTTP {e.code} from GitHub GraphQL: {e.read().decode('utf-8', 'replace')[:300]}")
        except urllib.error.URLError as e:
            last_err = FetchError(f"network failure reaching GitHub GraphQL: {e}")
        except (TimeoutError, json.JSONDecodeError, KeyError) as e:
            last_err = FetchError(f"bad response from GitHub GraphQL: {e}")
        except FetchError as e:
            last_err = e
        print(f"WARNING: attempt {attempt + 1}/3 failed: {last_err}", file=sys.stderr)
        if attempt < 2:
            time.sleep(2 * (attempt + 1))
    raise last_err


def _history(repo_node):
    ref = repo_node.get("defaultBranchRef") if repo_node else None
    return ((ref or {}).get("target") or {}).get("history")


def fetch():
    if FIXTURE:
        with open(FIXTURE, encoding="utf-8") as f:
            return [{"repo": c["repo"], "at": parse_ts(c["at"]), "msg": c["msg"]} for c in json.load(f)]
    if not TOKEN:
        raise FetchError("GH_TOKEN is not set. Add a PAT as the GH_CONTRIB_PAT repo secret.")

    user = gql(USER_Q, {"login": LOGIN}).get("user")
    if not user:
        raise FetchError(f"user '{LOGIN}' not found")
    uid = user["id"]

    commits, cursor = [], None
    while True:
        repos = gql(REPOS_Q, {"login": LOGIN, "id": uid, "cursor": cursor})["user"]["repositories"]
        for node in repos["nodes"]:
            hist = _history(node)
            pages = 1
            while hist:
                commits += [{"repo": node["name"], "at": parse_ts(c["authoredDate"]), "msg": c["messageHeadline"]}
                            for c in hist["nodes"]]
                if not hist["pageInfo"]["hasNextPage"] or pages >= MAX_PAGES_PER_REPO:
                    break
                more = gql(MORE_Q, {"owner": LOGIN, "name": node["name"], "id": uid,
                                    "after": hist["pageInfo"]["endCursor"]})
                hist = _history(more.get("repository"))
                pages += 1
        if not repos["pageInfo"]["hasNextPage"]:
            break
        cursor = repos["pageInfo"]["endCursor"]

    if DUMP:
        with open(DUMP, "w", encoding="utf-8") as f:
            json.dump([{"repo": c["repo"], "at": c["at"].strftime("%Y-%m-%dT%H:%M:%SZ"), "msg": c["msg"]}
                       for c in commits], f, indent=1)
    return commits


def parse_ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(timezone.utc)


def analyse(commits):
    # One change pushed to many repositories at once (the same message, stamped in the same minute) is one
    # sitting at the desk, not twenty: it counts once.
    seen, kept = set(), []
    for c in sorted(commits, key=lambda c: c["at"]):
        key = (c["at"].strftime("%Y-%m-%d %H:%M"), c["msg"])
        if key not in seen:
            seen.add(key)
            kept.append(c)
    commits = kept
    if len(commits) < 20:
        raise FetchError(f"only {len(commits)} commits came back — too few to draw a rhythm")
    local = sorted((c["at"].astimezone(TZ), c["repo"], c["msg"]) for c in commits)
    n = len(local)

    grid = [[0] * 24 for _ in range(7)]
    for t, _, _ in local:
        grid[t.weekday()][t.hour] += 1
    hours = [sum(grid[d][h] for d in range(7)) for h in range(24)]
    days = [sum(row) for row in grid]

    def share(hs):
        return sum(hours[h % 24] for h in hs) / n

    night, morning = share([22, 23, 0, 1, 2, 3, 4]), share(range(5, 11))
    if night >= 0.30:
        chrono = ("Night Owl", f"{pct(night)} of my commits land between 22:00 and 05:00 {TZ_NAME}.", "night")
    elif morning >= 0.30:
        chrono = ("Early Bird", f"{pct(morning)} of my commits land between 05:00 and 11:00 {TZ_NAME}.", "day")
    else:
        chrono = ("Day Shift", f"{pct(1 - night - morning)} of my commits land between 11:00 and 22:00 {TZ_NAME}.",
                  "day")

    focus = max(range(24), key=lambda h: (sum(hours[(h + k) % 24] for k in range(3)), -h))
    focus_n = sum(hours[(focus + k) % 24] for k in range(3))

    sessions, cur = [], [local[0]]
    for prev, c in zip(local, local[1:]):
        if c[0] - prev[0] <= SESSION_GAP:
            cur.append(c)
        else:
            sessions.append(cur)
            cur = [c]
    sessions.append(cur)
    deep = max(sessions, key=lambda s: (s[-1][0] - s[0][0], len(s)))

    latest = None
    for t, repo, msg in reversed(local):
        if repo == LOGIN or msg.startswith("Merge ") or "[skip ci]" in msg:
            continue
        latest = (t, repo, msg)
        break

    peak_hour = max(range(24), key=lambda h: hours[h])
    synced = datetime.fromisoformat(NOW).astimezone(TZ) if NOW else datetime.now(TZ)
    return {
        "n": n,
        "minutes": [t.hour * 60 + t.minute for t, _, _ in local],
        "repos": len({r for _, r, _ in local}),
        "grid": grid,
        "hours": hours,
        "days": days,
        "chrono": chrono,
        "after_midnight": share(range(0, 5)),
        "weekend": (days[5] + days[6]) / n,
        "focus": focus,
        "focus_n": focus_n,
        "peak_hour": peak_hour,
        "peak_day": max(range(7), key=lambda d: days[d]),
        "peak_cell": max(((d, h) for d in range(7) for h in range(24)), key=lambda dh: grid[dh[0]][dh[1]]),
        "active_days": len({t.date() for t, _, _ in local}),
        "since": local[0][0],
        "deep": deep,
        "deep_repo": Counter(r for _, r, _ in deep).most_common(1)[0][0],
        "latest": latest,
        "synced": synced,
    }




# ------------------------------------------------------------------ helpers
def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def clean(s, limit):
    s = "".join(ch for ch in str(s) if ch.isprintable() and ord(ch) <= 0xFFFF).strip()
    return s if len(s) <= limit else s[:limit - 1].rstrip() + "…"


def pct(x):
    return f"{x * 100:.0f}%" if x >= 0.1 else f"{x * 100:.1f}%"


def display(repo, limit=30):
    return clean(DISPLAY.get(repo, repo), limit)


# ------------------------------------------------------------------ the plate
W, H = 1000, 500
CX, CY = 752.0, 250.0
R_BASE = 70.0        # the inner ring, where every spoke of dots starts
R_MAX = 180.0        # the busiest spoke's outermost dot
R_ORB = 194.0        # the track the light travels
R_LAB = 213.0        # hour numerals
BIN = 10             # minutes per spoke
DAY = 24             # seconds for the light to go round: a second an hour
T0 = 2.6             # the light sets off once the dots are in


def polar(r, deg):
    a = math.radians(deg)
    return CX + r * math.sin(a), CY - r * math.cos(a)


def hour_word(h):
    return {0: "midnight", 12: "noon"}.get(h, f"{h:02d}:00")


def span(td):
    mins = int(td.total_seconds() // 60)
    return f"{mins // 60} h {mins % 60:02d} min" if mins >= 60 else f"{mins} min"


def arc(r, a0, a1):
    x0, y0 = polar(r, a0)
    x1, y1 = polar(r, a1)
    large = 1 if (a1 - a0) % 360 > 180 else 0
    return f"M{x0:.2f} {y0:.2f}A{r:.1f} {r:.1f} 0 {large} 1 {x1:.2f} {y1:.2f}"


def build(d):
    n, peak_h = d["n"], d["peak_hour"]
    focus, focus_n = d["focus"], d["focus_n"]
    deep = d["deep"]
    s0, s1 = deep[0][0], deep[-1][0]
    repos_in_deep = Counter(r for _, r, _ in deep)
    on = ("on " if len(repos_in_deep) == 1 else "mostly on ") + display(d["deep_repo"])
    if s1.date() != s0.date() and s0.hour >= 18:
        when = f"through the night of {s0.day}\u00a0{s0:%b}\u00a0{s0:%Y}"
    else:
        when = f"on {s0.day}\u00a0{s0:%b}\u00a0{s0:%Y}, {s0:%H:%M} to {s1:%H:%M}"
    chrono_line = d["chrono"][1]

    p = C.Plate(W, H, f"The hours: {n:,} commits by the minute of the day they were made",
                f"A 24-hour dial with midnight at the top. Each of my {n:,} commits is one dot, placed at the minute "
                f"of the day it was made ({TZ_NAME}); dense minutes stack outward. My busiest hour is "
                f"{hour_word(peak_h)}. {chrono_line} The busiest three hours are {focus:02d}:00 to "
                f"{(focus + 3) % 24:02d}:00 with {focus_n:,} commits. The longest sitting was {span(s1 - s0)}: "
                f"{len(deep)} commits {on}, {when}. {pct(d['weekend'])} "
                f"of my commits land on a Saturday or Sunday.")

    # ── the dots: one per commit, stacked outward in its spoke ──
    spokes = Counter(m // BIN for m in d["minutes"])
    top = max(spokes.values())
    step = min(4.2, (R_MAX - R_BASE - 7) / max(1, top - 1))
    dot = min(1.55, step * 0.42)
    per_hour = 60 // BIN
    groups = [[] for _ in range(24)]
    for s, k in sorted(spokes.items()):
        a = (s + 0.5) * BIN / 1440 * 360
        for i in range(k):
            x, y = polar(R_BASE + 7 + i * step, a)
            groups[s // per_hour].append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{dot:.2f}"/>')

    body = [f'<rect width="{W}" height="{H}" fill="{C.BG}"/>']
    p.defs += [C.grain("hg2"), C.vignette("hvig", 0.7),
               f'<radialGradient id="dayside" gradientUnits="userSpaceOnUse" cx="{CX}" cy="{CY + 70}" r="{R_ORB}">'
               f'<stop offset="0" stop-color="{C.GOLD}" stop-opacity="0.07"/>'
               f'<stop offset="1" stop-color="{C.GOLD}" stop-opacity="0"/></radialGradient>',
               f'<linearGradient id="trail" gradientUnits="userSpaceOnUse" x1="{polar(R_ORB, -58)[0]:.1f}" '
               f'y1="{polar(R_ORB, -58)[1]:.1f}" x2="{CX:.1f}" y2="{CY - R_ORB:.1f}">'
               f'<stop offset="0" stop-color="{C.GOLD}" stop-opacity="0"/>'
               f'<stop offset="1" stop-color="{C.GOLD_HI}" stop-opacity="0.9"/></linearGradient>']

    # the day half of the dial is faintly warmer than the night half
    body.append(f'<path d="M{CX - R_ORB:.1f} {CY:.1f}A{R_ORB} {R_ORB} 0 0 0 {CX + R_ORB:.1f} {CY:.1f}Z" '
                f'fill="url(#dayside)"/>')
    # the horizon: night above, day below
    body.append(f'<path d="M{CX - R_ORB - 4:.1f} {CY:.1f}H{CX - R_BASE + 10:.1f}M{CX + R_BASE - 10:.1f} {CY:.1f}'
                f'H{CX + R_ORB + 4:.1f}" stroke="{C.LINE_2}" stroke-width="0.8" stroke-dasharray="2 5"/>')
    body.append(p.text(CX, CY - 14, "night", 13, C.SERIF_I, C.DIM, anchor="middle"))
    body.append(p.text(CX, CY + 25, "day", 13, C.SERIF_I, C.DIM, anchor="middle"))
    body.append(f'<circle cx="{CX}" cy="{CY}" r="2" fill="{C.GOLD}" opacity="0.8"/>')
    body.append(f'<circle cx="{CX}" cy="{CY}" r="{R_BASE:.1f}" fill="none" stroke="{C.LINE_2}" stroke-width="0.8"/>')

    # the light's track, with the busiest three hours drawn in gold on it
    body.append(f'<circle cx="{CX}" cy="{CY}" r="{R_ORB:.1f}" fill="none" stroke="{C.LINE}" stroke-width="1"/>')
    fa0, fa1 = focus * 15 + 0.8, (focus + 3) * 15 - 0.8
    flen = math.radians(fa1 - fa0) * R_ORB
    body.append(f'<path d="{arc(R_ORB, fa0, fa1)}" fill="none" stroke="{C.GOLD}" stroke-width="2.2" '
                f'stroke-linecap="round" stroke-dasharray="{flen:.1f} {flen + 10:.1f}" stroke-dashoffset="{flen:.1f}">'
                f'{C.once("stroke-dashoffset", f"{flen:.1f}", 0, 1.6, 2.1)}</path>')

    # hour ticks and numerals
    ticks = []
    for h in range(24):
        a = h * 15
        major = h % 6 == 0
        x0, y0 = polar(R_ORB + 3, a)
        x1, y1 = polar(R_ORB + (9 if major else 6), a)
        ticks.append(f'M{x0:.1f} {y0:.1f}L{x1:.1f} {y1:.1f}')
        if h % 3 == 0:
            size, font, col = (17, C.SERIF, C.IVORY_2) if major else (10.5, C.SANS, C.FAINT)
            lx, ly = polar(R_LAB + (4 if major else 0), a)
            body.append(p.text(lx, ly + size * 0.34, f"{h:02d}", size, font, col, anchor="middle"))
    body.append(f'<path d="{"".join(ticks)}" stroke="{C.LINE_2}" stroke-width="1"/>')

    # each hour's dots arrive clockwise, then glow as the light passes over them
    for h, dots in enumerate(groups):
        if not dots:
            continue
        lit = (f'<animate attributeName="fill" values="{C.GOLD};{C.GOLD_HI};{C.GOLD};{C.GOLD}" '
               f'keyTimes="0;0.03;0.1;1" dur="{DAY}s" begin="{T0 + h:.2f}s" repeatCount="indefinite"/>'
               f'<animate attributeName="opacity" values="0.74;1;0.74;0.74" keyTimes="0;0.03;0.1;1" '
               f'dur="{DAY}s" begin="{T0 + h:.2f}s" repeatCount="indefinite"/>')
        body.append(f'<g fill="{C.GOLD}" opacity="0">{C.fade_in(0.9, 0.35 + h * 0.07, 0, 0.74)}{lit}'
                    + "".join(dots) + "</g>")

    # the light: a point with a fading tail, going round once a day
    pdefs, pbody = C.point_of_light(CX, CY - R_ORB, r=3.0, halo=20, begin=f"{T0 - 0.6:.2f}s", gid="hpol")
    p.defs.append(pdefs)
    body.append(f'<g><animateTransform attributeName="transform" type="rotate" from="0 {CX} {CY}" '
                f'to="360 {CX} {CY}" dur="{DAY}s" begin="{T0:.2f}s" repeatCount="indefinite"/>'
                f'<path d="{arc(R_ORB, -58, 0)}" fill="none" stroke="url(#trail)" stroke-width="1.6" '
                f'stroke-linecap="round" opacity="0">{C.fade_in(1.2, T0)}</path>{pbody}</g>')

    # ── the words ──
    x0 = 64
    head2 = [("is ", C.IVORY, C.SERIF), (f"{hour_word(peak_h)}.", C.IVORY, C.SERIF_I)]
    body.append(f'<g opacity="0">{C.fade_in(1.4, 0.2)}{C.rise(10, 1.4, 0.2)}'
                + p.text(x0, 96, "My busiest hour", 52, C.SERIF, C.IVORY, tracking=-0.01)
                + p.runs(x0, 152, head2, 52, C.SERIF, extra='letter-spacing="-0.52"') + "</g>")
    sub = C.wrap(chrono_line, 21, 420, C.SERIF)
    body.append(f'<g opacity="0">{C.fade_in(1.4, 0.8)}{C.rise(8, 1.4, 0.8)}'
                + "".join(p.text(x0, 196 + i * 28, ln, 21, C.SERIF, C.IVORY_2) for i, ln in enumerate(sub[:2]))
                + "</g>")

    facts = [
        (f"{focus:02d}:00–{(focus + 3) % 24:02d}:00",
         f"the busiest three hours: {focus_n:,} commits, drawn in gold on the rim"),
        (span(s1 - s0), f"the longest sitting: {len(deep)} commits {on}, {when}"),
        (pct(d["weekend"]), "of my commits land on a Saturday or\u00a0Sunday"),
    ]
    fy = 266
    for i, (fig, line) in enumerate(facts):
        y = fy + i * 58
        size = C.fit(fig, 27, 152, C.SERIF)
        rows = C.wrap(line, 13.5, 262, C.SANS)[:3]
        ty = y - 9 * (len(rows) - 1) + 1
        body.append(f'<g opacity="0">{C.fade_in(1.2, 1.5 + i * 0.3)}{C.rise(6, 1.2, 1.5 + i * 0.3)}'
                    + p.text(x0, y + 1, fig, size, C.SERIF, C.GOLD_HI)
                    + "".join(p.text(x0 + 164, ty + j * 18, r, 13.5, C.SANS, C.IVORY_2) for j, r in enumerate(rows))
                    + "</g>")

    cap = (f"Every dot is one commit, at the minute of the day it was made ({TZ_NAME}): {n:,} across "
           f"{d['repos']} public repositories since {d['since']:%B %Y}; a change pushed to many at once counts once. "
           f"The light goes round once every {DAY} seconds.")
    rows = C.wrap(cap, 12, 440, C.SANS)[:3]
    body.append(f'<g opacity="0">{C.fade_in(1.6, 2.6)}'
                + "".join(p.text(x0, H - 66 + i * 17, r, 12, C.SANS, C.DIM) for i, r in enumerate(rows))
                + "</g>")

    body += [f'<rect width="{W}" height="{H}" fill="url(#hvig)"/>',
             f'<rect width="{W}" height="{H}" filter="url(#hg2)" opacity="0.9"/>']
    return p.svg("".join(body))


def main():
    try:
        svg = build(analyse(fetch()))
        if "</svg>" not in svg:
            raise ValueError("sanity check failed")
        C.write(OUT_PATH, svg)
        print(f"Wrote {OUT_PATH} ({len(svg):,} bytes)")
    except Exception as e:  # noqa: BLE001 - never fail the job
        print(f"WARNING: hours plate not regenerated, keeping the existing file: {e}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
