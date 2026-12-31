#!/usr/bin/env python3
"""Check that the code that is written or touched is in English.

Rule (CLAUDE.md, "Codice in inglese"): identifiers, file names, keys, comments and docstrings are
English; the kanban, the wiki, the documents for people and the strings shown in the interface stay
Italian. The rule is transitional: it applies to new or touched code, so by default only the lines
added or modified against `origin/main` are read.

Modes
  (default) --changed   files changed against the merge-base with `origin/main`, plus the working tree
                        and untracked files; only the added or modified lines (`git diff -U0`) and the
                        base names of new or renamed files are reported
  --whole-files         same files, read in full
  --paths P [P ...]     read the given files or directories in full (measurement)
  --json                print counts per file and per category as JSON

Severity comes from `english_code_check.severity` in `factory.config.yaml`: `warning` prints the
findings and exits 0, `error` exits 1 when there is one (the switch is a decision of the maintainer).
`--severity` overrides it. Reading zero files with `--paths` always exits 1: a green on empty input is
not accepted. With `--changed` and no changed code file the script says so and exits 0.

What is read, by language
  .py                   identifiers (`tokenize`), comments, docstrings of module, class and function (`ast`)
  .ts .tsx .js .mjs .cjs  identifiers, JSX attribute names, `//` and `/* */` comments (own lexer that
                        skips strings, template literals, regular expressions and JSX text)
  .sh                   comments, function names, assigned variable names
  file names            base name of new or renamed files in `--changed`; every path component with `--paths`
Other file types are ignored and the script says how many.

What is NOT read, on purpose
  * string literals (also f-strings and template literals) and JSX text: they are the strings shown to
    people, that is content, not code;
  * `management/`, `wiki/`, `raw/`, Markdown files, `visual/static/dist/`, `node_modules/`,
    `__pycache__/`. The exclusions are printed, never silent;
  * quoted keys and the keys of YAML and JSON files: they are confused with content, and the keys of
    `factory.config.yaml` are a handle of the derived factories (risk declared in the epic). Keys written
    as names (attributes, named arguments, unquoted object keys) are identifiers and are read.

Method
  * identifier: a word of the closed list `ITALIAN_WORDS` (`italian_words.py`, shared with
    `check_visual_english.py`) after splitting on `_` and camel case;
  * comment or docstring: Italian prose, recognised with an index of Italian function words (articles,
    articulated prepositions, conjunctions, `non`, `che`, ...). It needs at least MIN_WORDS words, at least
    MIN_DISTINCT distinct function words and a share of at least MIN_SHARE of the words. Consecutive comment
    lines are judged as one block. One-word comments, a quoted identifier or a short line do not trigger.

Known limits
  * false positives: words equal in Italian and in another language, proper nouns, names defined by
    modules of others that are imported (`from voice.review import direttive`);
  * false negatives: words outside the closed list, short prose (under the thresholds), quoted keys,
    JSX in files that are not `.tsx`, generic arrow functions `<T,>(x) =>` in `.tsx` (read as JSX).

Usage: python3 tools/lint/check_english_code.py [--changed | --whole-files | --paths P...] [--json]
"""
from __future__ import annotations

import argparse
import ast
import bisect
import io
import json
import keyword
import re
import subprocess
import sys
import tokenize
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from italian_words import ITALIAN_WORDS, words  # noqa: E402

PY_EXT = {".py"}
JS_EXT = {".ts", ".tsx", ".js", ".mjs", ".cjs"}
SH_EXT = {".sh"}
CODE_EXT = PY_EXT | JS_EXT | SH_EXT
EXCLUDED_DIRS = ("management/", "wiki/", "raw/", "visual/static/dist/", "node_modules/", "__pycache__/")
EXCLUDED_NOTE = ", ".join(EXCLUDED_DIRS) + ", *.md"
SEVERITIES = ("warning", "error")

