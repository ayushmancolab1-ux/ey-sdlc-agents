"""Lockfile and manifest parsers shared by ey-dependency-audit and ey-sbom-generate.

AUTHORED in shared/python/ and VENDORED into toolkit scripts/ by tools/sync.py. Edit only the shared copy.
Standard library only. Every parser returns a list of component dicts:

  {ecosystem, name, version, scope, purl, license, source, direct, pinned}

`ecosystem` uses OSV names: npm, PyPI, Maven, NuGet, Go.
"""
from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET  # noqa: S405 - type/ParseError only; parsing goes through safe_xml_fromstring  # nosec B405
from pathlib import Path
from urllib.parse import quote

from _ey_common import safe_xml_fromstring

LOCKFILES = {"package-lock.json", "npm-shrinkwrap.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock",
             "Pipfile.lock", "gradle.lockfile", "packages.lock.json", "go.sum"}
MANIFESTS = {"package.json", "pom.xml", "build.gradle", "build.gradle.kts", "go.mod", "pyproject.toml"}
EXACT_VERSION = re.compile(r"^v?\d+(\.\d+)*([.+-][0-9A-Za-z.+-]+)?$")


def purl(ecosystem: str, name: str, version: str | None) -> str:
    v = f"@{quote(version, safe='.+-_~')}" if version else ""
    if ecosystem == "npm":
        if name.startswith("@") and "/" in name:
            scope, pkg = name.split("/", 1)
            return f"pkg:npm/{quote(scope)}/{quote(pkg)}{v}"
        return f"pkg:npm/{quote(name)}{v}"
    if ecosystem == "PyPI":
        return f"pkg:pypi/{re.sub(r'[-_.]+', '-', name).lower()}{v}"
    if ecosystem == "Maven":
        g, _, a = name.partition(":")
        return f"pkg:maven/{g}/{a}{v}"
    if ecosystem == "NuGet":
        return f"pkg:nuget/{name}{v}"
    if ecosystem == "Go":
        return f"pkg:golang/{name}{v}"
    return f"pkg:generic/{quote(name)}{v}"


def component(ecosystem: str, name: str, version: str | None, source: str, scope: str = "runtime",
              direct: bool = False, license: str | None = None) -> dict:
    version = (version or "").strip() or None
    pinned = bool(version and EXACT_VERSION.match(version))
    return {"ecosystem": ecosystem, "name": name, "version": version, "scope": scope,
            "purl": purl(ecosystem, name, version if pinned else None), "license": license,
            "source": source, "direct": direct, "pinned": pinned}


def _text(p: Path) -> str:
    return p.read_text(encoding="utf-8", errors="replace")


# ---------------- npm ----------------
def parse_package_json(p: Path, rel: str) -> list[dict]:
    data = json.loads(_text(p))
    out = []
    for key, scope in (("dependencies", "runtime"), ("devDependencies", "dev"),
                       ("optionalDependencies", "optional"), ("peerDependencies", "peer")):
        for name, ver in sorted((data.get(key) or {}).items()):
            out.append(component("npm", name, str(ver), rel, scope, direct=True))
    return out


def _npm_direct(p: Path) -> set[str]:
    pj = p.parent / "package.json"
    if not pj.is_file():
        return set()
    try:
        data = json.loads(_text(pj))
    except json.JSONDecodeError:
        return set()
    return {n for k in ("dependencies", "devDependencies", "optionalDependencies") for n in (data.get(k) or {})}


def parse_package_lock(p: Path, rel: str) -> list[dict]:
    data = json.loads(_text(p))
    direct = _npm_direct(p)
    out = []
    if "packages" in data:  # lockfileVersion 2/3
        for key, info in sorted(data["packages"].items()):
            if not key or info.get("link"):
                continue
            name = info.get("name") or key.split("node_modules/")[-1]
            scope = "dev" if info.get("dev") else ("optional" if info.get("optional") else "runtime")
            out.append(component("npm", name, info.get("version"), rel, scope, name in direct, info.get("license")))
    else:  # lockfileVersion 1
        def walk(deps: dict) -> None:
            for name, info in sorted(deps.items()):
                scope = "dev" if info.get("dev") else "runtime"
                out.append(component("npm", name, info.get("version"), rel, scope, name in direct))
                walk(info.get("dependencies") or {})
        walk(data.get("dependencies") or {})
    return out


