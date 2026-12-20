#!/usr/bin/env python3
"""The live data behind the two plates drawn from my contribution calendar, in one fetch:

  assets/plates/opening.svg  - the opening: one mote of dust in the beam for every day I shipped
                               (generate_opening.py)
  assets/plates/year.svg     - the year as star trails: one arc around the pole for every day
                               (generate_year.py)

Stdlib-only. Reads GH_TOKEN (a PAT with read:user scope: the default GITHUB_TOKEN cannot read
contributionsCollection) and GH_LOGIN from the environment.

What's live vs. derived, so nothing here is a self-reported number:
  - contributions / commits / pull requests: contributionsCollection over the trailing 12 months
    (the widest window that API allows).
  - streaks and active days: computed from the same calendar, with per-day counts taken from the
    public profile calendar so private-org work counts exactly as it does on the profile.
  - languages: bytes per language across my public, non-fork repositories, as linguist reports them.
    Jupyter Notebook is left out because a notebook's bytes are mostly stored cell output.

Local preview without the API: set SIGNAL_FIXTURE to a saved GraphQL response (the raw JSON of QUERY).

Never-fail contract: this script always exits 0. A plate is only written after it rendered; any
problem is logged to stderr and the existing file is kept.
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

LOGIN = os.environ.get("GH_LOGIN", "kartikeyajay2006")
TOKEN = os.environ.get("GH_TOKEN", "")
FIXTURE = os.environ.get("SIGNAL_FIXTURE", "")
EXCLUDED_LANGS = {"Jupyter Notebook"}
TOP_LANGS = 6

# GitHub's own light-theme scale, kept on each merged day the way the API reports it.
LIGHT_BY_LEVEL = {0: "#ebedf0", 1: "#9be9a8", 2: "#40c463", 3: "#30a14e", 4: "#216e39"}

# The public calendar page is exactly what the profile shows, including
# private-repo and private-org contributions (as bare counts). The GraphQL
# calendar only includes those when the token can see those repos/orgs, so
# a narrowly scoped CI token silently drops them — and breaks the streak.
PUBLIC_CALENDAR_URL = f"https://github.com/users/{LOGIN}/contributions"

QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      totalCommitContributions
      totalPullRequestContributions
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date weekday contributionCount color } }
      }
    }
    repositories(ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false, first: 100) {
      totalCount
      nodes {
        languages(first: 20, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
  }
}
"""


class FetchError(Exception):
    pass


# ------------------------------------------------------------------ data
def _fetch_once():
    now = datetime.now(timezone.utc)
    frm = (now - timedelta(days=364)).replace(hour=0, minute=0, second=0, microsecond=0)
    body = json.dumps({"query": QUERY, "variables": {
        "login": LOGIN,
        "from": frm.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "to": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
    }}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql", data=body, method="POST",
        headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json",
                 "User-Agent": f"{LOGIN}-signal-generator"},
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise FetchError(f"HTTP {e.code} from GitHub GraphQL: {e.read().decode('utf-8', 'replace')}") from e
    except urllib.error.URLError as e:
        raise FetchError(f"network failure reaching GitHub GraphQL: {e}") from e
    except (TimeoutError, json.JSONDecodeError) as e:
        raise FetchError(f"bad response from GitHub GraphQL: {e}") from e
    return payload


def fetch():
    if FIXTURE:
        with open(FIXTURE, encoding="utf-8") as f:
            return json.load(f)
    if not TOKEN:
        raise FetchError("GH_TOKEN is not set. Add a classic PAT with 'read:user' scope as the "
                         "GH_CONTRIB_PAT repo secret.")
    last_err = None
    for attempt in range(3):
        try:
            return _fetch_once()
        except FetchError as e:
            last_err = e
            print(f"WARNING: attempt {attempt + 1}/3 failed: {e}", file=sys.stderr)
            if attempt < 2:
                time.sleep(2 * (attempt + 1))
    raise last_err


def fetch_public_calendar():
    """Per-day {date: (count, level)} from the public profile calendar.
    Returns {} on any failure — the API data is then used on its own."""
    if FIXTURE:
        return {}
    req = urllib.request.Request(PUBLIC_CALENDAR_URL, headers={"User-Agent": f"{LOGIN}-signal-generator"})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            html = resp.read().decode("utf-8", "replace")
    except Exception as e:  # noqa: BLE001
        print(f"WARNING: public calendar unavailable, using API data only: {e}", file=sys.stderr)
        return {}

    def attr(tag, name):
        m = re.search(rf'\b{name}="([^"]*)"', tag)
        return m.group(1) if m else None

    cells = {}  # id -> (date, level)
    for tag in re.findall(r"<td\b[^>]*ContributionCalendar-day[^>]*>", html):
        cid, day, lvl = attr(tag, "id"), attr(tag, "data-date"), attr(tag, "data-level")
        if cid and day and lvl is not None and lvl.isdigit():
            cells[cid] = (day, int(lvl))
    counts = {}  # id -> count
    for cid, text in re.findall(r'<tool-tip\b[^>]*\bfor="([^"]+)"[^>]*>([^<]*)</tool-tip>', html):
        text = text.strip()
        m = re.match(r"([\d,]+) contributions? on", text)
        if m:
            counts[cid] = int(m.group(1).replace(",", ""))
        elif text.startswith("No contributions"):
            counts[cid] = 0

    out = {}
    for cid, (day, lvl) in cells.items():
        if cid in counts:
            out[day] = (counts[cid], min(4, lvl))
    if len(out) < 300:  # page layout changed or partial render — don't trust it
        print(f"WARNING: public calendar parsed only {len(out)} days, using API data only", file=sys.stderr)
        return {}
    return out