# Prose detection. A comment is Italian when it has enough words, and enough distinct function words,
# and they are a large enough share of the words. A short line with a single "il" is not enough:
# English text with a stray function word must not trigger, and a quoted identifier is one word.
MIN_WORDS = 4
MIN_DISTINCT = 2
MIN_SHARE = 0.20
FUNCTION_WORDS = frozenset("""
il lo la le gli un una uno dei del della delle degli dello dal dalla dai dalle nel nella nei nelle
sul sulla sui sulle al alla alle ai agli allo di da per tra fra che non ma sono viene vengono
perche' perché cosi' così quando dove piu' più questo questa questi queste quello quella cui gia' già
senza sempre mai e' è anche ogni tutti tutte tutto dopo oppure quindi poi sia essere hanno puo' può deve
devono
""".split())
_WORD = re.compile(r"[^\W\d_]+'?")


def is_italian_prose(text: str) -> bool:
    tokens = _WORD.findall(text.lower())
    if len(tokens) < MIN_WORDS:
        return False
    hits = [t for t in tokens if t in FUNCTION_WORDS]
    return len(set(hits)) >= MIN_DISTINCT and len(hits) / len(tokens) >= MIN_SHARE


class Scan:
    """What a single file yields: identifiers, comment blocks, docstrings (with line ranges)."""

    def __init__(self) -> None:
        self.identifiers: list[tuple[str, int]] = []
        self.comments: list[tuple[str, int, int]] = []
        self.docstrings: list[tuple[str, int, int]] = []
        self.note = ""

    def merge_comments(self) -> None:
        merged: list[list] = []
        for text, start, end in sorted(self.comments, key=lambda c: c[1]):
            if merged and start <= merged[-1][2] + 1:
                merged[-1][0] += "\n" + text
                merged[-1][2] = max(merged[-1][2], end)
            else:
                merged.append([text, start, end])
        self.comments = [(t, s, e) for t, s, e in merged]


# ------------------------------------------------------------------------------------------ Python

def scan_python(text: str) -> Scan:
    out = Scan()
    fstring_start = getattr(tokenize, "FSTRING_START", None)
    fstring_end = getattr(tokenize, "FSTRING_END", None)
    depth = 0
    try:
        for tok in tokenize.generate_tokens(io.StringIO(text).readline):
            if tok.type == fstring_start:
                depth += 1
            elif tok.type == fstring_end:
                depth -= 1
            elif depth > 0:
                continue  # the inside of an f-string literal is a string shown to people
            elif tok.type == tokenize.COMMENT:
                out.comments.append((tok.string[1:], tok.start[0], tok.end[0]))
            elif tok.type == tokenize.NAME and not keyword.iskeyword(tok.string):
                out.identifiers.append((tok.string, tok.start[0]))
    except (tokenize.TokenError, IndentationError, SyntaxError) as exc:
        out.note = f"not fully tokenized ({type(exc).__name__})"
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        out.note = out.note or "docstrings not read (syntax error)"
        return out
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            first = node.body[0] if node.body else None
            if (isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant)
                    and isinstance(first.value.value, str)):
                out.docstrings.append((first.value.value, first.lineno, getattr(first, "end_lineno", first.lineno)))
    return out


# ------------------------------------------------------------------------------------------ JS / TS

_IDENT = re.compile(r"[A-Za-z_$][\w$]*")
_JSX_TAG = re.compile(r"[\w$.:-]+")
_JSX_TEXT_END = re.compile(r"[<{]")
_KEYWORDS_BEFORE_EXPR = {"return", "case", "default", "yield", "await", "else", "do", "in", "of", "typeof", "void"}
_OPS_BEFORE_EXPR = set("(,=:?&|!{[;+-*%<>~^")


