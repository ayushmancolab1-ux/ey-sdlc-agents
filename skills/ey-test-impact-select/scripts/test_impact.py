#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Select the tests affected by a change and print ready-to-run test commands.

Changed files come from `git diff --name-only BASE...HEAD` (merge-base form). Each changed source file is
mapped to tests by naming convention and by a reverse import graph (Python, JavaScript/TypeScript, Java,
Apex). When a build file changes or a source file has no mapped test, it recommends running everything.
"""
from __future__ import annotations

import ast
import json
import posixpath
import re
import shlex
import sys
from collections import deque
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _ey_common as ey  # noqa: E402

TOOL, VERSION = "ey-test-impact-select", "1.0.0"
RUNNERS = ("auto", "pytest", "jest", "vitest", "maven", "gradle", "sf")
EPILOG = """examples:
  python3 scripts/test_impact.py --path . --base main                     # markdown: tests + commands
  python3 scripts/test_impact.py --path . --base origin/main --format json
  python3 scripts/test_impact.py --path . --base main --head feature/x --runner jest

mapping: naming conventions (foo.py -> test_foo.py / foo_test.py; Foo.java -> FooTest.java;
  x.ts -> x.test.ts / x.spec.ts; Foo.cls -> FooTest.cls / Foo_Test.cls) plus import graphs
  (Python imports, JS/TS relative imports, Java imports and same-package class names, Apex class names).
  Falls back to "run all" when a build/config file changed or a changed source file maps to no test.

