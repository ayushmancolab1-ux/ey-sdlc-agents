#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Map an unfamiliar repository for onboarding.

Language breakdown, directory tree, entry points, build and test commands, frameworks, and an
internal module dependency graph (Mermaid), rendered as a REPO_MAP.md draft.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _ey_common as ey  # noqa: E402

TOOL, VERSION = "ey-repo-map", "1.0.0"
EPILOG = """examples:
  python3 scripts/repo_map.py --path .                          # REPO_MAP.md draft to stdout
  python3 scripts/repo_map.py --path . --format json            # modules, edges, entry points, commands
  python3 scripts/repo_map.py --path . --depth 2 --max-nodes 30
  python3 scripts/repo_map.py --path . --save                   # also writes docs/sdlc/REPO_MAP.md

--save writes the report to .ey-agents/reports/ey-repo-map/ AND the markdown map to
<paths.docs>/REPO_MAP.md under --path (default docs/sdlc/REPO_MAP.md).

exit codes: 0 ok, 1 findings at/above --fail-on, 2 usage error
"""

LANGUAGES = {
    ".py": "Python", ".java": "Java", ".kt": "Kotlin", ".kts": "Kotlin", ".scala": "Scala", ".groovy": "Groovy",
    ".gradle": "Groovy", ".js": "JavaScript", ".jsx": "JavaScript", ".mjs": "JavaScript", ".cjs": "JavaScript",
    ".ts": "TypeScript", ".tsx": "TypeScript", ".vue": "Vue", ".cs": "C#", ".go": "Go", ".rb": "Ruby",
    ".php": "PHP", ".rs": "Rust", ".swift": "Swift", ".c": "C", ".h": "C", ".cpp": "C++", ".cc": "C++",
    ".hpp": "C++", ".cls": "Apex", ".trigger": "Apex", ".html": "HTML", ".htm": "HTML", ".css": "CSS",
    ".scss": "CSS", ".less": "CSS", ".sql": "SQL", ".sh": "Shell", ".bash": "Shell", ".ps1": "PowerShell",
    ".yml": "YAML", ".yaml": "YAML", ".json": "JSON", ".xml": "XML", ".md": "Markdown", ".tf": "Terraform",
}
CODE_EXT = {".py", ".java", ".kt", ".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".vue"}
JS_EXT = (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".vue")
GENERIC_ROOTS = ("src", "lib", "app", "packages", "apps")
JVM_ROOT = re.compile(r"(^|/)src/main/(java|kotlin)$")
MAX_BYTES = 2_000_000

RULES = {
    "EY-MAP-001": "Circular dependency between internal modules",
    "EY-MAP-002": "No test command detected",
}

# --------------------------------------------------------------------------- languages and tree


def languages(root: Path, files: list[str]) -> tuple[list[dict], dict[str, str]]:
    """Files and lines per language; also returns the text of code files (for imports and entry points)."""
    stats: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    texts = {}
    for rel in files:
        ext = Path(rel).suffix.lower()
        lang = LANGUAGES.get(ext) or ("Dockerfile" if Path(rel).name == "Dockerfile" else None)
        if not lang:
            continue
        p = root / rel
        try:
            if p.stat().st_size > MAX_BYTES:
                continue
            data = p.read_bytes()
        except OSError:
            continue
        if b"\0" in data[:8000]:
            continue
        text = data.decode("utf-8", "replace")
        stats[lang][0] += 1
        stats[lang][1] += text.count("\n") + (1 if text and not text.endswith("\n") else 0)
        if ext in CODE_EXT or ext in (".cs", ".go") or Path(rel).name in ("package.json", "sfdx-project.json"):
            texts[rel] = text
    out = [{"language": k, "files": v[0], "lines": v[1]} for k, v in stats.items()]
    return sorted(out, key=lambda x: (-x["lines"], x["language"])), texts


def tree(files: list[str], depth: int) -> list[dict]:
    """Directories up to `depth` levels with the number of files beneath each."""
    counts: Counter = Counter()
    for rel in files:
        parts = rel.split("/")[:-1]
        for i in range(1, min(len(parts), depth) + 1):
            counts["/".join(parts[:i])] += 1
    return [{"path": d, "depth": d.count("/") + 1, "files": n} for d, n in sorted(counts.items())]


# --------------------------------------------------------------------------- entry points

ENTRY_PATTERNS = [  # (suffix, kind, regex); the first match per file wins
    (".java", "spring-boot-application", re.compile(r"@SpringBootApplication\b")),
    (".kt", "spring-boot-application", re.compile(r"@SpringBootApplication\b")),
    (".java", "java-main", re.compile(r"\bpublic\s+static\s+void\s+main\s*\(")),
    (".kt", "kotlin-main", re.compile(r"^\s*fun\s+main\s*\(", re.M)),
    (".py", "python-main", re.compile(r"^if\s+__name__\s*==\s*['\"]__main__['\"]", re.M)),
    (".cs", "dotnet-main", re.compile(r"\bstatic\s+(?:async\s+)?[\w<>]+\s+Main\s*\(")),
    (".go", "go-main", re.compile(r"^func\s+main\s*\(\s*\)", re.M)),
]


def _line_of(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def entry_points(texts: dict[str, str]) -> list[dict]:
    out = []
    for rel, text in sorted(texts.items()):
        name = rel.rsplit("/", 1)[-1]
        if name == "manage.py":
            out.append({"file": rel, "line": 1, "kind": "django-manage", "detail": "python manage.py runserver"})
            continue
        if name == "Program.cs":
            out.append({"file": rel, "line": 1, "kind": "aspnet-program", "detail": "dotnet run"})
            continue
        if name == "package.json":
            out += _npm_entries(rel, text)
            continue
        if name == "sfdx-project.json":
            dirs = [d.get("path") for d in _json(text).get("packageDirectories") or [] if isinstance(d, dict)]
            out.append({"file": rel, "line": 1, "kind": "salesforce-dx-project",
                        "detail": "package directories: " + (", ".join(str(d) for d in dirs) or "none")})
            continue
        for suffix, kind, rx in ENTRY_PATTERNS:
            m = rx.search(text) if rel.endswith(suffix) else None
            if m:
                out.append({"file": rel, "line": _line_of(text, m.start()), "kind": kind, "detail": ""})
                break
    return out


def _json(text: str) -> dict:
    try:
        data = json.loads(text)
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def _npm_entries(rel: str, text: str) -> list[dict]:
    data, out = _json(text), []
    if isinstance(data.get("main"), str):
        out.append({"file": rel, "line": None, "kind": "npm-main", "detail": data["main"]})
    bins = data.get("bin")
    bins = {data.get("name", "bin"): bins} if isinstance(bins, str) else (bins if isinstance(bins, dict) else {})
    out += [{"file": rel, "line": None, "kind": "npm-bin", "detail": f"{k}: {v}"} for k, v in sorted(bins.items())]
    scripts = data.get("scripts") if isinstance(data.get("scripts"), dict) else {}
    out += [{"file": rel, "line": None, "kind": "npm-script", "detail": f"{k}: {scripts[k]}"}
            for k in ("start", "dev", "serve") if k in scripts]
    return out


# --------------------------------------------------------------------------- commands and frameworks


def _dir(rel: str) -> str:
    return rel.rpartition("/")[0] or "."


def _topmost(manifests: list[str]) -> list[str]:
    """Drop manifests nested under another manifest of the same kind (multi-module builds)."""
    kept: list[str] = []
    for m in sorted(manifests, key=lambda x: (x.count("/"), x)):
        d = _dir(m)
        if not any(k == "." or d == k or d.startswith(k + "/") for k in map(_dir, kept)):
            kept.append(m)
    return kept


def commands(root: Path, files: list[str], texts: dict[str, str]) -> list[dict]:
    names = {f.rsplit("/", 1)[-1] for f in files}
    fileset = set(files)
    out = []

    def add(kind, tool, cmd, source, cwd=None):
        out.append({"kind": kind, "tool": tool, "command": cmd, "cwd": cwd or _dir(source), "source": source})

    def has_sibling(src, name):  # on disk: lockfiles are filtered out of `files` as generated
        return (root / _dir(src) / name).is_file()

    for pom in _topmost([f for f in files if f.endswith("pom.xml")]):
        mvn = "./mvnw" if has_sibling(pom, "mvnw") else "mvn"
        add("build", "maven", f"{mvn} -B package", pom)
        add("test", "maven", f"{mvn} -B test", pom)
    for gr in _topmost([f for f in files if f.rsplit("/", 1)[-1] in ("build.gradle", "build.gradle.kts")]):
        g = "./gradlew" if has_sibling(gr, "gradlew") else "gradle"
        add("build", "gradle", f"{g} build", gr)
        add("test", "gradle", f"{g} test", gr)
    for pj in [f for f in files if f.rsplit("/", 1)[-1] == "package.json"]:
        pm = "pnpm" if has_sibling(pj, "pnpm-lock.yaml") else "yarn" if has_sibling(pj, "yarn.lock") else "npm"
        scripts = _json(texts.get(pj, "")).get("scripts")
        for name in sorted(scripts if isinstance(scripts, dict) else {}):
            kind = ("test" if name.startswith("test") else "build" if name.startswith("build") else
                    "run" if name in ("start", "dev", "serve") else "lint" if name.startswith("lint") else "script")
            add(kind, pm, f"{pm} test" if name == "test" else f"{pm} run {name}", pj)
    py_tests = [f for f in files if re.search(r"(^|/)(test_[^/]*|[^/]*_test)\.py$|(^|/)(pytest\.ini|conftest\.py)$", f)]
    for cfg, marker in (("pyproject.toml", "[tool.pytest"), ("setup.cfg", "[tool:pytest]"), ("tox.ini", "[pytest]")):
        if cfg in fileset and marker in ey.read_text(root / cfg):
            py_tests.append(cfg)
    if py_tests:
        add("test", "pytest", "python -m pytest", sorted(py_tests, key=lambda x: (x.count("/"), x))[0], ".")
    slns = [f for f in files if f.endswith(".sln")]
    for sln in slns:
        add("build", "dotnet", f"dotnet build {sln.rsplit('/', 1)[-1]}", sln)
        add("test", "dotnet", f"dotnet test {sln.rsplit('/', 1)[-1]}", sln)
    if not slns:
        for proj in [f for f in files if f.endswith(".csproj")]:
            add("build", "dotnet", "dotnet build", proj)
            if re.search(r"Microsoft\.NET\.Test\.Sdk|xunit|nunit|MSTest", ey.read_text(root / proj), re.I):
                add("test", "dotnet", "dotnet test", proj)
    if "sfdx-project.json" in names:
        sfp = next(f for f in files if f.rsplit("/", 1)[-1] == "sfdx-project.json")
        dirs = [d.get("path") for d in _json(texts.get(sfp, "")).get("packageDirectories") or []
                if isinstance(d, dict) and d.get("path")] or ["force-app"]
        add("build", "sf", f"sf project deploy validate --source-dir {dirs[0]} --target-org <alias>", sfp)
        add("test", "sf", "sf apex run test --test-level RunLocalTests --wait 10 --target-org <alias>", sfp)
    return out


PY_MANIFESTS = re.compile(r"(^|/)(requirements[^/]*\.txt|pyproject\.toml|Pipfile|setup\.py|setup\.cfg)$")
NPM_FRAMEWORKS = {"react": "react", "@angular/core": "angular", "next": "next", "vue": "vue", "express": "express"}
PY_FRAMEWORKS = ("django", "flask", "fastapi")


def frameworks(root: Path, files: list[str], texts: dict[str, str]) -> list[dict]:
    found: dict[str, str] = {}
    for rel in files:
        name = rel.rsplit("/", 1)[-1]
        if name in ("pom.xml", "build.gradle", "build.gradle.kts"):
            if "org.springframework.boot" in ey.read_text(root / rel):
                found.setdefault("spring-boot", rel)
        elif name == "package.json":
            data = _json(texts.get(rel, ""))
            deps = {**(data.get("devDependencies") or {}), **(data.get("dependencies") or {})}
            for dep, fw in NPM_FRAMEWORKS.items():
                if dep in deps:
                    found.setdefault(fw, rel)
        elif PY_MANIFESTS.search(rel):
            text = ey.read_text(root / rel)
            for fw in PY_FRAMEWORKS:
                if re.search(rf"(?i)(?<![\w.-]){fw}(?![\w.-])", text):
                    found.setdefault(fw, rel)
        elif name.endswith((".csproj", ".sln")):
            found.setdefault(".net", rel)
        elif name == "sfdx-project.json":
            found.setdefault("salesforce-dx", rel)
    return [{"name": k, "source": v} for k, v in sorted(found.items())]


# --------------------------------------------------------------------------- module graph


def source_roots(files: list[str]) -> dict[str, list[str]]:
    """Source root -> code files under it. JVM files go to */src/main/{java,kotlin}; other code goes to the
    deepest src/lib/app/packages/apps directory containing it, else to the repository root ('.')."""
    dirs = {"/".join(f.split("/")[:i]) for f in files for i in range(1, f.count("/") + 1)}
    jvm = sorted((d for d in dirs if JVM_ROOT.search(d)), key=len, reverse=True)
    generic = sorted((d for d in dirs if d.rsplit("/", 1)[-1] in GENERIC_ROOTS), key=len, reverse=True)
    roots: dict[str, list[str]] = defaultdict(list)
    for f in files:
        ext = Path(f).suffix.lower()
        if ext in (".java", ".kt"):
            r = next((r for r in jvm if f.startswith(r + "/")), None)
        elif ext in CODE_EXT and not re.search(r"(^|/)src/(main|test)/", f):
            r = next((r for r in generic if f.startswith(r + "/")), ".")
        else:
            r = None
        if r is not None:
            roots[r].append(f)
    return dict(roots)


def _under(root: str, f: str) -> list[str]:
    return (f if root == "." else f[len(root) + 1:]).split("/")


def assign_modules(roots: dict[str, list[str]]) -> dict[str, str]:
    """File -> module. A module is a top-level directory under the root after skipping single-child chains
    (so src/main/java/com/example/{orders,billing} become two modules)."""
    out = {}
    for root, fs in roots.items():
        parts = [_under(root, f) for f in fs]
        prefix: list[str] = []
        while all(len(p) > len(prefix) + 1 for p in parts) and len({p[len(prefix)] for p in parts}) == 1:
            prefix.append(parts[0][len(prefix)])
        base = "/".join(([] if root == "." else [root]) + prefix)
        for f, p in zip(fs, parts, strict=True):
            sub = p[len(prefix)] if len(p) > len(prefix) + 1 else None
            mod = "/".join(x for x in (base, sub) if x)
            if mod:  # loose files at the repository root (setup.py, manage.py) are not a module
                out[f] = mod
    return out


JS_IMPORT = re.compile(r"""(?:\bfrom\s*|\bimport\s*\(?\s*|\brequire\s*\(\s*)['"](\.{1,2}/[^'"]*)['"]""")
PY_FROM = re.compile(r"^\s*from\s+(\.*[\w.]*)\s+import\s+([\w*, ()]+)", re.M)
PY_IMPORT = re.compile(r"^\s*import\s+([\w.]+(?:\s*,\s*[\w.]+)*)", re.M)
JVM_IMPORT = re.compile(r"^\s*import\s+(?:static\s+)?([\w.]+?)(\.\*)?\s*;?\s*$", re.M)


def _norm(path: str) -> str:
    out: list[str] = []
    for part in path.split("/"):
        if part == "..":
            if out:
                out.pop()
        elif part not in ("", "."):
            out.append(part)
    return "/".join(out)


def imports(f: str, text: str, index: dict[str, str], fileset: set[str]) -> list[str]:
    """Files (or package dirs) that `f` imports, resolved inside the repository."""
    ext = Path(f).suffix.lower()
    targets = []
    if ext in JS_EXT:
        for spec in JS_IMPORT.findall(text):
            base = _norm(_dir(f) + "/" + spec if _dir(f) != "." else spec)
            for cand in [base, *(base + e for e in JS_EXT), *(base + "/index" + e for e in JS_EXT)]:
                if cand in fileset:
                    targets.append(cand)
                    break
    elif ext == ".py":
        pkg = f.split("/")[:-1]
        names = [n for group in PY_IMPORT.findall(text) for n in group.replace(" ", "").split(",")]
        for frm, what in PY_FROM.findall(text):
            dots = len(frm) - len(frm.lstrip("."))
            if dots:
                frm = ".".join([*pkg[: max(0, len(pkg) - dots + 1)], frm.lstrip(".")]).strip(".")
            names.append(frm)
            names += [f"{frm}.{w.strip()}" for w in what.strip("() ").split(",") if w.strip() not in ("", "*")]
        for n in names:
            targets += [index[k] for k in _prefixes("py", n) if k in index][:1]
    elif ext in (".java", ".kt"):
        for fq, _star in JVM_IMPORT.findall(text):
            targets += [index[k] for k in _prefixes("jvm", fq) if k in index][:1]
    return targets


def _prefixes(kind: str, dotted: str) -> list[str]:
    parts = dotted.split(".")
    return [f"{kind}:" + ".".join(parts[:i]) for i in range(len(parts), 0, -1)]


def build_index(roots: dict[str, list[str]]) -> dict[str, str]:
    """Dotted names -> file. Python files are registered under every dotted suffix of their repo path
    (the import base is not known: src/, the repo root, ...); JVM classes and packages relative to their root."""
    index = {}
    for root, fs in roots.items():
        for f in fs:
            if f.endswith(".py"):
                parts = f[:-3].split("/")
                parts = parts[:-1] if parts[-1] == "__init__" else parts
                for i in range(len(parts)):
                    index.setdefault("py:" + ".".join(parts[i:]), f)
            elif f.endswith((".java", ".kt")):
                p = _under(root, f)
                index.setdefault("jvm:" + ".".join(p[:-1] + [Path(p[-1]).stem]), f)
                index.setdefault("jvm:" + ".".join(p[:-1]), f)
    return index


def module_graph(files: list[str], texts: dict[str, str]) -> tuple[Counter, dict[tuple[str, str], int]]:
    roots = source_roots(files)
    mods = assign_modules(roots)
    index = build_index(roots)
    fileset = set(files)
    edges: Counter = Counter()
    for f, m in mods.items():
        for t in imports(f, texts.get(f, ""), index, fileset):
            tm = mods.get(t)
            if tm and tm != m:
                edges[(m, tm)] += 1
    return Counter(mods.values()), dict(edges)


def cycles(nodes: list[str], edges: dict[tuple[str, str], int]) -> list[list[str]]:
    """Strongly connected components with more than one module."""
    adj = defaultdict(set)
    for a, b in edges:
        adj[a].add(b)

    def reach(n):
        seen, stack = set(), [n]
        while stack:
            for nxt in adj[stack.pop()]:
                if nxt not in seen:
                    seen.add(nxt)
                    stack.append(nxt)
        return seen

    r = {n: reach(n) for n in nodes}
    comps = {tuple(sorted(m for m in r[n] if n in r[m] or m == n)) for n in nodes if n in r[n]}
    return [list(c) for c in sorted(comps) if len(c) > 1]


def mermaid(nodes: list[str], edges: dict[tuple[str, str], int]) -> str:
    ids = {n: f"m{i}" for i, n in enumerate(nodes)}
    out = ["graph LR"] + [f'  {ids[n]}["{n.replace(chr(34), "#quot;")}"]' for n in nodes]
    out += [f"  {ids[a]} --> {ids[b]}" for (a, b) in sorted(edges)]
    return "\n".join(out)


# --------------------------------------------------------------------------- markdown


def render(report: dict, lines: list[str], depth: int) -> str:
    a = report["artifacts"]
    md = ey.render_md(report, "Repository map (REPO_MAP.md draft)", lines).rstrip("\n").split("\n")
    md += ["", "## Languages", "", "| Language | Files | Lines |", "|---|---|---|"]
    md += [f"| {x['language']} | {x['files']} | {x['lines']} |" for x in a["languages"]] or ["| none | 0 | 0 |"]
    md += ["", f"## Structure (depth {depth})", ""]
    shown = a["tree"][:150]  # shortcut: tree capped at 150 dirs in markdown; full list is in the JSON
    md += [f"{'  ' * (d['depth'] - 1)}- `{d['path'].rsplit('/', 1)[-1]}/` ({d['files']} files)" for d in shown]
    md += [f"- _…{len(a['tree']) - len(shown)} more directories in the JSON output_"] if len(a["tree"]) > 150 else []
    md += ["", "## Entry points", ""]
    md += [f"- `{e['file']}{':' + str(e['line']) if e['line'] else ''}`: {e['kind']}"
           + (f" ({e['detail']})" if e["detail"] else "") for e in a["entry_points"]] or ["- none detected"]
    md += ["", "## Build and test commands", "", "| Kind | Command | Run in | From |", "|---|---|---|---|"]
    md += [f"| {c['kind']} | `{c['command']}` | `{c['cwd']}` | `{c['source']}` |" for c in a["commands"]] or [
        "| - | none detected | | |"]
    md += ["", "## Frameworks", ""]
    md += [f"- {f['name']} (`{f['source']}`)" for f in a["frameworks"]] or ["- none detected"]
    md += ["", "## Module dependencies", ""]
    if a["truncated"]:
        md += [f"_Showing the {sum(m['in_graph'] for m in a['modules'])} largest of {len(a['modules'])} modules "
               "(--max-nodes); the JSON lists all._", ""]
    md += ["```mermaid", a["mermaid"], "```", ""] if a["modules"] else ["No internal modules detected.", ""]
    md += ["## Open questions for the team", "", "- Which modules are owned by whom?",
           "- Which entry points are deployed, and where?", "- Anything this draft got wrong?"]
    return "\n".join(md) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = ey.build_parser(TOOL, VERSION, __doc__, EPILOG)
    ap.add_argument("--depth", type=int, default=3, help="directory tree depth (default 3)")
    ap.add_argument("--max-nodes", type=int, default=60, help="max modules in the Mermaid graph (default 60)")
    args = ap.parse_args(argv)

    def go() -> int:
        if args.depth < 1 or args.max_nodes < 1:
            raise ey.UsageError("--depth and --max-nodes must be >= 1")
        root = ey.target_root(args)
        profile = ey.load_profile(args, root)
        files = [f for f in ey.iter_files(root, args.include, args.exclude) if not f.startswith(".ey-agents/")]
        langs, texts = languages(root, files)
        sizes, edges = module_graph(files, texts)
        all_nodes = sorted(sizes)
        nodes = sorted(sorted(all_nodes, key=lambda n: (-sizes[n], n))[: args.max_nodes])
        shown_edges = {k: v for k, v in edges.items() if k[0] in nodes and k[1] in nodes}
        cmds = commands(root, files, texts)
        fws = frameworks(root, files, texts)
        entries = entry_points(texts)
        findings, cyc_list = [], cycles(all_nodes, edges)
        for cyc in cyc_list:
            findings.append(ey.finding(f"EY-MAP-001:{'|'.join(cyc)}", "EY-MAP-001", "low",
                                       "Circular dependency between modules: " + " <-> ".join(cyc), cyc[0],
                                       recommendation="Break the cycle by moving shared code into its own module "
                                                      "or inverting one dependency.", confidence="medium",
                                       modules=cyc))
        if files and not any(c["kind"] == "test" for c in cmds):
            findings.append(ey.finding("EY-MAP-002", "EY-MAP-002", "info", RULES["EY-MAP-002"],
                                       recommendation="Ask the team how tests are run and add it to REPO_MAP.md.",
                                       confidence="medium"))
        primary = langs[0]["language"] if langs else None
        summary = {"files": len(files), "lines": sum(x["lines"] for x in langs), "languages": len(langs),
                   "primary_language": primary, "frameworks": [f["name"] for f in fws],
                   "entry_points": len(entries), "commands": len(cmds), "modules": len(all_nodes),
                   "edges": len(edges), "cycles": len(cyc_list)}
        artifacts = {"languages": langs, "tree": tree(files, args.depth), "entry_points": entries,
                     "commands": cmds, "frameworks": fws,
                     "modules": [{"name": n, "files": sizes[n], "in_graph": n in nodes} for n in all_nodes],
                     "edges": [{"from": a, "to": b, "imports": c} for (a, b), c in sorted(edges.items())],
                     "truncated": len(nodes) < len(all_nodes), "mermaid": mermaid(nodes, shown_edges)}
        report = ey.make_report(TOOL, VERSION, str(args.path), summary, findings, artifacts)
        lines = [f"{len(files)} files, {summary['lines']} lines; primary language: {primary or 'none'}",
                 "Frameworks: " + (", ".join(summary["frameworks"]) or "none detected"),
                 f"Entry points: {len(entries)}; build/test commands: {len(cmds)}",
                 f"Modules: {len(all_nodes)}, dependencies: {len(edges)}, cycles: {summary['cycles']}",
                 "This is a draft: confirm it with the team before relying on it"]
        md = render(report, lines, args.depth)
        if args.save:
            docs = str(ey.profile_get(profile, "paths.docs", "docs/sdlc") or "docs/sdlc")
            dest = ey.inside_repo(root, Path(docs) / "REPO_MAP.md", "paths.docs")
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(md, encoding="utf-8")
            ey.log(args, f"wrote {dest}")
        return ey.emit(args, report, md, RULES, root, profile)

    return ey.run_main(go)


if __name__ == "__main__":
    sys.exit(main())