class JsLexer:
    """Small lexer: yields identifiers and comments, skips strings, templates, regexes, JSX text."""

    def __init__(self, text: str, jsx: bool) -> None:
        self.s = text
        self.n = len(text)
        self.i = 0
        self.jsx = jsx
        self.out = Scan()
        self.starts = [0] + [m.end() for m in re.finditer("\n", text)]

    def line(self, pos: int) -> int:
        return bisect.bisect_right(self.starts, pos)

    def run(self) -> Scan:
        self.code(False)
        return self.out

    def skip_ws(self) -> None:
        while self.i < self.n and self.s[self.i] in " \t\r\n":
            self.i += 1

    def skip_string(self, quote: str, multiline: bool = False) -> None:
        s, n = self.s, self.n
        self.i += 1
        while self.i < n:
            c = s[self.i]
            if c == "\\":
                self.i += 2
            elif c == quote:
                self.i += 1
                return
            elif c == "\n" and not multiline:
                return
            else:
                self.i += 1

    def skip_regex(self) -> None:
        s, n = self.s, self.n
        self.i += 1
        in_class = False
        while self.i < n:
            c = s[self.i]
            if c == "\\":
                self.i += 2
                continue
            if c == "\n":
                return
            if c == "[":
                in_class = True
            elif c == "]":
                in_class = False
            elif c == "/" and not in_class:
                self.i += 1
                while self.i < n and (s[self.i].isalnum()):
                    self.i += 1
                return
            self.i += 1

    def template(self) -> None:
        s, n = self.s, self.n
        self.i += 1
        while self.i < n:
            c = s[self.i]
            if c == "\\":
                self.i += 2
            elif c == "`":
                self.i += 1
                return
            elif c == "$" and s.startswith("${", self.i):
                self.i += 2
                self.code(True)
                self.i += 1  # the closing brace
            else:
                self.i += 1

    def comment_line(self) -> None:
        end = self.s.find("\n", self.i)
        end = self.n if end < 0 else end
        self.out.comments.append((self.s[self.i + 2:end], self.line(self.i), self.line(self.i)))
        self.i = end

    def comment_block(self) -> None:
        end = self.s.find("*/", self.i + 2)
        stop = self.n if end < 0 else end + 2
        body = self.s[self.i + 2:(self.n if end < 0 else end)]
        self.out.comments.append((body, self.line(self.i), self.line(max(stop - 1, self.i))))
        self.i = stop

    def code(self, stop_on_brace: bool) -> None:
        s, n = self.s, self.n
        depth = 0
        prev: tuple = ("start",)
        while self.i < n:
            c = s[self.i]
            if c in " \t\r\n":
                self.i += 1
                continue
            two = s[self.i:self.i + 2]
            if two == "//":
                self.comment_line()
                continue
            if two == "/*":
                self.comment_block()
                continue
            if c in "\"'":
                self.skip_string(c)
                prev = ("str",)
                continue
            if c == "`":
                self.template()
                prev = ("str",)
                continue
            if c == "/":
                if prev == ("start",) or (prev[0] == "op" and prev[1] not in ")]}") or \
                        (prev[0] == "id" and prev[1] in _KEYWORDS_BEFORE_EXPR):
                    self.skip_regex()
                    prev = ("str",)
                else:
                    self.i += 1
                    prev = ("op", "/")
                continue
            m = _IDENT.match(s, self.i)
            if m:
                self.out.identifiers.append((m.group(), self.line(self.i)))
                prev = ("id", m.group())
                self.i = m.end()
                continue
            if c.isdigit():
                while self.i < n and (s[self.i].isalnum() or s[self.i] in "._"):
                    self.i += 1
                prev = ("num",)
                continue
            if c == "<" and self.jsx and self.i + 1 < n and (s[self.i + 1].isalpha() or s[self.i + 1] in ">_$") \
                    and (prev == ("start",) or (prev[0] == "op" and prev[1] in _OPS_BEFORE_EXPR)
                         or (prev[0] == "id" and prev[1] in _KEYWORDS_BEFORE_EXPR)):
                self.jsx_element()
                prev = ("str",)
                continue
            if c == "{":
                depth += 1
            elif c == "}":
                if depth == 0 and stop_on_brace:
                    return
                depth = max(0, depth - 1)
            prev = ("op", c)
            self.i += 1

    def expression(self) -> None:
        """At `{` of a JSX expression: read the code up to the matching `}`."""
        self.i += 1
        self.code(True)
        self.i += 1

    def jsx_element(self) -> None:
        s, n = self.s, self.n
        self.i += 1
        if self.i < n and s[self.i] == ">":
            self.i += 1
            self.jsx_children()
            return
        m = _JSX_TAG.match(s, self.i)
        if m:
            self.out.identifiers.append((m.group().replace("-", "_"), self.line(self.i)))
            self.i = m.end()
        while self.i < n:
            self.skip_ws()
            if self.i >= n:
                return
            c = s[self.i]
            if s.startswith("/>", self.i):
                self.i += 2
                return
            if c == ">":
                self.i += 1
                break
            if c == "{":
                self.expression()
                continue
            m = _JSX_TAG.match(s, self.i)
            if m:
                self.out.identifiers.append((m.group().replace("-", "_"), self.line(self.i)))
                self.i = m.end()
                self.skip_ws()
                if self.i < n and s[self.i] == "=":
                    self.i += 1
                    self.skip_ws()
                    if self.i < n and s[self.i] in "\"'":
                        self.skip_string(s[self.i], multiline=True)
                    elif self.i < n and s[self.i] == "{":
                        self.expression()
                    elif self.i < n and s[self.i] == "<":
                        self.jsx_element()
                continue
            self.i += 1
        self.jsx_children()

    def jsx_children(self) -> None:
        s, n = self.s, self.n
        while self.i < n:
            m = _JSX_TEXT_END.search(s, self.i)
            if not m:
                self.i = n
                return
            self.i = m.start()  # the text before is JSX text: a string shown to people
            if s.startswith("</", self.i):
                end = s.find(">", self.i)
                self.i = n if end < 0 else end + 1
                return
            if s[self.i] == "<":
                self.jsx_element()
            else:
                self.expression()