def merge_public_calendar(weeks, public):
    """Swap the API's per-day counts for the profile calendar's, so the grid,
    streak and totals match the real profile. The two sources bucket days in
    slightly different timezones, so per-day max would double-count — it is
    all-or-nothing instead. The public data is only used when it covers every
    day and adds up to at least the API total (it can only ever add the
    private contributions the token can't see). Returns the new total, or
    None when the API data is kept."""
    days = [d for w in weeks for d in w["contributionDays"]]
    if not public or any(d["date"] not in public for d in days):
        return None
    api_total = sum(d["contributionCount"] for d in days)
    pub_total = sum(public[d["date"]][0] for d in days)
    if pub_total < api_total:
        return None
    for d in days:
        d["contributionCount"], lvl = public[d["date"]]
        d["color"] = LIGHT_BY_LEVEL[lvl]
    if pub_total > api_total:
        print(f"Public calendar adds {pub_total - api_total} private contributions the token can't see.")
    return pub_total


def parse(payload, public=None):
    if payload.get("errors"):
        raise FetchError(f"GraphQL returned errors: {payload['errors']}")
    user = (payload.get("data") or {}).get("user")
    if not user:
        raise FetchError(f"user '{LOGIN}' not found in GraphQL response")
    coll = user["contributionsCollection"]
    cal = coll["contributionCalendar"]
    weeks = cal.get("weeks") or []
    if len(weeks) < 10:
        raise FetchError("contribution calendar came back nearly empty")
    merged_total = merge_public_calendar(weeks, public or {})

    days = [d for w in weeks for d in w["contributionDays"]]
    counts = [d["contributionCount"] for d in days]
    max_day = max(counts) or 1
    week_totals = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in weeks]

    # streaks — today may simply not have contributions *yet*, so the current
    # streak is allowed to end yesterday
    longest = run = 0
    for c in counts:
        run = run + 1 if c > 0 else 0
        longest = max(longest, run)
    tail = counts[:-1] if counts and counts[-1] == 0 else counts
    current = 0
    for c in reversed(tail):
        if c == 0:
            break
        current += 1

    langs, colors = {}, {}
    for repo in user["repositories"]["nodes"]:
        for e in repo["languages"]["edges"]:
            name = e["node"]["name"]
            if name in EXCLUDED_LANGS:
                continue
            langs[name] = langs.get(name, 0) + e["size"]
            colors[name] = e["node"]["color"] or "#8b949e"
    total_bytes = sum(langs.values()) or 1
    ranked = sorted(langs.items(), key=lambda kv: -kv[1])
    lang_rows = [(n, b / total_bytes, colors[n]) for n, b in ranked[:TOP_LANGS]]
    rest = sum(b for _, b in ranked[TOP_LANGS:]) / total_bytes
    if rest > 0:
        lang_rows.append(("Other", rest, "#6e7681"))

    peak_w = max(range(len(week_totals)), key=lambda i: week_totals[i])
    peak_d = max(days, key=lambda d: d["contributionCount"])
    return {
        "weeks": weeks,
        "week_totals": week_totals,
        "total": max(cal["totalContributions"], merged_total or 0),
        "commits": coll["totalCommitContributions"],
        "prs": coll["totalPullRequestContributions"],
        "repos": user["repositories"]["totalCount"],
        "current_streak": current,
        "longest_streak": longest,
        "active_days": sum(1 for c in counts if c > 0),
        "n_days": len(days),
        "max_day": max_day,
        "peak_week": peak_w,
        "peak_day": peak_d,
        "langs": lang_rows,
        "synced": datetime.now(timezone.utc),
    }


def main():
    try:
        data = parse(fetch(), fetch_public_calendar())
    except Exception as e:  # noqa: BLE001
        print(f"WARNING: contribution data unavailable, keeping the existing plates: {e}", file=sys.stderr)
        return 0

    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import cinema  # noqa: PLC0415
    import generate_opening  # noqa: PLC0415
    import generate_year  # noqa: PLC0415

    plates = (
        (generate_opening.OUT_PATH, lambda: generate_opening.build(*generate_opening.days_of(data))),
        (generate_year.OUT_PATH, lambda: generate_year.build(data)),
    )
    for path, render in plates:
        try:
            svg = render()
            if "</svg>" not in svg:
                raise ValueError("sanity check failed")
            cinema.write(path, svg)
            print(f"Wrote {path} ({len(svg):,} bytes)")
        except Exception as e:  # noqa: BLE001
            print(f"WARNING: {path} not regenerated, keeping the existing file: {e}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
