"""Shared helpers for EY SDLC toolkit scripts and build tools.

AUTHORED in shared/python/ and VENDORED into every toolkit skill's scripts/
folder by tools/sync.py. Edit only the shared copy.
Standard library only (Python 3.10+).
"""
from __future__ import annotations

import re

__all__ = ["YamlError", "parse_yaml", "load_yaml", "split_frontmatter"]


# --------------------------------------------------------------------------
# YAML subset parser
# --------------------------------------------------------------------------
# Supports what catalog.yaml, SKILL.md frontmatter, profile.yaml and evals use:
# block mappings and sequences, flow {} and [], quoted and plain scalars,
# block scalars (| |- > >-), comments. Anchors, aliases, tags, multi-document
# streams and complex keys raise YamlError instead of being misread.


class YamlError(ValueError):
    """Input is not valid YAML or is outside the supported subset."""


_INT = re.compile(r"^[-+]?(0|[1-9]\d*)$")
_FLOAT = re.compile(r"^[-+]?(\d+\.\d*|\.\d+)([eE][-+]?\d+)?$")
_ESC = {"n": "\n", "t": "\t", "r": "\r", "0": "\0", "\\": "\\", '"': '"', "/": "/", " ": " "}


def _strip_comment(s: str) -> str:
    """Remove a trailing ' # comment' that is outside quotes."""
    q = None
    for i, c in enumerate(s):
        if q:
            if c == q:
                q = None
        elif c in "\"'" and (i == 0 or s[i - 1] in " [{,:"):
            q = c
        elif c == "#" and (i == 0 or s[i - 1] in " \t"):
            return s[:i].rstrip()
    return s.rstrip()


def _plain(tok: str, no: int):
    if not tok:
        return None
    if tok[0] in "&*!%@`|>" or tok.startswith(("? ", "--- ")):
        raise YamlError(f"line {no}: unsupported YAML construct {tok[:12]!r}")
    low = tok.lower()
    if low in ("null", "~"):
        return None
    if low == "true":
        return True
    if low == "false":
        return False
    if _INT.match(tok):
        return int(tok)
    if _FLOAT.match(tok):
        return float(tok)
    return tok


def _quoted(s: str, pos: int, no: int) -> tuple[str, int]:
    """Parse a quoted scalar starting at s[pos]; return (value, index after)."""
    q = s[pos]
    out = []
    i = pos + 1
    while i < len(s):
        c = s[i]
        if q == "'":
            if c == "'":
                if i + 1 < len(s) and s[i + 1] == "'":
                    out.append("'")
                    i += 2
                    continue
                return "".join(out), i + 1
            out.append(c)
        else:
            if c == "\\":
                n = s[i + 1 : i + 2]
                if n == "u":
                    out.append(chr(int(s[i + 2 : i + 6], 16)))
                    i += 6
                    continue
                if n not in _ESC:
                    raise YamlError(f"line {no}: bad escape \\{n}")
                out.append(_ESC[n])
                i += 2
                continue
            if c == '"':
                return "".join(out), i + 1
            out.append(c)
        i += 1
    raise YamlError(f"line {no}: unterminated quoted string")


def _flow(s: str, no: int):
    """Parse a complete flow value (or scalar) from a single line."""
    pos = 0

    def ws():
        nonlocal pos
        while pos < len(s) and s[pos] == " ":
            pos += 1

    def plain(stops: str) -> str:
        nonlocal pos
        start = pos
        while pos < len(s) and s[pos] not in stops:
            if s[pos] == ":" and ":" in stops and (pos + 1 == len(s) or s[pos + 1] in " ,]}"):
                break
            pos += 1
        return s[start:pos].strip()

    def value(stops: str, key: bool = False):
        nonlocal pos
        ws()
        if pos >= len(s):
            return None
        c = s[pos]
        if c in "\"'":
            v, pos = _quoted(s, pos, no)
            return v
        if c == "[" and not key:
            pos += 1
            out = []
            ws()
            if pos < len(s) and s[pos] == "]":
                pos += 1
                return out
            while True:
                out.append(value(",]"))
                ws()
                if pos < len(s) and s[pos] == ",":
                    pos += 1
                    ws()
                    if pos < len(s) and s[pos] == "]":
                        pos += 1
                        return out
                    continue
                if pos < len(s) and s[pos] == "]":
                    pos += 1
                    return out
                raise YamlError(f"line {no}: expected , or ] in flow sequence")
        if c == "{" and not key:
            pos += 1
            out = {}
            ws()
            if pos < len(s) and s[pos] == "}":
                pos += 1
                return out
            while True:
                k = value(":,}", key=True)
                ws()
                if pos < len(s) and s[pos] == ":":
                    pos += 1
                    v = value(",}")
                else:
                    v = None
                if k in out:
                    raise YamlError(f"line {no}: duplicate key {k!r}")
                out[k] = v
                ws()
                if pos < len(s) and s[pos] == ",":
                    pos += 1
                    ws()
                    if pos < len(s) and s[pos] == "}":
                        pos += 1
                        return out
                    continue
                if pos < len(s) and s[pos] == "}":
                    pos += 1
                    return out
                raise YamlError(f"line {no}: expected , or }} in flow mapping")
        return _plain(plain(stops), no)

    v = value("")
    ws()
    if pos != len(s):
        raise YamlError(f"line {no}: unexpected text after value: {s[pos:]!r}")
    return v