def scan_js(text: str, jsx: bool) -> Scan:
    return JsLexer(text, jsx).run()


# ------------------------------------------------------------------------------------------ shell

_SH_PATTERNS = [
    re.compile(r"^\s*(?:function\s+)?([A-Za-z_]\w*)\s*\(\)"),
    re.compile(r"^\s*function\s+([A-Za-z_]\w*)"),
    re.compile(r"(?:^|[\s;])(?:(?:export|local|readonly|declare)\s+)?([A-Za-z_]\w*)\+?="),
    re.compile(r"\bfor\s+([A-Za-z_]\w*)\s+in\b"),
]
_HEREDOC = re.compile(r"<<-?\s*['\"]?(\w+)['\"]?")


def scan_shell(text: str) -> Scan:
    out = Scan()
    heredoc = None
    for number, line in enumerate(text.splitlines(), 1):
        if heredoc:
            if line.strip() == heredoc:
                heredoc = None
            continue
        if number == 1 and line.startswith("#!"):
            continue
        quote = None
        code = line
        i = 0
        while i < len(line):
            c = line[i]
            if quote:
                if c == "\\" and quote == '"':
                    i += 2
                    continue
                if c == quote:
                    quote = None
            elif c in "'\"":
                quote = c
            elif c == "\\":
                i += 2
                continue
            elif c == "#" and (i == 0 or line[i - 1] in " \t;|&("):
                out.comments.append((line[i + 1:], number, number))
                code = line[:i]
                break
            i += 1
        bare = re.sub(r"'[^']*'|\"(?:[^\"\\]|\\.)*\"", '""', code)
        for pattern in _SH_PATTERNS:
            for m in pattern.finditer(bare):
                out.identifiers.append((m.group(1), number))
        m = _HEREDOC.search(bare)
        if m:
            heredoc = m.group(1)
    return out


# ------------------------------------------------------------------------------------------ findings

def scan_file(path: Path) -> Scan:
    text = path.read_bytes().decode("utf-8", errors="replace")
    if path.suffix in PY_EXT:
        out = scan_python(text)
    elif path.suffix in JS_EXT:
        out = scan_js(text, jsx=path.suffix == ".tsx")
    else:
        out = scan_shell(text)
    out.merge_comments()
    return out


def name_findings(parts: list[str]) -> list[str]:
    found = []
    for part in parts:
        stem = part.rsplit(".", 1)[0] if "." in part else part
        if words(stem) & ITALIAN_WORDS:
            found.append(part)
    return found


