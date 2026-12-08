#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Find candidate dead code (unused functions, classes, exports, files and imports) in Python and JS/TS.

Python: an `ast` index of module-level definitions versus every reference in the project.
JavaScript/TypeScript: a regex import/export graph (ESM and CommonJS) that treats package.json
main/exports/bin, tests, config files and framework conventions (Next.js pages/app, Angular modules
and routes) as entry points. Every candidate has a confidence (high/medium/low) and a reason.
The script only reports; it never deletes anything.
"""
from __future__ import annotations

import ast
import json
import posixpath
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _ey_common as ey  # noqa: E402

TOOL, VERSION = "ey-dead-code-finder", "1.0.0"
EPILOG = """examples:
  python3 scripts/dead_code.py --path .                          # markdown table of candidates
  python3 scripts/dead_code.py --path . --format json            # full list with reasons
  python3 scripts/dead_code.py --path . --min-confidence high    # only the safest candidates
  python3 scripts/dead_code.py --path . --exclude "scripts/**" --format sarif --output dead.sarif

rules: EY-DC-001 unused function, EY-DC-002 unused class, EY-DC-003 unused export,
       EY-DC-004 unused file, EY-DC-005 unused import
severity: low for high/medium-confidence candidates, info for low-confidence ones

exit codes: 0 ok, 1 findings at/above --fail-on, 2 usage error
"""

RULES = {"EY-DC-001": "Unused function", "EY-DC-002": "Unused class", "EY-DC-003": "Unused export",
         "EY-DC-004": "Unused file", "EY-DC-005": "Unused import"}
KIND = {"EY-DC-001": "function", "EY-DC-002": "class", "EY-DC-003": "export", "EY-DC-004": "file",
        "EY-DC-005": "import"}
RECOMMEND = {
    "EY-DC-001": "Confirm with the user, delete the function, then run the tests.",
    "EY-DC-002": "Confirm with the user, delete the class, then run the tests.",
    "EY-DC-003": "Confirm with the user, then remove the export (or the whole symbol if nothing uses it).",
    "EY-DC-004": "Confirm with the user that nothing loads this file by name, delete it, then run the tests.",
    "EY-DC-005": "Remove the import, then run the linter and tests.",
}
CONF_RANK = {"low": 0, "medium": 1, "high": 2}
JS_EXT = (".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs")
MAX_BYTES = 1_000_000


def candidate(rule: str, symbol: str, rel: str, line: int | None, confidence: str, reason: str) -> dict:
    sev = "info" if confidence == "low" else "low"
    return ey.finding(f"{rule}:{rel}:{line or 0}:{symbol}", rule, sev, f"{RULES[rule]}: {symbol}", rel, line,
                      recommendation=RECOMMEND[rule], confidence=confidence, kind=KIND[rule], symbol=symbol,
                      reason=reason)


# ---------------------------------------------------------------- Python
PY_ENTRY_NAMES = {"__init__.py", "__main__.py", "conftest.py", "setup.py", "manage.py", "wsgi.py", "asgi.py",
                  "noxfile.py", "fabfile.py"}


def _is_py_test(rel: str) -> bool:
    name = rel.rsplit("/", 1)[-1]
    return name.startswith("test_") or name.endswith("_test.py") or "/tests/" in f"/{rel}"


def _py_module(rel: str) -> list[str]:
    parts = rel[:-3].split("/")
    return parts[:-1] if parts[-1] == "__init__" else parts


def _docstrings(tree: ast.AST) -> set[int]:
    out = set()
    for n in ast.walk(tree):
        body = getattr(n, "body", None)
        if isinstance(body, list) and body and isinstance(body[0], ast.Expr) \
                and isinstance(body[0].value, ast.Constant) and isinstance(body[0].value.value, str):
            out.add(id(body[0].value))
    return out


def _all_names(tree: ast.Module) -> set[str]:
    for n in tree.body:
        if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "__all__" for t in n.targets) \
                and isinstance(n.value, (ast.List, ast.Tuple)):
            return {e.value for e in n.value.elts if isinstance(e, ast.Constant) and isinstance(e.value, str)}
    return set()


def _refs(node: ast.AST) -> Counter:
    c = Counter()
    for n in ast.walk(node):
        if isinstance(n, ast.Name):
            c[n.id] += 1
        elif isinstance(n, ast.Attribute):
            c[n.attr] += 1
        elif isinstance(n, ast.arg):
            c[n.arg] += 1  # pytest fixtures are referenced by parameter name
        elif isinstance(n, ast.alias):
            c[n.name.split(".")[-1]] += 1
    return c


def python_candidates(root: Path, files: list[str], extra_refs: tuple[set[str], set[str]]) -> tuple[list[dict], list]:
    trees, errors = {}, []
    for rel in files:
        try:
            trees[rel] = ast.parse(ey.read_text(root / rel))
        except (SyntaxError, ValueError):
            errors.append(rel)
    names, strings, modules = Counter(), set(), set(extra_refs[0])
    names.update(extra_refs[1])
    for rel, tree in trees.items():
        names.update(_refs(tree))
        docs = _docstrings(tree)
        for n in ast.walk(tree):
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs and len(n.value) < 500:
                strings.update(re.findall(r"[A-Za-z_]\w*", n.value))
            elif isinstance(n, ast.Import):
                modules.update(a.name for a in n.names)
            elif isinstance(n, ast.ImportFrom):
                if n.level:
                    pkg = _py_module(rel) if rel.endswith("__init__.py") else _py_module(rel)[:-1]
                    base = pkg[: len(pkg) - (n.level - 1)] if n.level > 1 else pkg
                    mod = ".".join(base + ([n.module] if n.module else []))
                else:
                    mod = n.module or ""
                modules.add(mod)
                modules.update(f"{mod}.{a.name}".strip(".") for a in n.names)
    imported = [m.split(".") for m in modules if m]

    def is_imported(rel: str) -> bool:
        mod = _py_module(rel)
        return any(len(m) <= len(mod) and mod[-len(m):] == m for m in imported)

    out = []
    for rel, tree in sorted(trees.items()):
        name = rel.rsplit("/", 1)[-1]
        text = ey.read_text(root / rel)
        orphan = not (name in PY_ENTRY_NAMES or _is_py_test(rel) or text.startswith("#!")
                      or re.search(r"""if\s+__name__\s*==\s*['"]__main__['"]""", text) or is_imported(rel))
        if orphan:
            in_pkg = (root / rel).parent.joinpath("__init__.py").is_file()
            out.append(candidate("EY-DC-004", rel, rel, None, "high" if in_pkg else "medium",
                                 "module inside a package that no file imports" if in_pkg else
                                 "no file imports this module; it may still be run directly or loaded by name"))
            continue
        public = _all_names(tree)
        for node in tree.body:
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                continue
            n = node.name
            if (n.startswith("__") and n.endswith("__")) or n == "main" or \
                    (_is_py_test(rel) and n.lower().startswith("test")):
                continue
            if names[n] - _refs(node)[n] > 0:
                continue
            if node.decorator_list:
                conf, why = "low", "decorated; a framework or registry may call it"
            elif n in public:
                conf, why = "low", "listed in __all__ (public API)"
            elif n in strings:
                conf, why = "medium", "name appears in a string; it may be used dynamically (getattr, config)"
            elif name == "__init__.py":
                conf, why = "medium", "defined in a package __init__; it may be public API"
            else:
                conf, why = "high", "no references found anywhere in the project"
            rule = "EY-DC-002" if isinstance(node, ast.ClassDef) else "EY-DC-001"
            out.append(candidate(rule, n, rel, node.lineno, conf, why))
        out += _python_unused_imports(rel, tree, text, public)
    return out, errors


