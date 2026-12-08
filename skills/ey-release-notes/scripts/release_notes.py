#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Generate release notes / a CHANGELOG section from git history between two refs.

Parses Conventional Commits (type(scope)!: subject, plus BREAKING CHANGE: footers), groups them,
links issue keys and lists contributors (names only, never emails). Merge commits are skipped.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _ey_common as ey  # noqa: E402

TOOL, VERSION = "ey-release-notes", "1.0.0"
EPILOG = """examples:
  python3 scripts/release_notes.py --path .                           # latest tag..HEAD as markdown
  python3 scripts/release_notes.py --path . --version-label 1.4.0 >> CHANGELOG.md
  python3 scripts/release_notes.py --path . --from v1.2.0 --to v1.3.0 --format json
  python3 scripts/release_notes.py --path . --issue-url-template "https://jira.example.com/browse/{key}"

defaults:
  --from   latest tag reachable from the parent of --to (`git describe --tags --abbrev=0 <to>^`);
           all history when there is no tag
  --issue-pattern  profile integrations.issue_key_pattern, else [A-Z]+-\\d+
  --version-label  --to when it is not HEAD, else "Unreleased"

markdown output is the CHANGELOG section itself: "## <version> (<date>)" then grouped bullets.

findings: EY-RN-001 (info) for each non-conventional commit, so --fail-on never triggers exit 1.

exit codes: 0 ok, 2 usage error (bad ref, not a git repository, bad regex or URL template),
3 git missing
"""

DEFAULT_ISSUE_PATTERN = r"[A-Z]+-\d+"
CC = re.compile(r"^(?P<type>[A-Za-z]+)(?:\((?P<scope>[^()]*)\))?(?P<bang>!)?: (?P<subject>\S.*)$")
BREAKING_FOOTER = re.compile(r"^BREAKING[ -]CHANGE:\s*(.+)$", re.M)
# section title per type, in output order; breaking changes come first, non-conventional last
SECTIONS = [("feat", "Features"), ("fix", "Fixes"), ("perf", "Performance"), ("docs", "Documentation"),
            ("refactor", "Refactoring"), ("chore", "Chores"), ("ci", "CI"), ("build", "Build"),
            ("test", "Tests"), ("style", "Style"), ("revert", "Reverts")]
TYPE_TITLE = dict(SECTIONS)
BREAKING, OTHER = "Breaking changes", "Other changes"
ORDER = [BREAKING, *(t for _, t in SECTIONS), OTHER]


def parse_commit(sha: str, author: str, subject: str, body: str, issue_rx: re.Pattern) -> dict:
    """One commit as a dict: type/scope/breaking/notes when conventional, else type None."""
    m = CC.match(subject.strip())
    ctype = m.group("type").lower() if m else None
    conventional = ctype in TYPE_TITLE
    notes = [n.strip() for n in BREAKING_FOOTER.findall(body)] if conventional else []
    keys = list(dict.fromkeys(x.group(0) for x in issue_rx.finditer(f"{subject}\n{body}")))
    return {"sha": sha[:7], "author": author, "type": ctype if conventional else None,
            "scope": (m.group("scope") or None) if conventional else None,
            "subject": m.group("subject").strip() if conventional else subject.strip(),
            "breaking": conventional and (bool(m.group("bang")) or bool(notes)), "notes": notes, "issues": keys}


def section_of(c: dict) -> str:
    if c["breaking"]:
        return BREAKING
    return TYPE_TITLE.get(c["type"], OTHER)


def link_keys(text: str, issue_rx: re.Pattern, template: str | None) -> str:
    if not template:
        return text
    return issue_rx.sub(lambda m: f"[{m.group(0)}]({template.replace('{key}', m.group(0))})", text)


def entry_md(c: dict, issue_rx: re.Pattern, template: str | None) -> str:
    scope = f"**{c['scope']}:** " if c["scope"] else ""
    text = link_keys(c["subject"], issue_rx, template)
    if c["breaking"] and c["notes"]:
        text += " — " + link_keys("; ".join(c["notes"]), issue_rx, template)
    in_text = {m.group(0) for m in issue_rx.finditer("\n".join([c["subject"], *c["notes"]]))}
    extra = [k for k in c["issues"] if k not in in_text]
    refs = f" ({', '.join(link_keys(k, issue_rx, template) for k in extra)})" if extra else ""
    return f"- {scope}{text}{refs} ({c['sha']})"


def render_notes(version: str, date: str, sections: dict[str, list[dict]], contributors: list[str],
                 issue_rx: re.Pattern, template: str | None) -> str:
    out = [f"## {version} ({date})", ""]
    if not any(sections.values()):
        out += ["No changes.", ""]
    for title in ORDER:
        if sections.get(title):
            out += [f"### {title}", *(entry_md(c, issue_rx, template) for c in sections[title]), ""]
    if contributors:
        out += ["### Contributors", *(f"- {n}" for n in contributors), ""]
    return "\n".join(out)


