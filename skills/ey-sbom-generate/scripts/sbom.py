#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Generate a CycloneDX 1.5 JSON SBOM from the repository's lockfiles and manifests.

Offline and deterministic: components are sorted, the serial number is derived from the content hash and
the timestamp comes from --timestamp or SOURCE_DATE_EPOCH. --format json prints the standard report
envelope with the CycloneDX document in artifacts.cyclonedx; --cyclonedx writes the raw CycloneDX file.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import sys
import uuid
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _ey_common as ey  # noqa: E402
import _ey_parsers as parsers  # noqa: E402

TOOL, VERSION = "ey-sbom-generate", "1.0.0"
DEFAULT_FILE = "sbom.cdx.json"
EPILOG = f"""examples:
  python3 scripts/sbom.py --path .                              # markdown licence summary
  python3 scripts/sbom.py --path . --cyclonedx                  # write <path>/{DEFAULT_FILE}
  python3 scripts/sbom.py --path . --cyclonedx out/app.cdx.json --timestamp 2024-01-01T00:00:00Z
  python3 scripts/sbom.py --path . --format json                # envelope; SBOM in artifacts.cyclonedx
  python3 scripts/sbom.py --path . --save                       # report under .ey-agents/reports + {DEFAULT_FILE}

output: --format json|md goes to stdout or --output. The raw CycloneDX 1.5 file is written only with
  --cyclonedx [FILE] (default <path>/{DEFAULT_FILE}) or --save. Set --timestamp or SOURCE_DATE_EPOCH for
  byte-identical output across runs.

exit codes: 0 ok, 2 usage error (bad --path, --timestamp or profile)
"""
SPDX_IDS = {"0BSD", "AGPL-3.0-only", "AGPL-3.0-or-later", "Apache-2.0", "BlueOak-1.0.0", "BSD-2-Clause",
            "BSD-3-Clause", "CC0-1.0", "CC-BY-4.0", "EPL-1.0", "EPL-2.0", "GPL-2.0-only", "GPL-2.0-or-later",
            "GPL-3.0-only", "GPL-3.0-or-later", "ISC", "LGPL-2.1-only", "LGPL-2.1-or-later", "LGPL-3.0-only",
            "LGPL-3.0-or-later", "MIT", "MIT-0", "MPL-2.0", "Python-2.0", "Unlicense", "Zlib"}


def parse_timestamp(value: str | None) -> str:
    """ISO 8601 UTC 'YYYY-MM-DDTHH:MM:SSZ' from --timestamp, else SOURCE_DATE_EPOCH, else now."""
    if not value:
        return ey.now_iso()
    try:
        t = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as e:
        raise ey.UsageError(f"--timestamp {value!r} is not ISO 8601 (e.g. 2024-01-01T00:00:00Z)") from e
    t = t.replace(tzinfo=dt.timezone.utc) if t.tzinfo is None else t.astimezone(dt.timezone.utc)
    return t.replace(microsecond=0).isoformat().replace("+00:00", "Z")


def licenses(lic: str | None) -> list[dict] | None:
    if not lic:
        return None
    if re.search(r"\s(OR|AND|WITH)\s|[()]", lic):
        return [{"expression": lic}]
    return [{"license": {"id": lic} if lic in SPDX_IDS else {"name": lic}}]


def cdx_component(c: dict) -> dict:
    bom_ref = c["purl"] if c["pinned"] else f"{c['purl']}#{c['version'] or 'unversioned'}"
    out: dict = {"type": "library", "bom-ref": bom_ref}
    if c["ecosystem"] == "Maven" and ":" in c["name"]:
        out["group"], out["name"] = c["name"].split(":", 1)
    else:
        out["name"] = c["name"]
    if c["pinned"]:
        out["version"] = c["version"]
    out["purl"] = c["purl"]
    out["scope"] = "required" if c["scope"] == "runtime" else "optional"
    lic = licenses(c.get("license"))
    if lic:
        out["licenses"] = lic
    props = [{"name": "ey:source", "value": c["source"]}]
    if c["version"] and not c["pinned"]:
        props.append({"name": "ey:version-constraint", "value": c["version"]})
    out["properties"] = props
    return out