def _python_unused_imports(rel: str, tree: ast.Module, text: str, public: set[str]) -> list[dict]:
    used = Counter(n.id for n in ast.walk(tree) if isinstance(n, ast.Name))
    docs = _docstrings(tree)
    in_strings = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs:
            in_strings.update(re.findall(r"[A-Za-z_]\w*", n.value))
    guarded = {id(s) for t in ast.walk(tree) if isinstance(t, ast.Try) for s in t.body}
    lines = text.splitlines()
    out = []
    for node in ast.walk(tree):
        if not isinstance(node, (ast.Import, ast.ImportFrom)):
            continue
        if isinstance(node, ast.ImportFrom) and node.module == "__future__":
            continue
        if "noqa" in (lines[node.lineno - 1] if node.lineno <= len(lines) else ""):
            continue
        for a in node.names:
            if a.name == "*":
                continue
            local = a.asname or (a.name.split(".")[0] if isinstance(node, ast.Import) else a.name)
            if used[local] or local in public:
                continue
            if rel.endswith("__init__.py"):
                conf, why = "low", "import in a package __init__ is often a re-export"
            elif id(node) in guarded:
                conf, why = "low", "inside try/except; it may be an availability check"
            elif local in in_strings:
                conf, why = "medium", "name appears only in a string (perhaps a type annotation)"
            else:
                conf, why = "high", "imported name is never used in this file"
            out.append(candidate("EY-DC-005", local, rel, node.lineno, conf, why))
    return out