def file_findings(rel: str, scan: Scan, lines: set[int] | None, name_parts: list[str]) -> list[dict]:
    """Findings of one file. `lines` None = every line; otherwise only the ones in the set."""
    def touched(start: int, end: int) -> bool:
        return lines is None or any(n in lines for n in range(start, end + 1))

    found = []
    for part in name_findings(name_parts):
        found.append({"file": rel, "line": 0, "category": "file-name", "detail": f"Italian file or directory name `{part}`"})
    seen = set()
    for name, line in scan.identifiers:
        if (name, line) in seen or not touched(line, line):
            continue
        seen.add((name, line))
        hit = sorted(words(name) & ITALIAN_WORDS)
        if hit:
            found.append({"file": rel, "line": line, "category": "identifier",
                          "detail": f"`{name}` (Italian: {', '.join(hit)})"})
    for category, blocks in (("comment", scan.comments), ("docstring", scan.docstrings)):
        for text, start, end in blocks:
            if touched(start, end) and is_italian_prose(text):
                snippet = " ".join(text.split())[:60]
                found.append({"file": rel, "line": start, "category": category, "detail": f"Italian prose: \"{snippet}\""})
    return found


# ------------------------------------------------------------------------------------------ git

def git(root: Path, *args: str) -> str:
    result = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {result.stderr.strip()}")
    return result.stdout


def merge_base(root: Path, base: str) -> tuple[str, str]:
    try:
        return git(root, "merge-base", "HEAD", base).strip(), ""
    except RuntimeError:
        return "HEAD", f"no merge-base with `{base}`: comparing with HEAD and the working tree"


def parse_added_lines(diff: str) -> dict[str, set[int]]:
    added: dict[str, set[int]] = {}
    current = None
    for line in diff.splitlines():
        if line.startswith("+++ "):
            current = None if line.endswith("/dev/null") else line[6:]
            if current is not None:
                added.setdefault(current, set())
        elif line.startswith("@@") and current is not None:
            m = re.match(r"@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@", line)
            if m:
                start = int(m.group(1))
                count = int(m.group(2)) if m.group(2) is not None else 1
                added[current].update(range(start, start + count))
    return added


def changed_files(root: Path, base: str) -> tuple[dict[str, set[int] | None], set[str], str]:
    """(path -> added lines or None for the whole file, new or renamed paths, note)."""
    mb, note = merge_base(root, base)
    status = git(root, "diff", "--name-status", "--find-renames", mb)
    diff = git(root, "diff", "-U0", "--no-color", "--find-renames", mb)
    added = parse_added_lines(diff)
    files: dict[str, set[int] | None] = {}
    new_names: set[str] = set()
    for row in status.splitlines():
        cols = row.split("\t")
        code, path = cols[0][0], cols[-1]
        if code == "D":
            continue
        files[path] = added.get(path, set())
        if code in "AR":
            new_names.add(path)
    for path in git(root, "ls-files", "--others", "--exclude-standard").splitlines():
        files[path] = None
        new_names.add(path)
    return files, new_names, note


def excluded(rel: str) -> bool:
    return any(rel.startswith(d) or f"/{d}" in f"/{rel}" for d in EXCLUDED_DIRS)


def expand_paths(root: Path, given: list[str]) -> list[str]:
    found = []
    for item in given:
        p = Path(item)
        p = p if p.is_absolute() else root / p
        files = sorted(p.rglob("*")) if p.is_dir() else [p]
        for f in files:
            if f.is_file():
                try:
                    found.append(f.resolve().relative_to(root.resolve()).as_posix())
                except ValueError:
                    found.append(f.as_posix())
    return found


def read_severity(root: Path) -> tuple[str, str]:
    """(severity, note) from `english_code_check.severity`; missing = warning."""
    config = root / "factory.config.yaml"
    if not config.exists():
        return "warning", "no factory.config.yaml: severity warning"
    inside = False
    for line in config.read_text(encoding="utf-8").splitlines():
        if re.match(r"^english_code_check:", line):
            inside = True
        elif inside and re.match(r"^\S", line) and not line.startswith("#"):
            inside = False
        elif inside:
            m = re.match(r"^\s+severity:\s*['\"]?(\w+)['\"]?", line)
            if m:
                return m.group(1), ""
    return "warning", "english_code_check.severity not set: severity warning"


# ------------------------------------------------------------------------------------------ main