def parse_yarn_lock(p: Path, rel: str) -> list[dict]:
    direct = _npm_direct(p)
    out, names = [], []
    for line in _text(p).splitlines():
        if not line or line.startswith("#"):
            continue
        if not line.startswith(" ") and line.rstrip().endswith(":"):
            first = line.rstrip(":").split(",")[0].strip().strip('"')
            if first.startswith("__metadata"):
                names = []
                continue
            names = [first.rsplit("@", 1)[0] if not first.startswith("@") or first.count("@") > 1 else first]
        else:
            m = re.match(r'^\s+version:?\s+"?([^"\s]+)"?', line)
            if m and names:
                out.append(component("npm", names[0], m.group(1), rel, "runtime", names[0] in direct))
                names = []
    return out


def parse_pnpm_lock(p: Path, rel: str) -> list[dict]:
    direct = _npm_direct(p)
    out, in_pkgs = [], False
    for line in _text(p).splitlines():
        if re.match(r"^\S", line):
            in_pkgs = line.startswith("packages:")
            continue
        m = re.match(r"^  ['\"]?/?((?:@[^/@]+/)?[^@/(]+)[@/]([^:('\"]+)", line) if in_pkgs else None
        if m:
            out.append(component("npm", m.group(1), m.group(2), rel, "runtime", m.group(1) in direct))
    return out


# ---------------- Python ----------------
def parse_requirements(p: Path, rel: str) -> list[dict]:
    out = []
    scope = "dev" if re.search(r"dev|test", p.name) else "runtime"
    for line in _text(p).splitlines():
        line = line.split("#", 1)[0].strip()
        if not line or line.startswith(("-", "git+", "http")):
            continue
        m = re.match(r"^([A-Za-z0-9][A-Za-z0-9._-]*)(\[[^\]]*\])?\s*(===?|~=|>=|<=|!=|<|>)?\s*([^;\s,]*)", line)
        if m:
            ver = m.group(4) if m.group(3) in ("==", "===") else (f"{m.group(3)}{m.group(4)}" if m.group(3) else "")
            out.append(component("PyPI", m.group(1), ver, rel, scope, direct=True))
    return out


def parse_poetry_lock(p: Path, rel: str) -> list[dict]:
    out = []
    for block in re.split(r"^\[\[package\]\]\s*$", _text(p), flags=re.M)[1:]:
        name = re.search(r'^name\s*=\s*"([^"]+)"', block, re.M)
        ver = re.search(r'^version\s*=\s*"([^"]+)"', block, re.M)
        cat = re.search(r'^category\s*=\s*"([^"]+)"', block, re.M)
        if name:
            scope = "dev" if cat and cat.group(1) == "dev" else "runtime"
            out.append(component("PyPI", name.group(1), ver.group(1) if ver else None, rel, scope))
    return out


def parse_pipfile_lock(p: Path, rel: str) -> list[dict]:
    data = json.loads(_text(p))
    out = []
    for section, scope in (("default", "runtime"), ("develop", "dev")):
        for name, info in sorted((data.get(section) or {}).items()):
            out.append(component("PyPI", name, (info.get("version") or "").lstrip("="), rel, scope))
    return out


def parse_pyproject(p: Path, rel: str) -> list[dict]:
    text = _text(p)
    m = re.search(r"^dependencies\s*=\s*\[(.*?)\]", text, re.M | re.S)
    if not m:
        return []
    out = []
    for spec in re.findall(r'"([^"]+)"', m.group(1)):
        out += parse_requirements_line(spec, rel)
    return out