def pyproject_refs(root: Path) -> tuple[set[str], set[str]]:
    """Modules and functions named by [project.scripts]-style 'name = "pkg.mod:func"' entries."""
    p = root / "pyproject.toml"
    if not p.is_file():
        return set(), set()
    pairs = re.findall(r"""^\s*[\w.-]+\s*=\s*["']([\w.]+):(\w+)""", ey.read_text(p), re.M)
    return {m for m, _ in pairs}, {f for _, f in pairs}


# ---------------------------------------------------------------- JavaScript / TypeScript
IMPORT_FROM = re.compile(r"""\bimport\s+(type\s+)?([\w$*{}\s,]+?)\s*from\s*['"]([^'"]+)['"]""")
IMPORT_BARE = re.compile(r"""\bimport\s*['"]([^'"]+)['"]""")
EXPORT_FROM = re.compile(r"""\bexport\s+(?:type\s+)?(\*(?:\s+as\s+[\w$]+)?|\{[^}]*\})\s*from\s*['"]([^'"]+)['"]""")
REQUIRE = re.compile(r"""(?:\b(?:const|let|var)\s+(\{[^}]*\}|[\w$]+)\s*=\s*)?\brequire\s*\(\s*['"]([^'"]+)['"]\s*\)"""
                     r"""(\s*\.\s*[\w$]+)?""")
DYN_IMPORT = re.compile(r"""\bimport\s*\(\s*['"]([^'"]+)['"]\s*\)""")
EXPORT_DECL = re.compile(r"^[ \t]*export\s+(?:declare\s+)?(?:abstract\s+)?(?:async\s+)?"
                         r"(function\*?|class|const|let|var|type|interface|enum|namespace)\s+([\w$]+)", re.M)
EXPORT_DEFAULT = re.compile(r"^[ \t]*export\s+default\b", re.M)
EXPORT_LIST = re.compile(r"^[ \t]*export\s+(?:type\s+)?\{([^}]*)\}(?!\s*from)", re.M)
CJS_NAMED = re.compile(r"^[ \t]*(?:module\.)?exports\.([\w$]+)\s*=", re.M)
CJS_DEFAULT = re.compile(r"^[ \t]*module\.exports\s*=\s*(\{[^}]*\})?", re.M)
LOCAL_DECL = re.compile(r"^(?:async\s+)?(function\*?|class)\s+([\w$]+)|"
                        r"^(?:const|let|var)\s+([\w$]+)\s*=\s*(?:async\s*)?(?:function\b|\([^)]*\)\s*(?::[^=]*)?=>|"
                        r"[\w$]+\s*=>)", re.M)