exit codes: 0 ok, 1 findings at/above --fail-on, 2 usage error (bad ref, not a git repo), 3 git missing
"""

PY, JS, JAVA, APEX = "python", "js", "java", "apex"
LANG_BY_EXT = {".py": PY, ".js": JS, ".jsx": JS, ".ts": JS, ".tsx": JS, ".mjs": JS, ".cjs": JS,
               ".java": JAVA, ".cls": APEX, ".trigger": APEX}
JS_EXTS = (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs")
RUNNER_LANG = {"pytest": PY, "jest": JS, "vitest": JS, "maven": JAVA, "gradle": JAVA, "sf": APEX}

TEST_RE = re.compile(r"((^|/)test_[^/]*\.py|_test\.py|\.(test|spec)\.[cm]?[jt]sx?|(^|/)__tests__/[^/]*\.[cm]?[jt]sx?"
                     r"|(Test|Tests|IT)\.java|(^|/)Test[A-Z]\w*\.java|(Test|_Test|Tests)\.cls)$")
BUILD_RE = re.compile(r"(^|/)(pom\.xml|build\.gradle(\.kts)?|settings\.gradle(\.kts)?|gradle\.properties"
                      r"|package(-lock)?\.json|yarn\.lock|pnpm-lock\.yaml|requirements[^/]*\.txt|pyproject\.toml"
                      r"|setup\.(py|cfg)|tox\.ini|pytest\.ini|conftest\.py|(jest|vitest|vite|babel)\.config\.[cm]?[jt]s"
                      r"|tsconfig[^/]*\.json|\.babelrc|sfdx-project\.json|\.forceignore)$")
DOC_RE = re.compile(r"(\.(md|rst|adoc|txt|png|jpe?g|gif|svg)|(^|/)(LICENSE|NOTICE|CODEOWNERS|\.gitignore"
                    r"|\.editorconfig|\.gitattributes))$", re.I)
JS_IMPORT_RE = re.compile(r"""\bfrom\s*['"]([^'"\n]+)['"]|\bimport\s*\(?\s*['"]([^'"\n]+)['"]"""
                          r"""|\brequire\s*\(\s*['"]([^'"\n]+)['"]""")
JAVA_PKG_RE = re.compile(r"^\s*package\s+([\w.]+)\s*;", re.M)
JAVA_IMPORT_RE = re.compile(r"^\s*import\s+(?:static\s+)?([\w.]+?)(\.\*)?\s*;", re.M)
APEX_TEST_RE = re.compile(r"@isTest\b", re.I)


def lang(path: str) -> str | None:
    return LANG_BY_EXT.get(posixpath.splitext(path)[1].lower())


def stem(path: str) -> str:
    return posixpath.splitext(posixpath.basename(path))[0]


def convention_names(path: str) -> set[str]:
    """Test file basenames that conventionally test `path`."""
    s, lg = stem(path), lang(path)
    if lg == PY:
        return {f"test_{s}.py", f"{s}_test.py"}
    if lg == JAVA:
        return {f"{s}Test.java", f"{s}Tests.java", f"{s}IT.java", f"Test{s}.java"}
    if lg == JS:
        return {f"{s}.{k}{e}" for k in ("test", "spec") for e in JS_EXTS}
    if lg == APEX:
        return {f"{s}Test.cls", f"{s}_Test.cls", f"{s}Tests.cls"}
    return set()


class Repo:
    """Repository index: test files, and a reverse import graph (file -> files that import it)."""

    def __init__(self, root: Path, files: list[str]):
        self.root, self.files = root, files
        self.code = [f for f in files if lang(f)]
        self._text: dict[str, str] = {}
        self.tests = {f for f in self.code if self.is_test(f)}
        self.rdeps: dict[str, set[str]] = {}
        self._build_graph()

    def text(self, f: str) -> str:
        if f not in self._text:
            p = self.root / f
            self._text[f] = ey.read_text(p) if p.is_file() and p.stat().st_size < 2_000_000 else ""
        return self._text[f]

    def is_test(self, f: str) -> bool:
        if TEST_RE.search(f):
            return True
        return f.endswith(".cls") and bool(APEX_TEST_RE.search(self.text(f)))

    def _add(self, src: str, deps) -> None:
        for d in deps:
            if d != src:
                self.rdeps.setdefault(d, set()).add(src)

    def _build_graph(self) -> None:
        by_lang: dict[str, list[str]] = {}
        for f in self.code:
            by_lang.setdefault(lang(f), []).append(f)
        self._python(by_lang.get(PY, []))
        self._js(by_lang.get(JS, []))
        self._java(by_lang.get(JAVA, []))
        self._apex(by_lang.get(APEX, []))

    def _python(self, files: list[str]) -> None:
        index: dict[str, set[str]] = {}
        for f in files:
            parts = f[:-3].split("/")
            if parts[-1] == "__init__":
                parts = parts[:-1]
            for i in range(len(parts)):
                index.setdefault(".".join(parts[i:]), set()).add(f)
        for f in files:
            try:
                tree = ast.parse(self.text(f))
            except (SyntaxError, ValueError):
                continue
            pkg = f.split("/")[:-1]
            deps: set[str] = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for a in node.names:
                        deps |= index.get(a.name, set())
                elif isinstance(node, ast.ImportFrom):
                    base = node.module or ""
                    if node.level:
                        up = pkg[:len(pkg) - (node.level - 1)] if node.level > 1 else pkg
                        base = ".".join([*up, *([base] if base else [])])
                    deps |= index.get(base, set())
                    for a in node.names:
                        deps |= index.get(f"{base}.{a.name}" if base else a.name, set())
            self._add(f, deps)

    def _js(self, files: list[str]) -> None:
        present = set(files)
        for f in files:
            deps = set()
            for m in JS_IMPORT_RE.finditer(self.text(f)):
                spec = next(g for g in m.groups() if g)
                if not spec.startswith("."):
                    continue
                base = posixpath.normpath(posixpath.join(posixpath.dirname(f), spec))
                bare = re.sub(r"\.[cm]?jsx?$", "", base)  # TS sources imported as './x.js'
                cands = [base, *(bare + e for e in JS_EXTS), *(f"{base}/index{e}" for e in JS_EXTS)]
                deps.update(c for c in cands if c in present)
            self._add(f, deps)

    def _java(self, files: list[str]) -> None:
        fqcn: dict[str, str] = {}
        pkgs: dict[str, dict[str, str]] = {}
        own: dict[str, str] = {}
        for f in files:
            m = JAVA_PKG_RE.search(self.text(f))
            own[f] = m.group(1) if m else ""
            fqcn[f"{own[f]}.{stem(f)}".lstrip(".")] = f
            pkgs.setdefault(own[f], {})[stem(f)] = f
        for f in files:
            text = self.text(f)
            deps = set()
            for name, star in JAVA_IMPORT_RE.findall(text):
                if star:
                    deps.update(pkgs.get(name, {}).values())
                else:
                    hit = fqcn.get(name) or fqcn.get(name.rsplit(".", 1)[0])  # static import: drop the member
                    if hit:
                        deps.add(hit)
            deps.update(self._names_used(text, pkgs.get(own[f], {})))  # same package needs no import
            self._add(f, deps)

    def _apex(self, files: list[str]) -> None:
        classes = {stem(f): f for f in files if f.endswith(".cls")}  # one global namespace
        for f in files:
            self._add(f, self._names_used(self.text(f), classes, re.I))

    @staticmethod
    def _names_used(text: str, names: dict[str, str], flags: int = 0) -> set[str]:
        if not names:
            return set()
        rx = re.compile(r"\b(" + "|".join(sorted(map(re.escape, names), key=len, reverse=True)) + r")\b", flags)
        lower = {k.lower(): v for k, v in names.items()}
        return {names.get(m) or lower[m.lower()] for m in set(rx.findall(text))}

    def tests_for(self, f: str) -> dict[str, dict]:
        """{test: {"reason": ..., "chain": [...]}} via naming convention, then the reverse import graph."""
        out: dict[str, dict] = {}
        names = convention_names(f)
        for t in sorted(self.tests):
            if posixpath.basename(t) in names:
                out[t] = {"reason": "convention", "chain": [f, t]}
        seen, queue = {f: None}, deque([f])
        while queue:
            cur = queue.popleft()
            for nxt in sorted(self.rdeps.get(cur, ())):
                if nxt in seen:
                    continue
                seen[nxt] = cur
                if nxt in self.tests:
                    if nxt not in out:
                        chain, node = [], nxt
                        while node is not None:
                            chain.append(node)
                            node = seen[node]
                        out[nxt] = {"reason": "import", "chain": chain[::-1]}
                else:
                    queue.append(nxt)
        return out


def classify(path: str, repo: Repo) -> str:
    if BUILD_RE.search(path):
        return "build"
    if path in repo.tests or (lang(path) and TEST_RE.search(path)):
        return "test"
    if lang(path):
        return "source"
    if DOC_RE.search(path):
        return "doc"
    return "other"


# --------------------------------------------------------------------------
# Runners and commands
# --------------------------------------------------------------------------
def detect_runners(root: Path) -> dict[str, str]:
    """Language -> runner for this repository."""
    js = "jest"
    pj = root / "package.json"
    if pj.is_file():
        try:
            data = json.loads(ey.read_text(pj))
        except json.JSONDecodeError:
            data = {}
        deps = {**(data.get("dependencies") or {}), **(data.get("devDependencies") or {})}
        js = "vitest" if "vitest" in deps else "jest"
    gradle = (root / "build.gradle").is_file() or (root / "build.gradle.kts").is_file()
    java = "gradle" if gradle and not (root / "pom.xml").is_file() else "maven"
    return {PY: "pytest", JS: js, JAVA: java, APEX: "sf"}


def command(runner: str, tests: list[str], root: Path) -> str:
    gradlew = "./gradlew" if (root / "gradlew").is_file() else "gradle"
    if not tests:
        return {"pytest": "pytest", "jest": "npx jest", "vitest": "npx vitest run", "maven": "mvn test",
                "gradle": f"{gradlew} test", "sf": "sf apex run test --test-level RunLocalTests --wait 30"}[runner]
    names = [stem(t) for t in tests]
    if runner == "pytest":
        return shlex.join(["pytest", *tests])
    if runner == "jest":
        return shlex.join(["npx", "jest", "--runTestsByPath", *tests])
    if runner == "vitest":
        return shlex.join(["npx", "vitest", "run", *tests])
    if runner == "maven":
        return f"mvn test -Dtest={','.join(names)} -Dsurefire.failIfNoSpecifiedTests=false"
    if runner == "gradle":
        return " ".join([gradlew, "test", *(f"--tests {n}" for n in names)])
    return " ".join(["sf apex run test", *(f"--class-names {n}" for n in names), "--wait 30"])


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------
def select(root: Path, changed: list[str], files: list[str], runner: str):
    repo = Repo(root, files)
    findings, changed_info, tests, run_all_reasons = [], [], {}, []
    for raw in changed:
        path = raw[:-len("-meta.xml")] if raw.endswith("-meta.xml") else raw  # Apex metadata sidecar
        kind = classify(path, repo)
        mapped: dict[str, dict] = {}
        if kind == "test":
            if (root / path).is_file():
                mapped[path] = {"reason": "changed", "chain": [path]}
        elif kind == "source":
            mapped = repo.tests_for(path)
            if not mapped:
                run_all_reasons.append(f"no test maps to {raw}")
                findings.append(ey.finding(
                    f"EY-TIS-001:{raw}", "EY-TIS-001", "medium", f"No test found for changed source file {raw}",
                    raw, None, None, "Run the full suite, and consider adding a test for this file.", "medium"))
        elif kind in ("build", "other"):
            what = "build or test configuration" if kind == "build" else "non-code file that may affect behaviour"
            run_all_reasons.append(f"{raw} changed ({what})")
            findings.append(ey.finding(
                f"EY-TIS-002:{raw}", "EY-TIS-002", "low", f"Changed {what}: {raw}; impact cannot be mapped",
                raw, None, None, "Run the full test suite for this change.", "medium"))
        for t, why in mapped.items():
            tests.setdefault(t, why)
        changed_info.append({"file": raw, "kind": kind, "tests": sorted(mapped)})

    by_lang = detect_runners(root)
    if runner != "auto":
        by_lang = {RUNNER_LANG[runner]: runner}
    langs_in_repo = sorted({lang(t) for t in repo.tests} & set(by_lang))
    commands, other = [], []
    for lg in sorted(by_lang):
        mine = sorted(t for t in tests if lang(t) == lg)
        if mine:
            commands.append({"runner": by_lang[lg], "scope": "selected", "command": command(by_lang[lg], mine, root)})
    other = sorted(t for t in tests if lang(t) not in by_lang)
    if run_all_reasons:
        for lg in langs_in_repo:
            commands.append({"runner": by_lang[lg], "scope": "all", "command": command(by_lang[lg], [], root)})
    test_list = [{"file": t, "reason": tests[t]["reason"], "chain": tests[t]["chain"]} for t in sorted(tests)]
    return findings, changed_info, test_list, commands, run_all_reasons, other


def _reason_text(t: dict) -> str:
    if t["reason"] == "changed":
        return "test file changed"
    if t["reason"] == "convention":
        return f"convention: {' -> '.join(t['chain'])}"
    return f"import chain: {' <- '.join(t['chain'])}"  # "a <- b" reads "a is imported by b"


def main(argv: list[str] | None = None) -> int:
    ap = ey.build_parser(TOOL, VERSION, __doc__, EPILOG, formats=("md", "json"))
    ap.add_argument("--base", default="main", help="base ref; changes are taken from merge-base(BASE, HEAD)")
    ap.add_argument("--head", default="HEAD", help="head ref (default: HEAD)")
    ap.add_argument("--runner", choices=RUNNERS, default="auto", help="test runner for the commands (default: auto)")
    args = ap.parse_args(argv)

    def go() -> int:
        root = ey.target_root(args)
        profile = ey.load_profile(args, root)
        out = ey.git(["diff", "--name-only", "--relative", "--no-color", f"{args.base}...{args.head}", "--"], root)
        changed = sorted({ln.strip() for ln in out.splitlines() if ln.strip()})
        if args.include:
            changed = [c for c in changed if any(ey._glob_match(c, g) for g in args.include)]
        changed = [c for c in changed if not any(ey._glob_match(c, g) for g in args.exclude)]
        files = ey.iter_files(root, None, args.exclude)
        findings, info, tests, commands, reasons, other = select(root, changed, files, args.runner)
        run_all = bool(reasons)
        summary = {"base": args.base, "head": args.head, "runner": args.runner, "changed_files": len(changed),
                   "selected_tests": len(tests), "run_all": run_all, "confidence": "low" if run_all else "high",
                   "run_all_reasons": reasons}
        artifacts = {"changed_files": info, "tests": tests, "commands": commands, "tests_without_runner": other}
        report = ey.make_report(TOOL, VERSION, str(args.path), summary, findings, artifacts)
        lines = [f"Changed files: {len(changed)} ({args.base}...{args.head}); selected tests: {len(tests)}",
                 ("Confidence: LOW, run the full suite: " + "; ".join(reasons[:3])
                  + (f" (+{len(reasons) - 3} more)" if len(reasons) > 3 else "")) if run_all else
                 "Confidence: high, every changed source file maps to at least one test",
                 f"Runner: {args.runner}; commands: {len(commands)}"]
        md = ey.render_md(report, "Test impact selection", lines)
        if tests:
            md += "\n## Selected tests\n\n| Test | Reason |\n|---|---|\n" + "".join(
                f"| `{t['file']}` | {_reason_text(t)} |\n" for t in tests[:50])
        if commands:
            md += "\n## Commands\n\n```bash\n" + "".join(
                f"{c['command']}    # {c['runner']}, {c['scope']}\n" for c in commands) + "```\n"
        return ey.emit(args, report, md, None, root, profile)

    return ey.run_main(go)


if __name__ == "__main__":
    sys.exit(main())