def build_bom(root: Path, comps: list[dict], timestamp: str) -> dict:
    components = sorted((cdx_component(c) for c in comps), key=lambda x: x["bom-ref"])
    app = {"type": "application", "bom-ref": "root-application", "name": root.name or "repository"}
    digest = hashlib.sha256(json.dumps([app, components], sort_keys=True).encode("utf-8")).digest()
    return {"bomFormat": "CycloneDX", "specVersion": "1.5",
            "serialNumber": f"urn:uuid:{uuid.UUID(bytes=digest[:16], version=5)}", "version": 1,
            "metadata": {"timestamp": timestamp,
                         "tools": {"components": [{"type": "application", "name": TOOL, "version": VERSION}]},
                         "component": app},
            "components": components}


def dump(doc: dict) -> str:
    return json.dumps(doc, indent=2, ensure_ascii=False) + "\n"


def licence_md(summary: dict, comps: list[dict], written: str | None) -> str:
    out = ["# SBOM licence summary", "",
           f"- {summary['components']} components from {len(summary['manifests'])} manifests/lockfiles "
           f"({', '.join(f'{k} {v}' for k, v in summary['by_ecosystem'].items()) or 'none found'})",
           f"- Licences known for {summary['components'] - summary['unknown_licences']}, "
           f"unknown for {summary['unknown_licences']}",
           f"- CycloneDX 1.5 file: {written or 'not written (use --cyclonedx or --save)'}"]
    if summary["parse_errors"]:
        out.append(f"- Could not parse: {', '.join(summary['parse_errors'])}")
    if summary["licences"]:
        out += ["", "| Licence | Components |", "|---|---|"]
        out += [f"| {ey._cell(k)} | {v} |" for k, v in summary["licences"].items()]
    unknown = [c for c in comps if not c.get("license")]
    if unknown:
        out += ["", "## Components with no licence data", ""]
        out += [f"- `{c['purl']}` ({c['source']})" for c in unknown[:50]]
        if len(unknown) > 50:
            out.append(f"- _…and {len(unknown) - 50} more. Use `--format json` for the full list._")
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = ey.build_parser(TOOL, VERSION, __doc__, EPILOG, formats=("md", "json"))
    ap.add_argument("--cyclonedx", nargs="?", const="", metavar="FILE",
                    help=f"write the raw CycloneDX JSON to FILE (default <path>/{DEFAULT_FILE})")
    ap.add_argument("--timestamp", help="metadata.timestamp, ISO 8601 (default SOURCE_DATE_EPOCH, else now)")
    args = ap.parse_args(argv)

    def go() -> int:
        root = ey.target_root(args)
        profile = ey.load_profile(args, root)
        stamp = parse_timestamp(args.timestamp)
        files = ey.iter_files(root, args.include, args.exclude, skip_generated=False)  # lockfiles look generated
        comps, manifests, errors = parsers.collect_components(root, files)
        bom = build_bom(root, comps, stamp)
        written = None
        if args.cyclonedx is not None or args.save:
            dest = Path(args.cyclonedx) if args.cyclonedx else ey.inside_repo(root, DEFAULT_FILE, DEFAULT_FILE)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(dump(bom), encoding="utf-8")
            try:
                written = ey.posix_rel(dest, root)
            except ValueError:  # outside --path: report it as given
                written = dest.as_posix()
            ey.log(args, f"wrote {dest}")
        lic = Counter(c["license"] for c in comps if c.get("license"))
        summary = {"components": len(comps), "manifests": manifests, "parse_errors": errors,
                   "by_ecosystem": dict(sorted(Counter(c["ecosystem"] for c in comps).items())),
                   "by_scope": dict(sorted(Counter(x["scope"] for x in bom["components"]).items())),
                   "licences": dict(sorted(lic.items(), key=lambda kv: (-kv[1], kv[0]))),
                   "unknown_licences": sum(1 for c in comps if not c.get("license")),
                   "serial_number": bom["serialNumber"], "cyclonedx_file": written}
        report = ey.make_report(TOOL, VERSION, str(args.path), summary, [], {"cyclonedx": bom})
        return ey.emit(args, report, licence_md(summary, comps, written), None, root, profile)

    return ey.run_main(go)


if __name__ == "__main__":
    sys.exit(main())