TEST_RE = re.compile(r"(\.(test|spec|stories|e2e|cy)\.[cm]?[jt]sx?$|(^|/)(__tests__|__mocks__|tests?|e2e|cypress)/)")
CONFIG_RE = re.compile(r"(^|/)([^/]+\.config\.[cm]?[jt]s|\.[\w.-]+rc\.[cm]?js|setupTests\.[jt]sx?|"
                       r"vite-env\.d\.ts|[\w-]+\.d\.ts)$")
NEXT_APP_FILES = {"page", "layout", "route", "loading", "error", "not-found", "template", "default",
                  "global-error", "head", "opengraph-image", "twitter-image", "icon", "apple-icon", "sitemap",
                  "robots", "manifest"}
NEXT_EXPORTS = {"default", "getServerSideProps", "getStaticProps", "getStaticPaths", "getInitialProps", "metadata",
                "generateMetadata", "generateStaticParams", "generateViewport", "viewport", "revalidate", "dynamic",
                "dynamicParams", "runtime", "preferredRegion", "maxDuration", "fetchCache", "config", "middleware",
                "GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS", "register", "reportWebVitals"}


def strip_js_comments(text: str) -> str:
    """Blank out // and /* */ comments (keeping strings and newlines).

    shortcut: regex literals containing quotes or // can confuse this; use a real tokenizer if that bites.
    """
    out, i, n = [], 0, len(text)
    while i < n:
        c = text[i]
        if text.startswith("//", i):
            j = text.find("\n", i)
            i = n if j < 0 else j
        elif text.startswith("/*", i):
            j = text.find("*/", i + 2)
            j = n if j < 0 else j + 2
            out.append("\n" * text.count("\n", i, j))
            i = j
        elif c in "\"'`":
            j = i + 1
            while j < n and text[j] != c and not (text[j] == "\n" and c != "`"):
                j += 2 if text[j] == "\\" else 1
            out.append(text[i : j + 1])
            i = j + 1
        else:
            out.append(c)
            i += 1
    return "".join(out)


