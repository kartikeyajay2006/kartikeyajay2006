#!/usr/bin/env python3
"""The toolkit: assets/plates/toolkit.svg and STACK.md.

Nothing here is self-declared: every tool on the plate was found in the manifests of my public
repositories -- package.json, requirements*.txt, pyproject.toml, Pipfile, Cargo.toml, pom.xml,
build.gradle, compose files, Dockerfiles, GitHub Actions workflows, and the service settings in each
repository's committed .env.example. A tool that no public repository uses does not appear.

The plate (generate_toolkit.py) is set like a type specimen: six rows from the interface down to
delivery, each tool's size set by how many repositories use it, with that count beside it. Then each
flagship in turn takes the light, and only the tools that repository really uses stay lit. Under the
rows, the languages by bytes of code.

STACK.md lists every tool with the repositories it was found in, so any word on the plate can be checked.

Environment: GH_TOKEN (the GH_CONTRIB_PAT the other workflows use). Without it, or if GitHub is
unreachable, the last scan saved in data/stack.json is drawn again. STACK_FIXTURE=1 draws from
data/stack.json without scanning.

Never-fail contract: this script always exits 0, and writes files only after a successful render.
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

LOGIN = os.environ.get("GH_LOGIN", "kartikeyajay2006")
TOKEN = os.environ.get("GH_TOKEN", "")
FIXTURE = os.environ.get("STACK_FIXTURE", "") == "1"
DATA_PATH = os.environ.get("STACK_DATA", "data/stack.json")
SVG_PATH = os.environ.get("STACK_SVG", "assets/plates/toolkit.svg")
MD_PATH = os.environ.get("STACK_MD", "STACK.md")
TZ = timezone(timedelta(hours=5, minutes=30))
UA = f"{LOGIN}-toolkit"

SKIP_DIRS = ("node_modules/", "vendor/", "venv/", ".venv/", "dist/", "build/", "site-packages/", ".next/",
             "target/", "__pycache__/", "third_party/", "examples/node_modules")
MANIFEST = re.compile(r"(^|/)(package\.json|requirements[^/]*\.txt|pyproject\.toml|Pipfile|setup\.py|Cargo\.toml|"
                      r"pom\.xml|build\.gradle(\.kts)?|(docker-)?compose[^/]*\.ya?ml|Dockerfile[^/]*|go\.mod|"
                      r"render\.yaml|vercel\.json|\.env(\.[\w-]+)?\.(example|sample|template)|env\.example)$")
MAX_FILES = 30

# ------------------------------------------------------------------ the catalogue
# layer -> [(tool, [dependency names]...)]. Names are matched exactly against the
# dependencies a manifest declares (lower-cased, extras and versions stripped), or
# with a trailing * as a prefix. "img:" matches a compose/Docker image, "file:" a
# file anywhere in the tree.
LAYERS = [
    ("INTERFACE", "What people touch", [
        ("React", ["react"]), ("Next.js", ["next"]), ("Vite", ["vite"]),
        ("Tailwind CSS", ["tailwindcss", "@tailwindcss/*"]), ("Three.js", ["three", "@react-three/fiber"]),
        ("Framer Motion", ["framer-motion", "motion"]), ("Tauri", ["@tauri-apps/api", "tauri"]),
        ("xterm.js", ["@xterm/xterm", "xterm"]), ("Streamlit", ["streamlit"]),
        ("TanStack Query", ["@tanstack/react-query"]), ("Recharts", ["recharts"]), ("D3", ["d3"]),
        ("Radix UI", ["@radix-ui/*"]), ("CodeMirror", ["@codemirror/*", "codemirror"]),
    ]),
    ("BACKEND", "APIs and services", [
        ("FastAPI", ["fastapi"]), ("Express", ["express"]), ("Fastify", ["fastify"]), ("Flask", ["flask"]),
        ("SQLAlchemy", ["sqlalchemy"]), ("Pydantic", ["pydantic"]), ("Prisma", ["prisma", "@prisma/client"]),
        ("GraphQL", ["graphql", "strawberry-graphql", "@apollo/server"]), ("Zod", ["zod"]),
        ("WebSockets", ["ws", "websockets", "socket.io", "@fastify/websocket"]), ("Tokio", ["tokio"]),
        ("Celery", ["celery"]),
    ]),
    ("AGENTS", "LLMs, tools, agent loops", [
        ("OpenAI", ["openai"]), ("Anthropic", ["anthropic", "@anthropic-ai/sdk", "env:anthropic*"]),
        ("LangGraph", ["langgraph", "@langchain/langgraph"]),
        ("LangChain", ["langchain", "langchain-*", "@langchain/core", "@langchain/openai", "@langchain/community"]),
        ("MCP", ["mcp", "fastmcp", "@modelcontextprotocol/sdk"]), ("Ollama", ["ollama", "env:ollama*", "img:ollama/*"]),
        ("Groq", ["groq", "groq-sdk", "env:groq*"]), ("Gemini", ["google-generativeai", "google-genai", "@google/generative-ai"]),
        ("LiteLLM", ["litellm"]),
    ]),
    ("MODELS", "Learning, vision, speech", [
        ("PyTorch", ["torch"]), ("TensorFlow", ["tensorflow", "tensorflow-cpu"]),
        ("scikit-learn", ["scikit-learn", "sklearn"]), ("Transformers", ["transformers"]), ("TRL", ["trl"]),
        ("NumPy", ["numpy"]), ("pandas", ["pandas"]), ("OpenCV", ["opencv-python", "opencv-python-headless"]),
        ("Whisper", ["openai-whisper", "faster-whisper"]), ("Tesseract", ["pytesseract", "tesseract.js"]),
        ("Sentence Transformers", ["sentence-transformers"]), ("spaCy", ["spacy"]), ("XGBoost", ["xgboost"]),
        ("Matplotlib", ["matplotlib"]),
    ]),
    ("DATA", "Where state lives", [
        ("PostgreSQL", ["psycopg", "psycopg2", "psycopg2-binary", "asyncpg", "pg", "postgres", "pgvector", "env-val:postgres",
                        "img:postgres", "img:pgvector/*", "img:ankane/pgvector"]),
        ("SQLite", ["better-sqlite3", "sqlite3", "aiosqlite", "rusqlite", "sql.js", "sqlx", "env-val:sqlite"]),
        ("MongoDB", ["mongoose", "mongodb", "pymongo", "motor", "env-val:mongodb"]),
        ("Redis", ["redis", "ioredis", "img:redis", "env:redis*", "env-val:redis"]),
        ("Qdrant", ["qdrant-client", "@qdrant/js-client-rest", "img:qdrant/*", "env:qdrant*"]),
        ("Neo4j", ["neo4j", "neo4j-driver", "img:neo4j", "env:neo4j*"]),
        ("MinIO", ["minio", "img:minio/*", "img:bitnami/minio", "env:minio*"]),
        ("Firebase", ["firebase", "firebase-admin"]), ("Supabase", ["@supabase/supabase-js", "supabase"]),
        ("Kafka", ["kafkajs", "confluent-kafka", "aiokafka", "img:bitnami/kafka", "img:confluentinc/*"]),
    ]),
    ("DELIVERY", "Ship, test and watch", [
        ("Docker", ["file:Dockerfile", "file:compose"]), ("GitHub Actions", ["file:.github/workflows/"]),
        ("Playwright", ["playwright", "@playwright/test", "pytest-playwright"]), ("Vitest", ["vitest"]),
        ("Jest", ["jest"]), ("pytest", ["pytest"]), ("Prometheus", ["prometheus-client", "prom-client",
                                                                     "img:prom/prometheus"]),
        ("Vercel", ["file:vercel.json"]), ("Render", ["file:render.yaml"]), ("ESLint", ["eslint"]),
    ]),
]

# The flagships the trace walks through, in the order of section 04.
TRACE = [("AEGIS", "Sovereign-On_Premise-Agentic-AI-Workbench"), ("JKY Terminal", "jky-terminal"),
         ("JKY-Radar", "JKY-Radar"), ("ForgeSRE", "Agent_that_act-Hackathon"), ("EraseOps", "Wispr_goa_task"),
         ("Evidence Console", "Multimodal-Data-Management-Pipeline-for-RAG-Ready-Systems"),
         ("Chakraview", "multi-layer_orchestation")]

LANG_SKIP = {"Jupyter Notebook", "Dockerfile", "Makefile", "Procfile", "Batchfile", "PowerShell"}


# ------------------------------------------------------------------ scanning
def api(path):
    req = urllib.request.Request(f"https://api.github.com{path}", headers={
        "Authorization": f"bearer {TOKEN}", "Accept": "application/vnd.github+json", "User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def raw(repo, branch, path):
    url = (f"https://raw.githubusercontent.com/{LOGIN}/{urllib.parse.quote(repo)}/{urllib.parse.quote(branch)}/"
           f"{urllib.parse.quote(path)}")
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.read(400_000).decode("utf-8", "replace")
    except Exception:  # noqa: BLE001
        return ""


def norm(name):
    name = name.strip().strip("\"'").lower()
    name = re.split(r"[\s\[<>=!~;@(,]", name, maxsplit=1)[0] if not name.startswith("@") else \
        re.split(r"[\s\[<>=!~;(,]", name, maxsplit=1)[0]
    return name.replace("_", "-")


def deps_of(path, text):
    """Dependency names a manifest declares, plus images for compose/Docker files."""
    base = path.rsplit("/", 1)[-1]
    out, images = set(), set()
    try:
        if base == "package.json":
            data = json.loads(text)
            for key in ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies"):
                out.update(k.lower() for k in (data.get(key) or {}))
        elif base.startswith("requirements") or base == "Pipfile":
            for line in text.splitlines():
                line = line.split("#", 1)[0].strip()
                if line and not line.startswith(("-", "[", "http")):
                    out.add(norm(line))
        elif base == "pyproject.toml" or base == "setup.py":
            for m in re.finditer(r"""["']([A-Za-z0-9_.\-]+)(\[[^\]]*\])?\s*([<>=!~;].*?)?["']""", text):
                out.add(norm(m.group(1)))
            for m in re.finditer(r"^\s*([A-Za-z0-9_.\-]+)\s*=", text, re.M):
                out.add(norm(m.group(1)))
        elif base == "Cargo.toml":
            for m in re.finditer(r"^\s*([A-Za-z0-9_\-]+)\s*=", text, re.M):
                out.add(norm(m.group(1)))
        elif base == "pom.xml":
            out.update(m.group(1).lower() for m in re.finditer(r"<artifactId>([^<]+)</artifactId>", text))
        elif base.startswith("build.gradle"):
            out.update(m.group(1).lower() for m in re.finditer(r"['\"][\w.\-]+:([\w.\-]+):", text))
        elif "env" in base and base.endswith(("example", "sample", "template")):
            # the services a project is wired to, from its committed example config
            for line in text.splitlines():
                m = re.match(r"\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)", line)
                if not m:
                    continue
                out.add("env:" + m.group(1).lower().replace("_", "-"))
                val = m.group(2).lower()
                for scheme in ("sqlite", "postgres", "mongodb", "redis", "neo4j", "bolt"):
                    if scheme + ":" in val or scheme + "+" in val:
                        out.add("env-val:" + scheme)
        elif base.startswith(("docker-compose", "compose")) or base.startswith("Dockerfile"):
            for m in re.finditer(r"(?:image:|FROM)\s+[\"']?([\w./\-]+)", text):
                images.add(m.group(1).lower().split(":")[0].replace("docker.io/", "").replace("library/", ""))
    except Exception:  # noqa: BLE001  (a malformed manifest just contributes nothing)
        pass
    return out, images


def matches(rule, deps, images, paths):
    if rule.startswith("file:"):
        frag = rule[5:]
        if frag == "Dockerfile":
            return any(p.rsplit("/", 1)[-1].startswith("Dockerfile") for p in paths)
        if frag == "compose":
            return any(re.search(r"(^|/)(docker-)?compose[^/]*\.ya?ml$", p) for p in paths)
        if frag.endswith("/"):
            return any(p.startswith(frag) for p in paths)
        return any(p == frag or p.endswith("/" + frag) for p in paths)
    if rule.startswith("img:"):
        pat = rule[4:]
        return any(i == pat or (pat.endswith("*") and i.startswith(pat[:-1])) or i.endswith("/" + pat)
                   for i in images)
    if rule.endswith("*"):
        return any(d.startswith(rule[:-1]) for d in deps)
    return rule in deps


def scan_repo(repo):
    name, branch = repo["name"], repo.get("default_branch") or "main"
    tree = api(f"/repos/{LOGIN}/{urllib.parse.quote(name)}/git/trees/{urllib.parse.quote(branch)}?recursive=1")
    paths = [t["path"] for t in tree.get("tree", []) if t.get("type") == "blob"]
    paths = [p for p in paths if not any(s in p + "/" for s in SKIP_DIRS)]
    mans = [p for p in paths if MANIFEST.search(p)]
    mans.sort(key=lambda p: (p.count("/"), p))
    deps, images = set(), set()
    for p in mans[:MAX_FILES]:
        if p.endswith(("render.yaml", "vercel.json")) or "/fixtures/" in p or "/test" in p:
            continue
        d, i = deps_of(p, raw(name, branch, p))
        deps |= d
        images |= i
    tools = []
    for layer, _, catalogue in LAYERS:
        for tool, rules in catalogue:
            if any(matches(r, deps, images, paths) for r in rules):
                tools.append(tool)
    langs = api(f"/repos/{LOGIN}/{urllib.parse.quote(name)}/languages")
    return name, {"tools": tools, "manifests": len(mans[:MAX_FILES]), "langs": langs}


def scan():
    repos = []
    page = 1
    while True:
        batch = api(f"/users/{LOGIN}/repos?type=owner&per_page=100&page={page}")
        repos += [r for r in batch if not r.get("fork") and not r.get("private") and not r.get("archived")]
        if len(batch) < 100:
            break
        page += 1
    results = {}
    with ThreadPoolExecutor(max_workers=6) as pool:
        for name, res in pool.map(lambda r: _safe(scan_repo, r), repos):
            if name:
                results[name] = res
    return {"at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "repos": results}


def _safe(fn, repo):
    for attempt in range(2):
        try:
            return fn(repo)
        except Exception as e:  # noqa: BLE001
            if attempt:
                print(f"WARNING: could not scan {repo.get('name')}: {e}", file=sys.stderr)
            time.sleep(2)
    return None, None


# ------------------------------------------------------------------ model
def model(data):
    repos = data["repos"]
    used = {}
    for name, r in repos.items():
        for t in r["tools"]:
            used.setdefault(t, []).append(name)
    layers = []
    for layer, sub, catalogue in LAYERS:
        tools = [(t, sorted(used[t], key=str.lower)) for t, _ in catalogue if t in used]
        tools.sort(key=lambda x: (-len(x[1]), x[0].lower()))
        layers.append((layer, sub, tools))
    langs = {}
    for r in repos.values():
        for lang, b in (r.get("langs") or {}).items():
            if lang not in LANG_SKIP:
                langs[lang] = langs.get(lang, 0) + b
    return layers, sorted(langs.items(), key=lambda x: -x[1]), used


def tier(n):
    return "core" if n >= 5 else ("working" if n >= 2 else "explored")


# ------------------------------------------------------------------ drawing
def draw(data):
    """The toolkit plate (generate_toolkit.py): a type specimen of the scan, with the flagship spotlight."""
    import generate_toolkit
    layers, langs, _ = model(data)
    return generate_toolkit.draw(layers, langs, data, TRACE)


def markdown(data):
    layers, langs, _ = model(data)
    at = datetime.fromisoformat(data["at"].replace("Z", "+00:00")).astimezone(TZ)
    lines = ["# Stack DNA: where each tool is used", "",
             f"Generated by `scripts/generate_stack.py` from the manifests of {len(data['repos'])} public repositories "
             f"(scanned {at.strftime('%-d %b %Y, %H:%M')} IST). A tool is listed only if a repository's own "
             "package.json, requirements, pyproject, Cargo, Maven/Gradle, compose file, Dockerfile, workflow or "
             "committed .env.example uses it.",
             "", "**Tiers:** core = 5 or more repositories · working = 2 to 4 · explored = 1.", ""]
    for layer, sub, tools in layers:
        if not tools:
            continue
        lines += [f"## {layer.title()} — {sub}", "", "| Tool | Repos | Tier | Used in |", "|:--|--:|:--|:--|"]
        for t, repos in tools:
            links = ", ".join(f"[{r}](https://github.com/{LOGIN}/{r})" for r in repos)
            lines.append(f"| {t} | {len(repos)} | {tier(len(repos))} | {links} |")
        lines.append("")
    total = sum(b for _, b in langs) or 1
    lines += ["## Foundation — languages by bytes of code", "", "| Language | Share |", "|:--|--:|"]
    lines += [f"| {k} | {100 * v / total:.1f}% |" for k, v in langs[:10]]
    return "\n".join(lines) + "\n"


def main():
    data = None
    try:
        with open(DATA_PATH, encoding="utf-8") as f:
            cached = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        cached = None
    fresh = False
    if TOKEN and not FIXTURE:
        try:
            data = scan()
            if len(data["repos"]) < 5:
                raise RuntimeError(f"only {len(data['repos'])} repositories scanned")
            fresh = True
        except Exception as e:  # noqa: BLE001
            print(f"WARNING: scan failed, drawing the last saved scan: {e}", file=sys.stderr)
            data = None
    data = data or cached
    if not data:
        print("WARNING: no scan and no saved scan; nothing drawn.", file=sys.stderr)
        return 0
    try:
        svg, (nr, nt, nm) = draw(data)
        md = markdown(data)
    except Exception as e:  # noqa: BLE001
        print(f"WARNING: stack drawing failed, leaving files untouched: {e}", file=sys.stderr)
        return 0
    try:
        os.makedirs(os.path.dirname(SVG_PATH) or ".", exist_ok=True)
        with open(SVG_PATH, "w", encoding="utf-8") as f:
            f.write(svg)
        with open(MD_PATH, "w", encoding="utf-8") as f:
            f.write(md)
        if fresh:
            os.makedirs(os.path.dirname(DATA_PATH) or ".", exist_ok=True)
            with open(DATA_PATH, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=1, sort_keys=True)
                f.write("\n")
        print(f"Stack DNA: {nt} tools across {nr} repos from {nm} manifests -> {SVG_PATH}, {MD_PATH}")
    except Exception as e:  # noqa: BLE001
        print(f"WARNING: failed to write output files: {e}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