def latest_tag(root: Path, to: str) -> str | None:
    """Latest tag reachable from the parent of `to`, so a tagged HEAD gets its own release's notes."""
    r = ey.run(["git", "describe", "--tags", "--abbrev=0", f"{to}^"], cwd=root, timeout=60)
    return r.stdout.strip() if r.returncode == 0 and r.stdout.strip() else None


def read_log(root: Path, rng: str) -> list[tuple[str, str, str, str]]:
    raw = ey.git(["log", "--no-merges", "--format=%H%x1f%an%x1f%s%x1f%b%x1e", rng], root, timeout=300)
    out = []
    for rec in raw.split("\x1e"):
        parts = rec.strip("\n").split("\x1f")
        if len(parts) == 4:
            out.append((parts[0], parts[1], parts[2], parts[3]))
    return out


def main(argv: list[str] | None = None) -> int:
    ap = ey.build_parser(TOOL, VERSION, __doc__, EPILOG, formats=("md", "json"))
    ap.add_argument("--from", dest="from_ref", metavar="TAG", help="start ref, exclusive (default: latest tag)")
    ap.add_argument("--to", dest="to_ref", default="HEAD", metavar="REF", help="end ref, inclusive (default: HEAD)")
    ap.add_argument("--issue-pattern", metavar="REGEX", help="issue key regex (default: profile, else [A-Z]+-\\d+)")
    ap.add_argument("--issue-url-template", metavar="URL", help="link issue keys, e.g. https://x/browse/{key}")
    ap.add_argument("--version-label", metavar="LABEL", help="heading label (default: --to, or Unreleased)")
    args = ap.parse_args(argv)

    def go() -> int:
        root = ey.target_root(args)
        profile = ey.load_profile(args, root)
        pattern = args.issue_pattern or ey.profile_get(profile, "integrations.issue_key_pattern", DEFAULT_ISSUE_PATTERN)
        try:
            issue_rx = re.compile(pattern)
        except re.error as e:
            raise ey.UsageError(f"invalid --issue-pattern {pattern!r}: {e}") from e
        template = args.issue_url_template
        if template and "{key}" not in template:
            raise ey.UsageError("--issue-url-template must contain {key}")
        ey.git(["rev-parse", "--is-inside-work-tree"], root, timeout=30)
        to = args.to_ref
        ey.git(["rev-parse", "--verify", "--quiet", f"{to}^{{commit}}"], root, timeout=30)
        frm = args.from_ref or latest_tag(root, to)
        if frm:
            ey.git(["rev-parse", "--verify", "--quiet", f"{frm}^{{commit}}"], root, timeout=30)
        commits = [parse_commit(*c, issue_rx) for c in read_log(root, f"{frm}..{to}" if frm else to)]
        commits.reverse()  # oldest first reads like a story; git log gives newest first
        date = ey.git(["log", "-1", "--format=%cs", to], root, timeout=30).strip()
        version = args.version_label or (to if to != "HEAD" else "Unreleased")
        sections: dict[str, list[dict]] = {t: [] for t in ORDER}
        for c in commits:
            sections[section_of(c)].append(c)
        contributors = sorted({c["author"] for c in commits if c["author"]}, key=str.casefold)
        issues = sorted({k for c in commits for k in c["issues"]})
        findings = [ey.finding(f"EY-RN-001:{c['sha']}", "EY-RN-001", "info",
                               f"Commit {c['sha']} is not a Conventional Commit: {c['subject'][:100]}",
                               recommendation="Listed under 'Other changes'. Use type(scope): subject, "
                                              "e.g. 'feat(api): add export', so it is grouped next time.",
                               commit=c["sha"])
                    for c in commits if c["type"] is None]
        md = render_notes(version, date, sections, contributors, issue_rx, template)
        summary = {"from": frm, "to": to, "version": version, "date": date, "commits": len(commits),
                   "conventional": len(commits) - len(findings), "non_conventional": len(findings),
                   "breaking": len(sections[BREAKING]), "contributors": len(contributors), "issues": len(issues),
                   "by_section": {t: len(v) for t, v in sections.items() if v}}
        artifacts = {"sections": {t: v for t, v in sections.items() if v}, "contributors": contributors,
                     "issues": issues, "markdown": md}
        report = ey.make_report(TOOL, VERSION, str(args.path), summary, findings, artifacts)
        return ey.emit(args, report, md, None, root, profile)

    return ey.run_main(go)


if __name__ == "__main__":
    sys.exit(main())