def _line(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def _names(clause: str) -> list[tuple[str, str]]:
    """'{ a, b as c, type d }' -> [(a, a), (b, c), (d, d)] as (exported, local)."""
    out = []
    for part in clause.strip().strip("{}").split(","):
        part = re.sub(r"^\s*type\s+", "", part).strip()
        if part:
            bits = re.split(r"\s+as\s+", part)
            out.append((bits[0].strip(), bits[-1].strip()))
    return out


def parse_js(text: str) -> dict:
    code = strip_js_comments(text)
    imports, exports = [], []
    for m in IMPORT_FROM.finditer(code):
        clause, spec = m.group(2).strip(), m.group(3)
        names, whole = [], False
        default = re.match(r"^([\w$]+)\s*(,|$)", clause)
        if default:
            names.append(("default", default.group(1)))
        if re.search(r"\*\s*as\s+([\w$]+)", clause):
            whole = True
            names.append(("*", re.search(r"\*\s*as\s+([\w$]+)", clause).group(1)))
        brace = re.search(r"\{[^}]*\}", clause)
        if brace:
            names += _names(brace.group(0))
        imports.append({"spec": spec, "names": names, "whole": whole, "line": _line(code, m.start()),
                        "local": True})
    for m in IMPORT_BARE.finditer(code):
        imports.append({"spec": m.group(1), "names": [], "whole": False, "line": _line(code, m.start())})
    for m in DYN_IMPORT.finditer(code):
        imports.append({"spec": m.group(1), "names": [], "whole": True, "line": _line(code, m.start())})
    for m in REQUIRE.finditer(code):
        bind, spec, prop = m.group(1), m.group(2), m.group(3)
        if prop:
            names, whole = [(prop.strip(" .\t\n"), prop.strip(" .\t\n"))], False
        elif bind and bind.startswith("{"):  # const { a, b: c } = require('m')
            bits = [[b.strip() for b in x.split(":")] for x in bind.strip("{}").split(",") if x.strip()]
            names, whole = [(b[0], b[-1]) for b in bits], False
        else:
            names, whole = [], True
        imports.append({"spec": spec, "names": names, "whole": whole, "line": _line(code, m.start())})
    for m in EXPORT_FROM.finditer(code):
        clause, spec = m.group(1), m.group(2)
        star = clause.startswith("*")
        names = [] if star else _names(clause)
        imports.append({"spec": spec, "names": names, "whole": star, "line": _line(code, m.start())})
        exports += [(local, _line(code, m.start())) for _, local in names]
        if " as " in clause and star:
            exports.append((clause.split()[-1], _line(code, m.start())))
    for m in EXPORT_DECL.finditer(code):
        exports.append((m.group(2), _line(code, m.start())))
    for m in EXPORT_DEFAULT.finditer(code):
        exports.append(("default", _line(code, m.start())))
    for m in EXPORT_LIST.finditer(code):
        exports += [(local, _line(code, m.start())) for _, local in _names(m.group(1))]
    for m in CJS_NAMED.finditer(code):
        exports.append((m.group(1), _line(code, m.start())))
    for m in CJS_DEFAULT.finditer(code):
        if m.group(1):
            exports += [(k.split(":")[0].strip(), _line(code, m.start())) for k in m.group(1).strip("{}").split(",")
                        if re.match(r"^\s*[\w$]+", k)]
        else:
            exports.append(("default", _line(code, m.start())))
    locals_ = []
    for m in LOCAL_DECL.finditer(code):
        name = m.group(2) or m.group(3)
        kind = "EY-DC-002" if m.group(1) == "class" else "EY-DC-001"
        locals_.append((kind, name, _line(code, m.start())))
    return {"code": code, "imports": imports, "exports": exports, "locals": locals_}


def _try(base: str, files: set[str]) -> str | None:
    stems = [base]
    if re.search(r"\.[cm]?jsx?$", base):  # TS ESM imports name the emitted .js file
        stems.append(re.sub(r"\.[cm]?jsx?$", "", base))
    for s in stems:
        for cand in [s, *(s + e for e in JS_EXT), *(f"{s}/index{e}" for e in JS_EXT)]:
            if cand in files:
                return cand
    return None


def resolve(spec: str, importer: str, files: set[str]) -> str | None:
    if spec.startswith("."):
        return _try(posixpath.normpath(posixpath.join(posixpath.dirname(importer), spec)), files)
    spec = spec[2:] if spec.startswith(("@/", "~/")) else spec
    # shortcut: tsconfig paths are not read; '@/x', '~/x' and baseUrl-style 'x' are tried at the root and src/
    return _try(spec, files) or _try(f"src/{spec}", files)


def package_entries(root: Path, all_files: list[str], files: set[str]) -> tuple[set[str], dict]:
    """Files named by package.json main/module/browser/types/exports/bin/scripts (any package.json in the tree)."""
    entries, deps = set(), {}

    def strings(v):
        if isinstance(v, str):
            yield v
        elif isinstance(v, dict):
            for x in v.values():
                yield from strings(x)
        elif isinstance(v, list):
            for x in v:
                yield from strings(x)

    for rel in all_files:
        if rel.rsplit("/", 1)[-1] != "package.json":
            continue
        try:
            pkg = json.loads(ey.read_text(root / rel))
        except (json.JSONDecodeError, OSError):
            continue
        if not isinstance(pkg, dict):
            continue
        base = posixpath.dirname(rel)
        for key in ("dependencies", "devDependencies", "peerDependencies"):
            if isinstance(pkg.get(key), dict):
                deps.update(pkg[key])
        for key in ("main", "module", "browser", "types", "typings", "exports", "bin"):
            for s in strings(pkg.get(key)):
                hit = _try(posixpath.normpath(posixpath.join(base, s)), files)
                if hit:
                    entries.add(hit)
        scripts = pkg.get("scripts") if isinstance(pkg.get("scripts"), dict) else {}
        for cmd in scripts.values():  # e.g. "node tools/run.mjs" or "ts-node src/cli.ts"
            for tok in re.findall(r"[\w./-]+\.[cm]?[jt]sx?\b", str(cmd)):
                hit = _try(posixpath.normpath(posixpath.join(base, tok)), files)
                if hit:
                    entries.add(hit)
    return entries, deps


def js_candidates(root: Path, files: list[str], all_files: list[str]) -> tuple[list[dict], dict]:
    fileset = set(files)
    parsed = {}
    for rel in files:
        try:
            if (root / rel).stat().st_size <= MAX_BYTES:
                parsed[rel] = parse_js(ey.read_text(root / rel))
        except OSError:
            continue
    pkg_entries, deps = package_entries(root, all_files, fileset)
    names_all = set(all_files)
    frameworks = []
    if "next" in deps or any(re.match(r"(.*/)?next\.config\.[cm]?[jt]s$", f) for f in names_all):
        frameworks.append("nextjs")
    if "@angular/core" in deps or "angular.json" in names_all:
        frameworks.append("angular")

    def framework_file(rel: str) -> bool:
        stem = re.sub(r"\.[^.]+$", "", rel.rsplit("/", 1)[-1])
        if "nextjs" in frameworks:
            if re.match(r"^(src/)?pages/", rel) or re.match(r"^(src/)?(middleware|instrumentation)\.", rel):
                return True
            if re.match(r"^(src/)?app/", rel) and stem in NEXT_APP_FILES:
                return True
        if "angular" in frameworks and re.search(r"(\.module|\.routes|-routing\.module|^main|/main|polyfills)"
                                                 r"\.ts$", rel):
            return True
        return False

    conventional = {f for f in files if re.match(r"^(src/)?(index|main|server)\.[cm]?[jt]sx?$", f)}
    entries = {f: "package.json" for f in pkg_entries}
    for f in files:
        if f in entries:
            continue
        if framework_file(f):
            entries[f] = "framework"
        elif TEST_RE.search(f):
            entries[f] = "test"
        elif CONFIG_RE.search(f):
            entries[f] = "config"
        elif f in conventional:
            entries[f] = "convention"
        elif f in parsed and parsed[f]["code"].startswith("#!"):
            entries[f] = "script"

    imported_by, used, whole = defaultdict(set), defaultdict(set), set()
    for rel, p in parsed.items():
        for imp in p["imports"]:
            target = resolve(imp["spec"], rel, fileset)
            if not target or target == rel:
                continue
            imported_by[target].add(rel)
            if imp["whole"]:
                whole.add(target)
            used[target].update(n for n, _ in imp["names"])
    tokens = {rel: Counter(re.findall(r"[\w$]+", p["code"])) for rel, p in parsed.items()}
    total = Counter()
    for c in tokens.values():
        total.update(c)

    out = []
    for rel, p in sorted(parsed.items()):
        kind = entries.get(rel)
        if not imported_by[rel] and not kind:
            stem = re.sub(r"\.[^.]+$", "", rel.rsplit("/", 1)[-1])
            named = any(stem in q["code"] for r, q in parsed.items() if r != rel)
            out.append(candidate("EY-DC-004", rel, rel, None, "medium" if named else "high",
                                 "not imported by any file, but its name appears elsewhere (dynamic or config use?)"
                                 if named else "not imported by any file and not an entry point"))
            continue
        elsewhere = total - tokens[rel]
        if kind in (None, "framework") and rel not in whole:
            for name, line in p["exports"]:
                if name in used[rel] or (kind == "framework" and name in NEXT_EXPORTS):
                    continue
                if kind == "framework":
                    conf, why = "low", "framework convention file; the framework may use this export"
                elif elsewhere[name]:
                    conf, why = "medium", "not imported, but the name appears in other files"
                elif name != "default" and tokens[rel][name] > 1:
                    conf, why = "medium", "used only inside its own file; the export may be unnecessary"
                else:
                    conf, why = "high", "no file imports this export"
                out.append(candidate("EY-DC-003", name, rel, line, conf, why))
        exported = {n for n, _ in p["exports"]}
        for rule, name, line in p["locals"]:
            if name not in exported and tokens[rel][name] == 1:
                out.append(candidate(rule, name, rel, line, "high", "declared but never referenced in its file"))
        code_wo = IMPORT_FROM.sub(" ", p["code"])
        for imp in p["imports"]:
            if not imp.get("local"):
                continue
            for _, local in imp["names"]:
                if not re.search(rf"(?<![\w$]){re.escape(local)}(?![\w$])", code_wo):
                    low = local == "React"
                    out.append(candidate("EY-DC-005", local, rel, imp["line"], "low" if low else "high",
                                         "the classic JSX runtime needs React in scope" if low else
                                         "imported name is never used in this file"))
    info = {"frameworks": frameworks,
            "entry_points": [{"file": f, "kind": k} for f, k in sorted(entries.items())]}
    return out, info


def main(argv: list[str] | None = None) -> int:
    ap = ey.build_parser(TOOL, VERSION, __doc__, EPILOG)
    ap.add_argument("--min-confidence", choices=["low", "medium", "high"], default="low",
                    help="only report candidates at or above this confidence (default low)")
    args = ap.parse_args(argv)

    def go() -> int:
        root = ey.target_root(args)
        profile = ey.load_profile(args, root)
        all_files = ey.iter_files(root, args.include, args.exclude)
        py = [f for f in all_files if f.endswith(".py")]
        js = [f for f in all_files if f.lower().endswith(JS_EXT) and not f.endswith(".d.ts")]
        ey.log(args, f"indexing {len(py)} Python and {len(js)} JS/TS files")
        py_out, errors = python_candidates(root, py, pyproject_refs(root)) if py else ([], [])
        js_out, info = js_candidates(root, js, all_files) if js else ([], {"frameworks": [], "entry_points": []})
        findings = [f for f in py_out + js_out if CONF_RANK[f["confidence"]] >= CONF_RANK[args.min_confidence]]
        summary = {"files_scanned": len(py) + len(js), "python_files": len(py), "js_ts_files": len(js),
                   "candidates": len(findings),
                   "by_kind": {k: sum(f["kind"] == k for f in findings) for k in KIND.values()},
                   "by_confidence": {c: sum(f["confidence"] == c for f in findings) for c in ("high", "medium", "low")},
                   "frameworks": info["frameworks"], "parse_errors": len(errors)}
        artifacts = {"entry_points": info["entry_points"], "parse_errors": errors}
        report = ey.make_report(TOOL, VERSION, str(args.path), summary, findings, artifacts)
        bk, bc = summary["by_kind"], summary["by_confidence"]
        lines = [f"Scanned {len(py)} Python and {len(js)} JS/TS files; {len(findings)} dead-code candidates",
                 "By kind: " + ", ".join(f"{k} {v}" for k, v in bk.items()),
                 f"By confidence: high {bc['high']}, medium {bc['medium']}, low {bc['low']}",
                 "Candidates only: confirm each with the user before deleting, then run the tests"]
        md = ey.render_md(report, "Dead code candidates", lines,
                          columns=("confidence", "rule", "location", "message", "reason"))
        return ey.emit(args, report, md, RULES, root, profile)

    return ey.run_main(go)


if __name__ == "__main__":
    sys.exit(main())
