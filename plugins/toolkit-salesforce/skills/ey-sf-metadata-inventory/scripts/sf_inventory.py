#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Inventory a Salesforce DX project (sfdx-project.json and source-format metadata).

Counts components by metadata type, maps Apex classes to their tests and triggers to handler classes,
lists LWC `c/` dependencies, custom objects and fields, checks API-version consistency, and can write a
package.xml for all components or only those changed since a git ref. Pure file parsing; no `sf` needed.
"""
from __future__ import annotations

import html
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path, PureWindowsPath

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _ey_common as ey  # noqa: E402

TOOL, VERSION = "ey-sf-metadata-inventory", "1.0.0"
EPILOG = """examples:
  python3 scripts/sf_inventory.py --path .                                  # markdown summary
  python3 scripts/sf_inventory.py --path . --format json                    # full inventory
  python3 scripts/sf_inventory.py --path . --generate-manifest manifest/package.xml
  python3 scripts/sf_inventory.py --path . --changed-since main --generate-manifest changed.xml
  python3 scripts/sf_inventory.py --path . --api-version 62.0 --format json

notes:
  --api-version sets the package.xml <version> and the reference for API-version checks
  (default: sourceApiVersion from sfdx-project.json, else 62.0).
  --changed-since uses `git diff --relative REF` plus untracked files; deleted files are listed
  in artifacts.changed.deleted (they are not added to package.xml).