def parse_requirements_line(spec: str, rel: str) -> list[dict]:
    m = re.match(r"^([A-Za-z0-9][A-Za-z0-9._-]*)(\[[^\]]*\])?\s*(===?|~=|>=|<=|!=|<|>)?\s*([^;\s,]*)", spec.strip())
    if not m:
        return []
    ver = m.group(4) if m.group(3) in ("==", "===") else (f"{m.group(3)}{m.group(4)}" if m.group(3) else "")
    return [component("PyPI", m.group(1), ver, rel, "runtime", direct=True)]


# ---------------- Maven / Gradle ----------------
def _strip_ns(tree: ET.Element) -> None:
    for el in tree.iter():
        if isinstance(el.tag, str) and "}" in el.tag:
            el.tag = el.tag.split("}", 1)[1]


def parse_pom(p: Path, rel: str) -> list[dict]:
    try:
        root = safe_xml_fromstring(_text(p))
    except (ET.ParseError, ValueError):
        return []
    _strip_ns(root)
    props = {el.tag: (el.text or "").strip() for el in root.findall("./properties/*")}
    pv = root.findtext("./version") or root.findtext("./parent/version") or ""
    props.update({"project.version": pv.strip(), "version": pv.strip()})

    def resolve(v: str | None) -> str | None:
        if not v:
            return None
        return re.sub(r"\$\{([^}]+)\}", lambda m: props.get(m.group(1), m.group(0)), v.strip())

    out = []
    for dep in root.findall("./dependencies/dependency"):
        g, a = dep.findtext("groupId"), dep.findtext("artifactId")
        if not g or not a:
            continue
        scope = (dep.findtext("scope") or "compile").strip()
        scope = "dev" if scope == "test" else ("optional" if scope == "provided" else "runtime")
        out.append(component("Maven", f"{g.strip()}:{a.strip()}", resolve(dep.findtext("version")), rel, scope, True))
    return out


GRADLE_DEP = re.compile(r"""^\s*(implementation|api|compileOnly|runtimeOnly|testImplementation|testRuntimeOnly|"""
                        r"""annotationProcessor|kapt)\s*\(?\s*['"]([^:'"]+):([^:'"]+):([^'"@]+)['"]""", re.M)


def parse_gradle(p: Path, rel: str) -> list[dict]:
    out = []
    for conf, g, a, v in GRADLE_DEP.findall(_text(p)):
        scope = "dev" if conf.startswith("test") else "runtime"
        out.append(component("Maven", f"{g}:{a}", v, rel, scope, direct=True))
    return out


def parse_gradle_lockfile(p: Path, rel: str) -> list[dict]:
    out = []
    for line in _text(p).splitlines():
        m = re.match(r"^([^#:\s]+):([^:\s]+):([^=\s]+)=(.*)$", line.strip())
        if m:
            scope = "dev" if all(c.startswith("test") for c in m.group(4).split(",") if c) else "runtime"
            out.append(component("Maven", f"{m.group(1)}:{m.group(2)}", m.group(3), rel, scope))
    return out


# ---------------- NuGet ----------------
def parse_csproj(p: Path, rel: str) -> list[dict]:
    try:
        root = safe_xml_fromstring(_text(p))
    except (ET.ParseError, ValueError):
        return []
    _strip_ns(root)
    out = []
    for ref in root.iter("PackageReference"):
        name = ref.get("Include") or ref.get("Update")
        ver = ref.get("Version") or ref.findtext("Version")
        if name:
            out.append(component("NuGet", name, ver, rel, "runtime", direct=True))
    return out


def parse_nuget_lock(p: Path, rel: str) -> list[dict]:
    data = json.loads(_text(p))
    seen, out = set(), []
    for _fw, deps in sorted((data.get("dependencies") or {}).items()):
        for name, info in sorted(deps.items()):
            key = (name, info.get("resolved"))
            if key in seen or info.get("type") == "Project":
                continue
            seen.add(key)
            out.append(component("NuGet", name, info.get("resolved"), rel, "runtime", info.get("type") == "Direct"))
    return out