def _split_key(text: str, no: int):
    """Split 'key: rest' -> (key, rest). Returns None if text is not a mapping entry."""
    if text[0] in "\"'":
        key, i = _quoted(text, 0, no)
        if i < len(text) and text[i] == ":" and (i + 1 == len(text) or text[i + 1] == " "):
            return key, text[i + 1 :].strip()
        return None
    if text[0] in "[{":
        return None
    m = re.match(r"^([^:#]+?):(\s|$)", text)
    if not m:
        return None
    key = m.group(1).strip()
    if key.startswith("? "):
        raise YamlError(f"line {no}: complex keys are not supported")
    return key, text[m.end() :].strip()


class _Parser:
    def __init__(self, text: str):
        self.lines = []
        for no, raw in enumerate(text.splitlines(), 1):
            lead = raw[: len(raw) - len(raw.lstrip())]
            if "\t" in lead and raw.strip():
                raise YamlError(f"line {no}: tab indentation is not allowed")
            self.lines.append([no, raw])
        self.i = 0

    def peek(self):
        while self.i < len(self.lines):
            no, raw = self.lines[self.i]
            t = raw.strip()
            if t and not t.startswith("#"):
                return len(raw) - len(raw.lstrip(" ")), t, no
            self.i += 1
        return None

    def parse(self):
        p = self.peek()
        if p and p[1] == "---":
            self.i += 1
            p = self.peek()
        if p is None:
            return None
        if p[0] != 0:
            raise YamlError(f"line {p[2]}: document must start at column 0")
        v = self.block(0)
        p = self.peek()
        if p is not None:
            raise YamlError(f"line {p[2]}: unexpected content {p[1][:30]!r}")
        return v

    @staticmethod
    def _is_seq(t: str) -> bool:
        return t == "-" or t.startswith("- ")

    def block(self, ind: int):
        p = self.peek()
        if self._is_seq(p[1]):
            return self.seq(ind)
        if _split_key(p[1], p[2]) is None:
            # a bare scalar or flow value on its own line(s)
            self.i += 1
            return _flow(_strip_comment(p[1]), p[2])
        return self.map(ind)

    def seq(self, ind: int):
        out = []
        while True:
            p = self.peek()
            if p is None or p[0] < ind:
                return out
            pi, text, no = p
            if pi > ind:
                raise YamlError(f"line {no}: bad indentation")
            if not self._is_seq(text):
                return out
            rest = text[1:].lstrip()
            col = pi + (len(text) - len(rest))
            entry = _split_key(rest, no) if rest else None
            if entry is not None:
                # "- key: value" opens a mapping at the item's column
                self.lines[self.i][1] = " " * col + rest
                out.append(self.map(col))
                continue
            self.i += 1
            out.append(self.value(rest, pi, no, in_seq=True))

    def map(self, ind: int):
        out = {}
        while True:
            p = self.peek()
            if p is None or p[0] < ind:
                return out
            pi, text, no = p
            if pi > ind:
                raise YamlError(f"line {no}: bad indentation")
            if self._is_seq(text):
                return out
            kv = _split_key(text, no)
            if kv is None:
                raise YamlError(f"line {no}: expected 'key: value', got {text[:30]!r}")
            key, rest = kv
            if key in out:
                raise YamlError(f"line {no}: duplicate key {key!r}")
            self.i += 1
            out[key] = self.value(rest, ind, no)

    def value(self, rest: str, ind: int, no: int, in_seq: bool = False):
        rest = _strip_comment(rest)
        if rest == "":
            p = self.peek()
            if p and (p[0] > ind or (p[0] == ind and not in_seq and self._is_seq(p[1]))):
                return self.block(p[0])
            return None
        if rest[0] in "|>":
            return self.block_scalar(rest, ind, no)
        return _flow(rest, no)

    def block_scalar(self, head: str, ind: int, no: int) -> str:
        if head not in ("|", "|-", "|+", ">", ">-", ">+"):
            raise YamlError(f"line {no}: unsupported block scalar header {head!r}")
        style, chomp = head[0], head[1:]
        raw = []
        while self.i < len(self.lines):
            line = self.lines[self.i][1]
            if line.strip() and len(line) - len(line.lstrip(" ")) <= ind:
                break
            raw.append(line)
            self.i += 1
        indents = [len(x) - len(x.lstrip(" ")) for x in raw if x.strip()]
        bi = min(indents) if indents else 0
        body = [x[bi:] if x.strip() else "" for x in raw]
        trailing = 0
        while body and body[-1] == "":
            body.pop()
            trailing += 1
        if style == "|":
            text = "\n".join(body)
        else:
            parts, para = [], []
            for x in body:
                if x == "":
                    parts.append(" ".join(para))
                    para = []
                else:
                    para.append(x)
            parts.append(" ".join(para))
            text = "\n".join(parts)
        if chomp == "-" or not body:
            return text
        return text + "\n" * (1 + trailing if chomp == "+" else 1)


def parse_yaml(text: str):
    """Parse YAML in the supported subset. Raises YamlError outside it."""
    return _Parser(text).parse()


def load_yaml(text: str):
    """Parse YAML, preferring PyYAML when installed (consumer-side files)."""
    try:
        import yaml  # type: ignore[import-not-found]
    except ImportError:
        return parse_yaml(text)
    try:
        return yaml.safe_load(text)
    except yaml.YAMLError as e:  # pragma: no cover - depends on PyYAML
        raise YamlError(str(e)) from e


def split_frontmatter(text: str):
    """Return (frontmatter_dict, body_text). Raises YamlError when missing or invalid."""
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        raise YamlError("missing frontmatter: file must start with '---'")
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            meta = parse_yaml("".join(lines[1:i]))
            if not isinstance(meta, dict):
                raise YamlError("frontmatter must be a mapping")
            return meta, "".join(lines[i + 1 :])
    raise YamlError("frontmatter is not closed with '---'")
