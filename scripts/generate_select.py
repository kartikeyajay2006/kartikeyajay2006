#!/usr/bin/env python3
"""Health checks, history and repository stats for the work on the profile.

Runs every 3 hours. It checks every live demo (and neyvro.ai), keeps 30 days of results in
data/fleet-history.json, refreshes code size, commits and languages per repository in
data/project-stats.json, and hands both to generate_works.py, which draws Selected Work
(assets/plates/work) and the Archive (assets/plates/archive).

Nothing is self-reported: every number is from the GitHub API, from a request the runner made,
or quoted from that project's own README.

Environment: GH_TOKEN (the GH_CONTRIB_PAT the other workflows use) for the repository stats; if
the API is unavailable the last stats saved in data/project-stats.json are used.
FLEET_FIXTURE=<history.json> renders a saved history without making requests; FLEET_NO_SAVE=1
checks live but leaves the data files alone.

Never-fail contract: this script always exits 0. Any problem is logged to stderr and files are
only written after a successful render.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_works  # noqa: E402

LOGIN = os.environ.get("GH_LOGIN", "kartikeyajay2006")
TOKEN = os.environ.get("GH_TOKEN", "")
HISTORY_PATH = os.environ.get("HISTORY_PATH", "data/fleet-history.json")
STATS_PATH = os.environ.get("STATS_PATH", "data/project-stats.json")
FIXTURE = os.environ.get("FLEET_FIXTURE", "")
NO_SAVE = os.environ.get("FLEET_NO_SAVE", "") == "1"

TZ = timezone(timedelta(hours=5, minutes=30))
TZ_NAME = "IST"
CADENCE_H = 3
KEEP_RUNS = 240          # 30 days at one run every 3 hours
SLOW_MS = 3000
UA = "Mozilla/5.0 (compatible; fleet-status-check/1.0)"


# Public deployments only. Two are left out on purpose until they are public
# again: Weather-App (Vercel answers with its login page) and
# ai-image-classifier (Streamlit answers with a sign-in page).
DEPLOYMENTS = [
    {"id": "neyvro", "name": "NEYVRO", "url": "https://neyvro.ai/"},
    {"id": "kovidam", "name": "Kovidam", "url": "https://kovidam.co.in/"},
    {"id": "jky-radar", "name": "JKY-Radar", "url": "https://jky-radar.onrender.com/",
     "health": "https://jky-radar.onrender.com/api/v1/health", "sleeps": True},
    {"id": "shopkart", "name": "ShopKart", "url": "https://shopkart-black-one.vercel.app/",
     "health": "https://shopkart-black-one.vercel.app/api/health"},
    {"id": "chakraview", "name": "Chakraview", "url": "https://multi-layer-orchestation.vercel.app/"},
    {"id": "evidence", "name": "Multimodal Evidence Console", "url": "https://frontend-sigma-murex-82.vercel.app/"},
    {"id": "gitveda", "name": "GitVeda", "url": "https://git-veda-phi.vercel.app/"},
    {"id": "jky-terminal", "name": "JKY Terminal · site", "url": "https://kartikeyajay2006.github.io/jky-terminal/"},
    {"id": "agentra", "name": "Agentra", "url": "https://agentra-website-chi.vercel.app/"},
    {"id": "bloodconnect", "name": "BloodConnect", "url": "https://blood-group-donor-two.vercel.app/"},
    {"id": "club-ideas", "name": "AI-ML Club · project ideas", "url": "https://projectideas-ai-ml.vercel.app/"},
    {"id": "portfolio", "name": "Portfolio", "url": "https://kartikeya-ai.agentpur.workers.dev/"},
    {"id": "student-dost", "name": "Student-Dost", "url": "https://student-dost.vercel.app/"},
    {"id": "soundboard", "name": "SoundBoard", "url": "https://soundboard-six-phi.vercel.app/"},
]



# ------------------------------------------------------------------ checks
def fetch(url, timeout):
    """GET url following redirects. Returns (code, final_url, ms, body or None, error)."""
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,application/json;q=0.9,*/*;q=0.8"})
    t0 = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read(65536)
            return resp.status, resp.geturl(), int((time.monotonic() - t0) * 1000), body, None
    except urllib.error.HTTPError as e:
        return e.code, e.geturl() if hasattr(e, "geturl") else url, int((time.monotonic() - t0) * 1000), None, f"HTTP {e.code}"
    except Exception as e:  # noqa: BLE001  (timeouts, DNS, TLS, resets)
        return 0, url, int((time.monotonic() - t0) * 1000), None, type(e).__name__


def login_wall(original, final):
    """A deployment that redirects visitors to a sign-in page is not up for them."""
    o, f = urllib.parse.urlparse(original), urllib.parse.urlparse(final)
    path = (f.path + "?" + f.query).lower()
    if any(k in path for k in ("/login", "/signin", "/sign-in", "/sso", "/-/login")):
        return True
    return o.hostname != f.hostname and (f.hostname or "").endswith(("vercel.com", "streamlit.io", "share.streamlit.io"))


def read_health(body):
    """Pull api/db/version out of a JSON health payload, whatever its exact shape."""
    try:
        data = json.loads(body.decode("utf-8", "replace"))
    except Exception:  # noqa: BLE001
        return None
    flat = {}

    def walk(node):
        if isinstance(node, dict):
            for k, v in node.items():
                if isinstance(v, (dict, list)):
                    walk(v)
                else:
                    flat.setdefault(k.lower(), v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    walk(data)
    good = {"ok", "up", "pass", "passing", "healthy", "connected", "ready", "true"}
    api = None
    if "status" in flat:
        api = str(flat["status"]).lower() in good
    elif "success" in flat:
        api = flat["success"] is True
    db = None
    for k in ("db", "database", "mongo", "mongodb", "postgres"):
        if k in flat:
            db = str(flat[k]).lower() in good
            break
    ver = flat.get("engineversion") or flat.get("version")
    return {"api": api, "db": db, "ver": str(ver)[:16] if ver else None}


def check(dep):
    timeout = 90 if dep.get("sleeps") else 30
    t_start = time.monotonic()
    code, final, ms, _, err = fetch(dep["url"], timeout)
    # One quick retry so a single dropped packet does not paint a red bar. Free-tier hosts
    # that sleep can refuse requests (503) for a while as they wake, so they get patient
    # retries; when only a retry answers, the visitor would have waited that whole time.
    woke_page = False
    for wait in ((10, 20, 30) if dep.get("sleeps") else (5,)):
        if not err and 200 <= code < 400 and not login_wall(dep["url"], final):
            break
        woke_page = True
        time.sleep(wait)
        code, final, ms, _, err = fetch(dep["url"], timeout)
    out = {"code": code, "ms": ms}
    page_ok = not err and 200 <= code < 400 and not login_wall(dep["url"], final)
    if not page_ok:
        out["s"] = "down"
        out["why"] = "login wall" if (not err and login_wall(dep["url"], final)) else (err or f"HTTP {code}")
        return dep["id"], out
    out["s"] = "up" if ms < SLOW_MS else "slow"
    if woke_page and dep.get("sleeps"):
        out["s"] = "slow"
        out["ms"] = int((time.monotonic() - t_start) * 1000)
        out["why"] = "woke on retry"
    if dep.get("health"):
        # Serverless APIs can fail their first call while a cold instance connects to its
        # database. Retry once; if only the retry answers, a first visitor would have seen
        # the error, so the deployment counts as COLD rather than UP.
        woke = False
        for attempt in range(2):
            hcode, _, _, body, herr = fetch(dep["health"], timeout)
            health = read_health(body) if (body and 200 <= hcode < 300) else None
            healthy = bool(health and health["api"] is not False and health["db"] is not False)
            if healthy or attempt == 1:
                break
            woke = True
            time.sleep(5)
        out["api"] = bool(health and health["api"] is not False)
        out["db"] = None if not health else health["db"]
        if health and health.get("ver"):
            out["ver"] = health["ver"]
        if not out["api"] or out["db"] is False:
            out["s"] = "partial"
            out["why"] = herr or ("database" if out["db"] is False else "health check")
        elif woke:
            out["s"] = "slow"
            out["why"] = "API answered on retry"
    return dep["id"], out


def run_checks():
    with ThreadPoolExecutor(max_workers=8) as pool:
        return dict(pool.map(check, DEPLOYMENTS))


# ------------------------------------------------------------------ history
def load_history(path):
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        runs = data.get("runs", [])
        return runs if isinstance(runs, list) else []
    except FileNotFoundError:
        return []


def save_history(path, runs):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"version": 1, "cadence_hours": CADENCE_H, "runs": runs[-KEEP_RUNS:]}, f, indent=1)
        f.write("\n")


# ------------------------------------------------------------------ the drawing set
# Seven flagship systems. Each sheet redraws the "how it works" flow from that
# repository's own README (its mermaid diagrams and "in one minute" sections,
# distilled to the main path), so nothing on a sheet is invented: pitch, nodes, stack
# and the proof figure come from the README, sizes, commits and languages from the
# GitHub API, status from the health checks above.

# node: (id, column, row, title, subtitle). Rows: 0 top, 1 bottom, 0.5 between.
ROSTER = [
    {"repo": "Sovereign-On_Premise-Agentic-AI-Workbench", "slug": "01-aegis", "name": "AEGIS", "domain": "agentic",
     "cls": "AGENTIC · AIR-GAPPED", "fleet": None, "live": None,
     "proof": "31 / 31 ATTACKS HELD", "tests": 1211,
     "pitch": "Answers your plant can prove: an air-gapped AI workbench for regulated work.",
     "stack": ["FastAPI", "Next.js", "Ollama", "SQLite"],
     "nodes": [("in", 0, 0.5, "Scanned report", "question · PDF"), ("llm", 1, 0, "Ollama", "loopback only"),
               ("reg", 1, 1, "Formula registry", "21 clause-cited"), ("chk", 2, 0.5, "Claim check", "claims traced"),
               ("hum", 3, 0.5, "Human sign-off", "two signatures"), ("rec", 4, 0.5, "Signed record", "verify offline")],
     "edges": [("in", "llm"), ("in", "reg"), ("llm", "chk"), ("reg", "chk"), ("chk", "hum"), ("hum", "rec")]},
    {"repo": "jky-terminal", "slug": "02-jky-terminal", "name": "JKY Terminal", "domain": "tools",
     "cls": "DEVELOPER TOOL · DESKTOP", "fleet": "jky-terminal", "live": "https://kartikeyajay2006.github.io/jky-terminal/",
     "proof": "3,639 TESTS", "tests": 3639,
     "pitch": "The local-first terminal that keeps shells alive and asks before it acts.",
     "stack": ["Rust", "Tauri", "React", "xterm.js"],
     "nodes": [("win", 0, 0.5, "Window", "React · xterm.js"), ("ipc", 1, 0.5, "Pinned IPC", "123 commands"),
               ("core", 2, 0.5, "Rust core", "22 crates"), ("sup", 3, 0, "Supervisor", "outlives window"),
               ("par", 3, 1, "Parsers", "8 · no model"), ("sh", 4, 0, "Your shell", "real PTY"),
               ("pan", 4, 1, "Panels", "under the output")],
     "edges": [("win", "ipc"), ("ipc", "core"), ("core", "sup"), ("core", "par"), ("sup", "sh"), ("par", "pan")]},
    {"repo": "JKY-Radar", "slug": "03-jky-radar", "name": "JKY-Radar", "domain": "tools",
     "cls": "DEVELOPER TOOL · API CONTRACTS", "fleet": "jky-radar", "live": "https://jky-radar.onrender.com",
     "proof": "157 RULES · 558 TESTS", "tests": 558,
     "pitch": "Know what breaks before you ship: API contract diffs with a release gate.",
     "stack": ["Node.js", "Express", "MongoDB", "React"],
     "nodes": [("two", 0, 0.5, "Two versions", "7 formats"), ("parse", 1, 0.5, "Parse safely", "normalised"),
               ("match", 2, 0.5, "Match", "paths · fields"), ("cls", 3, 0.5, "Classify", "157 rules"),
               ("gate", 4, 0, "Gate", "pass · block"), ("imp", 4, 1, "Impact", "teams affected")],
     "edges": [("two", "parse"), ("parse", "match"), ("match", "cls"), ("cls", "gate"), ("gate", "imp")]},
    {"repo": "Agent_that_act-Hackathon", "slug": "04-forgesre", "name": "ForgeSRE", "domain": "agentic",
     "cls": "AGENTIC · SRE", "fleet": None, "live": None,
     "proof": "17 MCP TOOLS · 79 TESTS", "tests": 79,
     "pitch": "An SRE agent that proves its fix, and stops for a human before a rollback.",
     "stack": ["Python", "MCP", "Docker", "PostgreSQL"],
     "nodes": [("al", 0, 0.5, "Alerts", "firing"), ("inv", 1, 0.5, "Investigate", "metrics · logs"),
               ("prv", 2, 0.5, "Prove", "in the sandbox"), ("rs", 3, 0, "Restart", "autonomous"),
               ("hum", 3, 1, "Human gate", "rollback waits"), ("ver", 4, 0.5, "Verify", "p95 · error rate")],
     "edges": [("al", "inv"), ("inv", "prv"), ("prv", "rs"), ("prv", "hum"), ("rs", "ver"), ("hum", "ver")]},
    {"repo": "Wispr_goa_task", "slug": "05-eraseops", "name": "EraseOps", "domain": "agentic",
     "cls": "AGENTIC · PRIVACY", "fleet": None, "live": None,
     "proof": "ZERO-RESIDUAL RESCAN", "tests": None,
     "pitch": "Delete a customer from every system, and prove it, behind one approved plan.",
     "stack": ["TypeScript", "LangGraph", "PostgreSQL", "MinIO"],
     "nodes": [("g", 0, 0.5, "Goal", "typed or spoken"), ("d", 1, 0.5, "Discovery", "read-only MCP"),
               ("reh", 2, 0, "Rehearsal", "rolled-back txn"), ("bk", 2, 1, "Backup", "verified copy"),
               ("h", 3, 0.5, "Human", "signs plan hash"), ("x", 4, 0.5, "Erase", "+ rescan to zero")],
     "edges": [("g", "d"), ("d", "reh"), ("d", "bk"), ("reh", "h"), ("bk", "h"), ("h", "x")]},
    {"repo": "Multimodal-Data-Management-Pipeline-for-RAG-Ready-Systems", "slug": "06-evidence-console",
     "name": "Evidence Console", "domain": "intel",
     "cls": "INTELLIGENCE · MULTIMODAL RAG", "fleet": "evidence", "live": "https://frontend-sigma-murex-82.vercel.app/",
     "proof": "125+ TESTS", "tests": 125,
     "pitch": "Every answer links to the exact video second or PDF page it came from.",
     "stack": ["FastAPI", "React", "pgvector", "Neo4j"],
     "nodes": [("in", 0, 0.5, "Video · PDF", "+ audio · image"), ("ex", 1, 0.5, "Extract", "Whisper · OCR"),
               ("ln", 2, 0.5, "Cross-link", "resolve entities"), ("pg", 3, 0, "pgvector", "evidence units"),
               ("neo", 3, 1, "Neo4j", "typed relations"), ("ans", 4, 0.5, "Cited answer", "second · page")],
     "edges": [("in", "ex"), ("ex", "ln"), ("ln", "pg"), ("ln", "neo"), ("pg", "ans"), ("neo", "ans")]},
    {"repo": "multi-layer_orchestation", "slug": "07-chakraview", "name": "Chakraview", "domain": "agentic",
     "cls": "AGENT OPS · COMMAND CENTER", "fleet": "chakraview", "live": "https://multi-layer-orchestation.vercel.app/",
     "proof": "CONFIDENCE GATE 0.7", "tests": None,
     "pitch": "Launch many agents at once, watch every step, hold unsure results for a human.",
     "stack": ["Next.js", "Fastify", "SQLite", "WebSockets"],
     "nodes": [("op", 0, 0.5, "Operator", "launches tasks"), ("tg", 1, 0.5, "Task graph", "plan → review"),
               ("log", 2, 0, "Node logs", "per-node trace"), ("cf", 2, 1, "Confidence", "below 0.7 waits"),
               ("ws", 3, 0, "Live feed", "WebSockets"), ("q", 3, 1, "Oversight", "approve · reject"),
               ("done", 4, 1, "Completed", "counts only now")],
     "edges": [("op", "tg"), ("tg", "log"), ("tg", "cf"), ("log", "ws"), ("cf", "q"), ("q", "done")]},
]

# The rack: everything else worth opening, one line each.
RACK = [
    {"repo": "JKY-Folder", "name": "JKY-Folder", "domain": "product", "cls": "PRODUCT · APPLICATION DOCUMENTS",
     "pitch": "Students' application documents, with page-cited checklists from instruction PDFs.",
     "stack": ["React", "TypeScript", "Express", "Tesseract"], "fleet": None, "note": "528 TESTS"},
    {"repo": "my-localmcp", "name": "my-localmcp", "domain": "tools", "cls": "DEVELOPER TOOL · MCP SERVER",
     "pitch": "An offline MCP server that gives coding agents fast, deterministic repo context.",
     "stack": ["Python", "SQLite FTS5", "Ollama", "MCP"], "fleet": None, "note": "RUNS OFFLINE"},
    {"repo": "github-ranking", "name": "github-ranking", "domain": "tools", "cls": "DEVELOPER TOOL · SCORING",
     "pitch": "Scores developers and teams out of 100 on what they actually built themselves.",
     "stack": ["Next.js", "TypeScript", "SQLite"], "fleet": None, "note": "PRIVATE INSTANCE"},
    {"repo": "agent--flow", "name": "AgentFlow OS", "domain": "agentic", "cls": "GOVERNANCE · RISK TIERS",
     "pitch": "Risk-tiered human approval across support, HR, finance, sales and IT-ops agents.",
     "stack": ["Next.js", "FastAPI", "PostgreSQL", "Redis"], "fleet": None, "note": None},
    {"repo": "Multimodel-governance-B2A", "name": "B2A Governance", "domain": "agentic", "cls": "GOVERNANCE · AUDIT",
     "pitch": "Every agent action checked against policy, billed and hash-chained into an audit log.",
     "stack": ["FastAPI", "SQLAlchemy", "PostgreSQL", "Prometheus"], "fleet": None, "note": None},
    {"repo": "RL-model-Negotiation", "name": "DealForge", "domain": "intel", "cls": "ML · REINFORCEMENT LEARNING",
     "pitch": "An RL environment where a buyer agent learns to close good, fair, low-risk deals.",
     "stack": ["Python", "TRL PPO", "Qwen2.5", "OpenEnv"], "fleet": None, "note": None},
    {"repo": "GitVeda", "name": "GitVeda", "domain": "product", "cls": "PRODUCT · LEARN GIT",
     "pitch": "Learn Git by playing it: 30 levels in a simulated in-browser Git terminal.",
     "stack": ["React", "Vite", "Firebase", "OpenAI"], "fleet": "gitveda", "note": None},
    {"repo": "AI-Businesses", "name": "AI Merchant Copilot", "domain": "intel", "cls": "AI PRODUCT · RETAIL",
     "pitch": "A shop assistant for India's small merchants: stock, sales, khata, forecasts.",
     "stack": ["React", "FastAPI", "GPT-4o-mini", "scikit-learn"], "fleet": None, "note": None},
    {"repo": "AI-Video-Editor", "name": "AI Video Studio", "domain": "intel", "cls": "AI PRODUCT · MEDIA",
     "pitch": "Upload a raw clip, get it back with styled captions timed to the speech.",
     "stack": ["Next.js", "FastAPI", "Whisper", "FFmpeg"], "fleet": None, "note": None},
    {"repo": "Financial-Health-Score", "name": "Financial Health Card", "domain": "intel", "cls": "FINTECH · EXPLAINABLE ML",
     "pitch": "Explainable credit scoring for new-to-credit businesses, on synthetic data.",
     "stack": ["React", "FastAPI", "scikit-learn", "Firebase"], "fleet": None, "note": "PROTOTYPE"},
    {"repo": "Cardano-BlockPhantom", "name": "BlockPhantom", "domain": "product", "cls": "WEB3 · HACKATHON FINALIST",
     "pitch": "Check a wallet before you send it money: risk score, history and a PDF report.",
     "stack": ["FastAPI", "React", "Blockfrost", "Alchemy"], "fleet": None, "note": "FINALIST"},
    {"repo": "2nd-Year-MERN-P_S", "name": "ShopKart", "domain": "product", "cls": "E-COMMERCE · MERN",
     "pitch": "A full-stack store with real orders and stock in MongoDB Atlas.",
     "stack": ["React", "Express", "MongoDB", "Playwright"], "fleet": "shopkart", "note": None},
    {"repo": "codecrafters-shell-java", "name": "jsh", "domain": "tools", "cls": "SYSTEMS · JAVA",
     "pitch": "A POSIX-style Unix shell, written from scratch in about 600 lines of Java.",
     "stack": ["Java", "JLine", "Maven"], "fleet": None, "note": None},
    {"repo": "ai-image-classifier", "name": "AI Image Classifier", "domain": "intel", "cls": "COMPUTER VISION",
     "pitch": "Upload a photo, get the top-3 ImageNet guesses with confidence in about a second.",
     "stack": ["Python", "TensorFlow", "Streamlit"], "fleet": None, "note": None},
    {"repo": "Agentra-Website", "name": "Agentra", "domain": "product", "cls": "WEB · TEAM BUILD",
     "pitch": "A cinematic agency site: motion-driven pages, a 3D showcase, a real lead form.",
     "stack": ["Next.js", "TypeScript", "Framer Motion", "Prisma"], "fleet": "agentra", "note": None},
    {"repo": "blood-group-donor", "name": "BloodConnect", "domain": "product", "cls": "SOCIAL IMPACT · WEB",
     "pitch": "Find blood donors by group and city, with one-tap requests, on a sample API.",
     "stack": ["React", "Vite"], "fleet": "bloodconnect", "note": None},
    {"repo": "project_ideas--AI-ML-CLUB", "name": "AI-ML Club Ideas", "domain": "product", "cls": "COMMUNITY · AI-ML CLUB",
     "pitch": "Six applied-AI project briefs for the club's Applied AI & Product Track.",
     "stack": ["HTML", "CSS"], "fleet": "club-ideas", "note": None},
    {"repo": "kartikeya-portfolio", "name": "JKYVERSE", "domain": "product", "cls": "WEB · PERSONAL SITE",
     "pitch": "My portfolio as a night city in 3D: a building for every day, a landmark for every project.",
     "stack": ["React", "Three.js", "Vite"], "fleet": "portfolio", "note": None,
     "href": "https://kartikeya-ai.agentpur.workers.dev/"},
]

STATS_Q = """{ %s }
fragment F on Repository {
  languages(first: 3, orderBy: {field: SIZE, direction: DESC}) { totalSize edges { size node { name color } } }
  defaultBranchRef { target { ... on Commit { history { totalCount } } } }
}"""


def fetch_stats():
    """Code size, commits and top languages per repo; cached so a run without a token
    (or with the API down) still draws the last known numbers."""
    cached = {}
    try:
        with open(STATS_PATH, encoding="utf-8") as f:
            cached = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        pass
    if not TOKEN or FIXTURE:
        return cached, False
    repos = [p["repo"] for p in ROSTER + RACK]
    fields = " ".join(f'r{i}: repository(owner: "{LOGIN}", name: "{r}") {{ ...F }}' for i, r in enumerate(repos))
    body = json.dumps({"query": STATS_Q % fields}).encode("utf-8")
    req = urllib.request.Request("https://api.github.com/graphql", data=body, method="POST",
                                 headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json",
                                          "User-Agent": f"{LOGIN}-selected-works"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8")).get("data") or {}
    except Exception as e:  # noqa: BLE001
        print(f"WARNING: repository stats unavailable, using the cached ones: {e}", file=sys.stderr)
        return cached, False
    out = {}
    for i, repo in enumerate(repos):
        node = data.get(f"r{i}")
        if not node:
            if repo in cached:
                out[repo] = cached[repo]
            continue
        langs = node.get("languages") or {}
        hist = (((node.get("defaultBranchRef") or {}).get("target") or {}).get("history") or {})
        out[repo] = {
            "bytes": langs.get("totalSize", 0),
            "commits": hist.get("totalCount", 0),
            "langs": [[e["node"]["name"], e["size"], e["node"]["color"] or "#8b949e"] for e in langs.get("edges") or []],
        }
    return out, True


def main():
    try:
        if FIXTURE:
            runs = load_history(FIXTURE)
        else:
            runs = load_history(HISTORY_PATH)
            results = run_checks()
            runs.append({"at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "results": results})
            runs = runs[-KEEP_RUNS:]
            for dep_id, r in results.items():
                print(f"  {dep_id:14s} {r['s']:8s} {r.get('code')} {r.get('ms')} ms {r.get('why', '')}")
        stats, fresh = fetch_stats()
        out = generate_works.build_all(runs, stats, ROSTER, RACK)
    except Exception as e:  # noqa: BLE001
        print(f"WARNING: selected works failed, leaving existing files untouched: {e}", file=sys.stderr)
        return 0
    try:
        count = 0
        for folder, files in out.items():
            os.makedirs(folder, exist_ok=True)
            for name, svg in files.items():
                with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
                    f.write(svg)
                count += 1
        if not FIXTURE and not NO_SAVE:
            save_history(HISTORY_PATH, runs)
            if fresh:
                with open(STATS_PATH, "w", encoding="utf-8") as f:
                    json.dump(stats, f, indent=1, sort_keys=True)
                    f.write("\n")
        print(f"Wrote {count} files to {', '.join(out)}")
    except Exception as e:  # noqa: BLE001
        print(f"WARNING: failed to write output files: {e}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