def run(root: Path, mode: str, paths: list[str], base: str) -> dict:
    ignored: Counter = Counter()
    excluded_count = 0
    candidates: dict[str, set[int] | None] = {}
    new_names: set[str] = set()
    note = ""
    if mode == "paths":
        for rel in expand_paths(root, paths):
            candidates[rel] = None
            new_names.add(rel)
    else:
        candidates, new_names, note = changed_files(root, base)
        if mode == "whole-files":
            candidates = {k: None for k in candidates}
    findings: list[dict] = []
    per_file: dict[str, dict] = {}
    n_read = n_ids = n_blocks = 0
    notes = []
    for rel in sorted(candidates):
        if excluded(rel) or rel.endswith(".md"):
            excluded_count += 1
            continue
        path = Path(rel) if Path(rel).is_absolute() else root / rel
        if path.suffix not in CODE_EXT:
            ignored[path.suffix or "(no extension)"] += 1
            continue
        if not path.is_file():
            continue
        scan = scan_file(path)
        n_read += 1
        n_ids += len(scan.identifiers)
        n_blocks += len(scan.comments) + len(scan.docstrings)
        if scan.note:
            notes.append(f"{rel}: {scan.note}")
        parts = rel.split("/") if mode == "paths" else [rel.split("/")[-1]]
        found = file_findings(rel, scan, candidates[rel], parts if rel in new_names else [])
        findings.extend(found)
        if found:
            per_file[rel] = dict(Counter(f["category"] for f in found))
    return {"mode": mode, "files_read": n_read, "identifiers": n_ids, "comment_blocks": n_blocks,
            "excluded": excluded_count, "ignored_types": dict(ignored), "findings": findings,
            "per_file": per_file, "totals": dict(Counter(f["category"] for f in findings)),
            "notes": ([note] if note else []) + notes}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    group = ap.add_mutually_exclusive_group()
    group.add_argument("--changed", action="store_true", help="added or modified lines against origin/main (default)")
    group.add_argument("--whole-files", action="store_true", help="changed files, read in full")
    group.add_argument("--paths", nargs="+", metavar="PATH", help="files or directories, read in full")
    ap.add_argument("--base", default="origin/main", help="revision to compare with (default origin/main)")
    ap.add_argument("--json", action="store_true", help="print counts per file and per category")
    ap.add_argument("--severity", choices=SEVERITIES, help="override english_code_check.severity")
    args = ap.parse_args(argv)
    root = args.root.resolve()
    mode = "paths" if args.paths else "whole-files" if args.whole_files else "changed"
    severity, severity_note = (args.severity, "") if args.severity else read_severity(root)
    if severity not in SEVERITIES:
        print(f"ERROR: english_code_check.severity `{severity}` is not one of {', '.join(SEVERITIES)}", file=sys.stderr)
        return 2
    try:
        result = run(root, mode, args.paths or [], args.base)
    except RuntimeError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    result["severity"] = severity
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(f"english code check [{mode}, severity {severity}]: {result['files_read']} code files read, "
              f"{result['identifiers']} identifiers, {result['comment_blocks']} comment/docstring blocks")
        print(f"  not read on purpose: string literals and JSX text, quoted keys, YAML/JSON keys; "
              f"excluded paths: {EXCLUDED_NOTE} ({result['excluded']} file(s) skipped)")
        if result["ignored_types"]:
            kinds = ", ".join(f"{k}: {v}" for k, v in sorted(result["ignored_types"].items()))
            print(f"  ignored file types (not code the check reads): {kinds}")
        for note in ([severity_note] if severity_note else []) + result["notes"]:
            print(f"  note: {note}")
        for f in result["findings"]:
            where = f"{f['file']}:{f['line']}" if f["line"] else f["file"]
            print(f"  {where}: [{f['category']}] {f['detail']}")
        print(f"{len(result['findings'])} finding(s)")
    if result["files_read"] == 0:
        if mode == "paths":
            print("ERROR: no file read, the check cannot be green on empty input", file=sys.stderr)
            return 1
        if not args.json:
            print("no changed code file: nothing to check")
        return 0
    return 1 if (result["findings"] and severity == "error") else 0


if __name__ == "__main__":
    try:  # Windows cp1252 console
        from lint_comune import stdout_utf8; stdout_utf8()
    except ImportError:
        pass
    sys.exit(main())