# ---------------- Go ----------------
def parse_go_sum(p: Path, rel: str) -> list[dict]:
    direct = set()
    gomod = p.parent / "go.mod"
    if gomod.is_file():
        direct = {c["name"] for c in parse_go_mod(gomod, rel) if "// indirect" not in c.get("_line", "")}
    seen, out = set(), []
    for line in _text(p).splitlines():
        parts = line.split()
        if len(parts) >= 2:
            ver = parts[1].removesuffix("/go.mod")
            if (parts[0], ver) not in seen:
                seen.add((parts[0], ver))
                out.append(component("Go", parts[0], ver, rel, "runtime", parts[0] in direct))
    return out


def parse_go_mod(p: Path, rel: str) -> list[dict]:
    out = []
    text = _text(p)
    blocks = re.findall(r"^require\s*\((.*?)\)", text, re.M | re.S)
    lines = [ln for b in blocks for ln in b.splitlines()]
    lines += [m.group(1) for m in re.finditer(r"^require\s+([^(\s].*)$", text, re.M)]
    for ln in lines:
        parts = ln.strip().split()
        if len(parts) >= 2 and not parts[0].startswith("//"):
            c = component("Go", parts[0], parts[1], rel, "runtime", direct="// indirect" not in ln)
            c["_line"] = ln
            out.append(c)
    return out


# ---------------- discovery ----------------
PARSERS = {
    "package-lock.json": parse_package_lock, "npm-shrinkwrap.json": parse_package_lock,
    "yarn.lock": parse_yarn_lock, "pnpm-lock.yaml": parse_pnpm_lock, "package.json": parse_package_json,
    "poetry.lock": parse_poetry_lock, "Pipfile.lock": parse_pipfile_lock, "pyproject.toml": parse_pyproject,
    "pom.xml": parse_pom, "build.gradle": parse_gradle, "build.gradle.kts": parse_gradle,
    "gradle.lockfile": parse_gradle_lockfile, "packages.lock.json": parse_nuget_lock,
    "go.sum": parse_go_sum, "go.mod": parse_go_mod,
}
# A lockfile in the same folder supersedes these manifests (it has exact versions).
SUPERSEDES = {"package.json": {"package-lock.json", "npm-shrinkwrap.json", "yarn.lock", "pnpm-lock.yaml"},
              "pyproject.toml": {"poetry.lock", "Pipfile.lock"},
              "build.gradle": {"gradle.lockfile"}, "build.gradle.kts": {"gradle.lockfile"},
              "go.mod": {"go.sum"}, "csproj": {"packages.lock.json"}}


def parser_for(name: str):
    if name in PARSERS:
        return PARSERS[name]
    if name.endswith(".csproj"):
        return parse_csproj
    if re.match(r"^requirements.*\.txt$", name):
        return parse_requirements
    return None


def collect_components(root: Path, files: list[str]) -> tuple[list[dict], list[str], list[str]]:
    """Parse every supported manifest/lockfile in `files` (POSIX paths relative to root).

    Returns (components deduplicated and sorted, manifest paths used, parse errors).
    """
    by_dir: dict[str, set[str]] = {}
    for rel in files:
        d, _, n = rel.rpartition("/")
        by_dir.setdefault(d, set()).add(n)
    comps, used, errors = [], [], []
    for rel in files:
        d, _, name = rel.rpartition("/")
        fn = parser_for(name)
        if fn is None:
            continue
        key = "csproj" if name.endswith(".csproj") else name
        if SUPERSEDES.get(key, set()) & by_dir.get(d, set()):
            continue
        try:
            found = fn(root / rel, rel)
        except (ValueError, KeyError, AttributeError, TypeError) as e:
            errors.append(f"{rel}: {e}")
            continue
        used.append(rel)
        comps.extend(found)
    uniq: dict[tuple, dict] = {}
    for c in comps:
        c.pop("_line", None)
        k = (c["ecosystem"], c["name"], c["version"])
        if k not in uniq:
            uniq[k] = c
        else:
            uniq[k]["direct"] = uniq[k]["direct"] or c["direct"]
            if uniq[k]["scope"] != "runtime" and c["scope"] == "runtime":
                uniq[k]["scope"] = "runtime"
    out = sorted(uniq.values(), key=lambda c: (c["ecosystem"], c["name"].lower(), c["version"] or ""))
    return out, used, errors