exit codes: 0 ok, 1 findings at/above --fail-on, 2 usage error (no sfdx-project.json, bad ref), 3 git missing
"""
DEFAULT_API = "62.0"
NS = "http://soap.sforce.com/2006/04/metadata"

# source-format suffix (<Name>.<suffix>[-meta.xml]) -> metadata type; see references/metadata-types.md
SUFFIX_TYPES = {
    "cls": "ApexClass", "trigger": "ApexTrigger", "page": "ApexPage", "component": "ApexComponent",
    "object": "CustomObject", "field": "CustomField", "listView": "ListView", "recordType": "RecordType",
    "validationRule": "ValidationRule", "webLink": "WebLink", "compactLayout": "CompactLayout",
    "fieldSet": "FieldSet", "businessProcess": "BusinessProcess", "flow": "Flow", "layout": "Layout",
    "permissionset": "PermissionSet", "permissionsetgroup": "PermissionSetGroup", "profile": "Profile",
    "resource": "StaticResource", "tab": "CustomTab", "app": "CustomApplication", "labels": "CustomLabels",
    "md": "CustomMetadata", "flexipage": "FlexiPage", "quickAction": "QuickAction",
    "globalValueSet": "GlobalValueSet", "standardValueSet": "StandardValueSet", "namedCredential": "NamedCredential",
    "remoteSite": "RemoteSiteSetting", "cspTrustedSite": "CspTrustedSite", "customPermission": "CustomPermission",
    "messageChannel": "LightningMessageChannel", "email": "EmailTemplate", "workflow": "Workflow",
    "sharingRules": "SharingRules", "assignmentRules": "AssignmentRules", "approvalProcess": "ApprovalProcess",
    "connectedApp": "ConnectedApp", "duplicateRule": "DuplicateRule", "matchingRule": "MatchingRules",
    "settings": "Settings", "group": "Group", "queue": "Queue", "role": "Role",
}
CHILD_TYPES = {"CustomField", "ListView", "RecordType", "ValidationRule", "WebLink", "CompactLayout", "FieldSet",
               "BusinessProcess"}  # member is <Object>.<Name>
BUNDLES = {"lwc": "LightningComponentBundle", "aura": "AuraDefinitionBundle"}
SOURCE_FILES = {"cls", "trigger", "page", "component", "email"}  # code file next to its -meta.xml

RULES = [  # (id, title, severity)
    ("EY-SFINV-001", "Component API version is older than the project API version", "low"),
    ("EY-SFINV-002", "Component API version is newer than the project API version", "medium"),
    ("EY-SFINV-003", "Apex class has no test class", "low"),
    ("EY-SFINV-004", "LWC imports a c/ component that is not in the project", "medium"),
    ("EY-SFINV-005", "Trigger has no handler class (logic in the trigger body)", "low"),
    ("EY-SFINV-006", "Metadata XML could not be parsed", "medium"),
]
RULE = {r[0]: r for r in RULES}
RECOMMEND = {
    "EY-SFINV-001": "Raise apiVersion in the -meta.xml after checking the release notes for behaviour changes.",
    "EY-SFINV-002": "Align sourceApiVersion or the component; the target org may not support the newer version.",
    "EY-SFINV-003": "Add a test class (naming convention <Class>Test) that exercises this class.",
    "EY-SFINV-004": "Add the missing component to the project or its package dependency, or fix the import.",
    "EY-SFINV-005": "Move trigger logic into a handler class so it can be tested and bulkified.",
    "EY-SFINV-006": "Fix the XML so it can be deployed; sf will reject it too.",
}
CLASS_RE = re.compile(r"\b(class|interface|enum)\s+(\w+)", re.I)
TRIGGER_RE = re.compile(r"\btrigger\s+(\w+)\s+on\s+(\w+)\s*\(([^)]*)\)", re.I)
IMPORT_RE = re.compile(r"""\bfrom\s+['"]c/(\w+)['"]|\bimport\s*\(?\s*['"]c/(\w+)['"]""")
TAG_RE = re.compile(r"<c-([a-z0-9-]+)")
COMMENT_RE = re.compile(r"//[^\n]*|/\*.*?\*/", re.S)


def _f(rid: str, file: str | None, detail: str, line: int | None = None) -> dict:
    _, title, sev = RULE[rid]
    return ey.finding(f"{rid}:{file}:{detail}", rid, sev, f"{title}: {detail}", file, line,
                      recommendation=RECOMMEND[rid], confidence="high")


def load_project(root: Path) -> dict:
    p = root / "sfdx-project.json"
    if not p.is_file():
        raise ey.UsageError(f"no sfdx-project.json in {root}; point --path at a Salesforce DX project")
    try:
        data = json.loads(ey.read_text(p))
    except json.JSONDecodeError as e:
        raise ey.UsageError(f"sfdx-project.json is not valid JSON: {e}") from e
    dirs = [PureWindowsPath(d["path"]).as_posix().strip("/")
            for d in (data.get("packageDirectories") if isinstance(data, dict) else None) or []
            if isinstance(d, dict) and d.get("path")]
    if not dirs:
        raise ey.UsageError("sfdx-project.json has no packageDirectories")
    return {"package_directories": dirs, "source_api_version": str(data.get("sourceApiVersion") or "") or None}


def classify(rel: str) -> tuple[str, str] | None:
    """(metadata type, package.xml member) for a source-format file, or None when it is not metadata."""
    parts = rel.split("/")
    for i, part in enumerate(parts[:-2]):
        if part in BUNDLES:
            return BUNDLES[part], parts[i + 1]
    if "staticresources" in parts[:-1]:
        i = parts.index("staticresources")
        return "StaticResource", parts[i + 1].split(".")[0]
    name = parts[-1]
    meta = name.endswith("-meta.xml")
    key = name[: -len("-meta.xml")] if meta else name
    if "." not in key:
        return None
    member, suffix = key.rsplit(".", 1)
    mtype = SUFFIX_TYPES.get(suffix)
    if not mtype or (not meta and suffix not in SOURCE_FILES):
        return ("?" + suffix, member) if meta else None
    if mtype in CHILD_TYPES and len(parts) >= 3:
        member = f"{parts[-3]}.{member}"
    elif mtype == "EmailTemplate" and len(parts) >= 2:
        member = f"{parts[-2]}/{member}"
    return mtype, member


def api_version(text: str) -> tuple[str | None, bool]:
    """(apiVersion or None, parsed ok)."""
    try:
        root = ey.safe_xml_fromstring(text)
    except (ValueError, SyntaxError):  # ET.ParseError is a SyntaxError
        return None, False
    el = root.find("{*}apiVersion")
    return (el.text.strip() if el is not None and el.text else None), True


def kebab_to_camel(tag: str) -> str:
    head, *rest = tag.split("-")
    return head + "".join(w[:1].upper() + w[1:] for w in rest)


def build(root: Path, files: list[str], pkg_dirs: list[str], ref_api: str | None) -> tuple[dict, list[dict]]:
    comps: dict[tuple[str, str], list[str]] = defaultdict(list)
    unrecognised, findings = [], []
    in_pkg = [f for f in files if any(f == d or f.startswith(d + "/") for d in pkg_dirs)]
    for rel in in_pkg:
        c = classify(rel)
        if c is None:
            continue
        if c[0].startswith("?"):
            unrecognised.append(rel)
            continue
        comps[c].append(rel)
        if rel.endswith("-meta.xml"):
            ver, ok = api_version(ey.read_text(root / rel))
            if not ok:
                findings.append(_f("EY-SFINV-006", rel, f"{c[0]} {c[1]}"))
            elif ver and ref_api and _num(ver) != _num(ref_api):
                rid = "EY-SFINV-001" if _num(ver) < _num(ref_api) else "EY-SFINV-002"
                findings.append(_f(rid, rel, f"{c[1]} is {ver}, project is {ref_api}"))

    def files_of(mtype: str) -> dict[str, str]:
        """member -> main source text for code types."""
        ext = {"ApexClass": ".cls", "ApexTrigger": ".trigger"}[mtype]
        return {m: ey.read_text(root / next(f for f in fs if f.endswith(ext)))
                for (t, m), fs in comps.items() if t == mtype and any(f.endswith(ext) for f in fs)}

    code = lambda t: COMMENT_RE.sub(" ", t)  # noqa: E731
    classes = {m: code(t) for m, t in files_of("ApexClass").items()}
    tests = {m for m, t in classes.items() if _is_test(t)}
    apex_tests, untested = {}, []
    for c in sorted(set(classes) - tests):
        decl = CLASS_RE.search(classes[c])
        if decl and decl.group(1).lower() != "class":
            continue  # interfaces and enums need no test
        conv = {f"{c}Test", f"{c}_Test", f"{c}Tests", f"Test{c}", f"Test_{c}"}
        mapped = sorted(t for t in tests if t in conv or re.search(rf"\b{re.escape(c)}\b", classes[t]))
        apex_tests[c] = mapped
        if not mapped:
            untested.append(c)
            findings.append(_f("EY-SFINV-003", _main_file(comps, "ApexClass", c, ".cls"), c))
    triggers = {}
    for t, text in sorted(files_of("ApexTrigger").items()):
        text = code(text)
        m = TRIGGER_RE.search(text)
        handlers = sorted(c for c in classes if re.search(rf"\b{re.escape(c)}\b", text))
        triggers[t] = {"object": m.group(2) if m else None, "handlers": handlers,
                       "events": [e.strip().lower() for e in m.group(3).split(",")] if m else []}
        if not handlers:
            findings.append(_f("EY-SFINV-005", _main_file(comps, "ApexTrigger", t, ".trigger"), t))
    lwc = {}
    bundles = {m for t, m in comps if t == "LightningComponentBundle"}
    for b in sorted(bundles):
        deps = set()
        for rel in comps[("LightningComponentBundle", b)]:
            text = code(ey.read_text(root / rel))
            if rel.endswith(".js"):
                deps |= {x or y for x, y in IMPORT_RE.findall(text)}
            elif rel.endswith(".html"):
                deps |= {kebab_to_camel(t) for t in TAG_RE.findall(text)}
        deps.discard(b)
        missing = sorted(deps - bundles)
        lwc[b] = {"depends_on": sorted(deps), "missing": missing}
        js = f"{comps[('LightningComponentBundle', b)][0].rsplit('/', 1)[0]}/{b}.js"
        findings += [_f("EY-SFINV-004", js, f"{b} -> c/{d}") for d in missing]
    objects: dict[str, dict] = {}
    for (t, m) in sorted(comps):
        if t == "CustomObject":
            objects.setdefault(m, {"custom": m.endswith("__c"), "fields": []})
        elif t == "CustomField":
            obj, fld = m.split(".", 1)
            objects.setdefault(obj, {"custom": obj.endswith("__c"), "fields": []})["fields"].append(fld)
    inv = {"components": comps, "unrecognised": unrecognised, "apex_tests": apex_tests, "untested": untested,
           "test_classes": sorted(tests), "triggers": triggers, "lwc": lwc, "objects": objects}
    return inv, findings


def _num(v: str) -> float:
    try:
        return float(v)
    except ValueError:
        return 0.0


def _is_test(text: str) -> bool:
    m = CLASS_RE.search(text)
    return bool(m and re.search(r"@istest\b", re.split(r"[;{}]", text[: m.start()])[-1], re.I))


def _main_file(comps: dict, mtype: str, member: str, ext: str) -> str:
    return next(f for f in comps[(mtype, member)] if f.endswith(ext))


def changed_files(root: Path, ref: str) -> tuple[set[str], list[str]]:
    """(added/modified/renamed files incl. untracked, deleted files) relative to root since ref."""
    if not ey.has_git_repo(root):
        ey.git(["--version"], root)  # raises MissingDependency (exit 3) when git itself is missing
        raise ey.UsageError("--changed-since needs a git repository at --path")
    ey.git(["rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"], root)
    changed, deleted = set(), []
    for line in ey.git(["diff", "--name-status", "--relative", "--no-renames", ref], root).splitlines():
        status, _, path = line.partition("\t")
        if status.startswith("D"):
            deleted.append(path)
        else:
            changed.add(path)
    changed |= {x for x in ey.git(["ls-files", "--others", "--exclude-standard"], root).splitlines() if x}
    return changed, sorted(deleted)


def manifest_xml(components: list[tuple[str, str]], version: str) -> str:
    by_type: dict[str, set[str]] = defaultdict(set)
    for t, m in components:
        by_type[t].add(m)
    out = ['<?xml version="1.0" encoding="UTF-8"?>', f'<Package xmlns="{NS}">']
    for t in sorted(by_type):
        out.append("    <types>")
        out += [f"        <members>{html.escape(m, quote=False)}</members>" for m in sorted(by_type[t])]
        out += [f"        <name>{t}</name>", "    </types>"]
    out += [f"    <version>{html.escape(version, quote=False)}</version>", "</Package>"]
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = ey.build_parser(TOOL, VERSION, __doc__, EPILOG, formats=("md", "json"))
    ap.add_argument("--changed-since", metavar="REF", help="only components changed since this git ref")
    ap.add_argument("--generate-manifest", metavar="OUT.xml", help="write a package.xml for the selected components")
    ap.add_argument("--api-version", metavar="NN.0", help="package.xml version and API-version reference")
    args = ap.parse_args(argv)

    def go() -> int:
        if args.api_version and not re.fullmatch(r"\d{2,3}\.0", args.api_version):
            raise ey.UsageError(f"--api-version must look like 62.0, got {args.api_version!r}")
        root = ey.target_root(args)
        profile = ey.load_profile(args, root)
        project = load_project(root)
        ref_api = args.api_version or project["source_api_version"]
        files = ey.iter_files(root, args.include, args.exclude, skip_generated=False)
        inv, findings = build(root, files, project["package_directories"], ref_api)
        comps = inv["components"]
        selected = sorted(comps)
        artifacts: dict = {}
        if args.changed_since:
            changed, deleted = changed_files(root, args.changed_since)
            selected = sorted(c for c, fs in comps.items() if changed & set(fs))
            artifacts["changed"] = {"since": args.changed_since, "files": sorted(changed), "deleted": deleted,
                                    "components": [f"{t}:{m}" for t, m in selected]}
        version = args.api_version or project["source_api_version"] or DEFAULT_API
        if args.generate_manifest:
            out = Path(args.generate_manifest)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(manifest_xml(selected, version), encoding="utf-8")
            ey.log(args, f"wrote {out}")
            artifacts["manifest"] = {"path": Path(args.generate_manifest).as_posix(), "version": version,
                                     "types": len({t for t, _ in selected}), "members": len(selected)}
        by_type = Counter(t for t, _ in comps)
        artifacts.update({
            "components": {t: sorted(m for tt, m in comps if tt == t) for t in sorted(by_type)},
            "apex_tests": inv["apex_tests"], "test_classes": inv["test_classes"], "triggers": inv["triggers"],
            "lwc": inv["lwc"], "objects": inv["objects"], "unrecognised": inv["unrecognised"]})
        summary = {"package_directories": project["package_directories"],
                   "source_api_version": project["source_api_version"], "api_version": version,
                   "components": len(comps), "by_type": dict(sorted(by_type.items())),
                   "apex_classes": len(inv["apex_tests"]), "test_classes": len(inv["test_classes"]),
                   "classes_without_tests": len(inv["untested"]), "findings": len(findings)}
        if args.changed_since:
            summary["changed_components"] = len(selected)
        report = ey.make_report(TOOL, VERSION, str(args.path), summary, findings, artifacts)
        types = ", ".join(f"{t} {n}" for t, n in sorted(by_type.items())) or "none"
        lines = [f"{len(comps)} components in {', '.join(project['package_directories'])}: {types}",
                 f"Apex: {summary['apex_classes']} classes, {summary['test_classes']} test classes, "
                 f"{summary['classes_without_tests']} without a test",
                 f"API version {version} (sourceApiVersion {project['source_api_version'] or 'not set'}); "
                 f"{len(findings)} findings"]
        if args.changed_since:
            lines.append(f"Changed since {args.changed_since}: {len(selected)} components")
        if args.generate_manifest:
            lines.append(f"package.xml written to {artifacts['manifest']['path']} ({len(selected)} members)")
        md = ey.render_md(report, "Salesforce metadata inventory", lines)
        return ey.emit(args, report, md, None, root, profile)

    return ey.run_main(go)


if __name__ == "__main__":
    sys.exit(main())
