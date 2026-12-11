"""Catalog of the commands, derived from CAPABILITIES.md and from .claude/commands/.

Pure module: no I/O at import time, every function receives the project root.

Format read (verified on the real CAPABILITIES.md, not assumed):

- the families are the `## Quando ...` headings (the leading «Quando» is removed); the
  `## §...` sections carry `| Aspetto | Valore |` tables with rows `| Comando | `/x` ... |`,
  and these too recognise the commands but with the family of the section;
- no table row starts with `` | `/ ``: the command is in the second cell
  (`| Health check | `/lint` + `wiki-lint` | si | ... |`). A cell can hold more than one
  (`/dev <TSK-id>`, `/storage` (alias `/minio`)) and the same command can appear in several
  rows: the first occurrence wins, the others are declared in `Catalog.repeated`;
- the pipe inside a cell is written `\\|` and does not separate cells;
- the existence of a command is a file `.claude/commands/<name>.md`;
- the argument of a command (TSK-1266) is derived from the same file: `argument-hint:` in the
  frontmatter, with the Claude Code command convention (`<x>` required, `[x]` optional, the
  first element decides). A command without `argument-hint` that reads `$ARGUMENTS` has an
  undeclared optional argument; with neither it takes no arguments. No hand-written list.

What the parser does not recognise does not vanish: a file in `.claude/commands/` without a row
in CAPABILITIES.md enters the `OTHER_COMMANDS` family with the description of its frontmatter. A
command cited in CAPABILITIES.md but without a file is not in the catalog (it cannot be launched):
it is in `Catalog.without_file`.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

CAPABILITIES = "CAPABILITIES.md"
COMMANDS_DIR = Path(".claude") / "commands"
OTHER_COMMANDS = "Altri comandi"
DESCRIPTION_MAX = 200

_HEADING = re.compile(r"^##\s+(.+?)\s*$")
_COMMAND = re.compile(r"`/([a-z][a-z0-9-]*)(?=[\s`])")
_CELL = re.compile(r"(?<!\\)\|")


class CatalogError(Exception):
    """CAPABILITIES.md or .claude/commands/ unreadable: no catalog to give."""


@dataclass(frozen=True)
class Entry:
    family: str
    name: str          # without the leading slash: `lint`
    description: str
    origin: str       # `CAPABILITIES.md:56` or `.claude/commands/<name>.md`
    file: str          # `.claude/commands/<name>.md`
    argument: "Argument | None" = None


@dataclass(frozen=True)
class Argument:
    name: str          # first element of the `argument-hint` without brackets: `TSK-id`, `target`
    description: str   # the whole `argument-hint`, or the reason if not declared
    required: bool

    def as_dict(self) -> dict:
        return {"name": self.name, "description": self.description}


@dataclass(frozen=True)
class Catalog:
    entries: tuple
    without_file: tuple  # (name, line) cited in CAPABILITIES.md without a command file
    repeated: tuple    # (name, line) occurrences after the first

    def names(self) -> list:
        return [v.name for v in self.entries]

    def by_family(self) -> dict:
        out: dict = {}
        for v in self.entries:
            out.setdefault(v.family, []).append(v)
        return out


def _brief(text: str) -> str:
    text = re.sub(r"\s+", " ", text.replace("`", "")).strip()
    if len(text) <= DESCRIPTION_MAX:
        return text
    return text[: DESCRIPTION_MAX - 1].rstrip() + "…"


def _cells(line: str) -> list:
    body = line.strip()
    body = body[1:] if body.startswith("|") else body
    body = body[:-1] if body.endswith("|") and not body.endswith("\\|") else body
    return [c.replace("\\|", "|").strip() for c in _CELL.split(body)]


def _separator(cells: list) -> bool:
    return bool(cells) and all(re.fullmatch(r":?-{3,}:?", c) for c in cells if c) and any(cells)


def commands_on_disk(root: Path) -> dict:
    """name -> relative path of the file, for the `.claude/commands/*.md` (non-recursive)."""
    directory = Path(root) / COMMANDS_DIR
    if not directory.is_dir():
        raise CatalogError(f"commands directory missing: {COMMANDS_DIR.as_posix()}")
    return {p.stem: (COMMANDS_DIR / p.name).as_posix() for p in sorted(directory.glob("*.md"))}


def file_description(root: Path, rel: str) -> str:
    """`description:` of the command frontmatter; empty if missing (nothing invented)."""
    try:
        text = (Path(root) / rel).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""
    if not text.startswith("---"):
        return ""
    end = text.find("\n---", 3)
    block = text[3:end] if end > 0 else ""
    found = re.search(r"^description:\s*(.+)$", block, re.M)
    return _brief(found.group(1).strip().strip("'\"")) if found else ""


def _frontmatter(text: str) -> str:
    if not text.startswith("---"):
        return ""
    end = text.find("\n---", 3)
    return text[3:end] if end > 0 else ""


def argument_from_text(text: str) -> "Argument | None":
    """Argument declared by the command file (see the module docstring)."""
    found = re.search(r"^argument-hint:\s*(.+)$", _frontmatter(text), re.M)
    hint = found.group(1).strip() if found else ""
    if len(hint) >= 2 and hint[0] == hint[-1] and hint[0] in "'\"":
        hint = hint[1:-1].replace('\\"', '"').strip()
    if hint:
        # name: the content of the first <...> or [...] group (may contain spaces), otherwise the first token
        closing = hint.find(">" if hint[0] == "<" else "]") if hint[0] in "<[" else -1
        # the name is a label: no quotes or angle brackets (the description keeps the whole hint)
        name = re.sub(r'["<>]', "", hint[1:closing] if closing > 0 else hint.split()[0]).strip("' ") or hint
        return Argument(name, _brief(hint), hint.startswith("<"))
    if "$ARGUMENTS" in text:
        return Argument("argomenti", "il comando legge argomenti ma non li dichiara in argument-hint", False)
    return None


def argument_from_file(root: Path, rel: str) -> "Argument | None":
    try:
        return argument_from_text((Path(root) / rel).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError):
        return None


def read_capabilities(text: str) -> list:
    """Occurrences `(family, name, description, line)` in document order."""
    family = ""
    table_header: list = []
    out = []
    for n, line in enumerate(text.splitlines(), start=1):
        h = _HEADING.match(line)
        if h:
            title = h.group(1)
            family = re.sub(r"^Quando\s+", "", title) if title.startswith("Quando ") \
                else title.lstrip("§").strip()
            table_header = []
            continue
        if not line.lstrip().startswith("|") or not family:
            table_header = [] if not line.strip() else table_header
            continue
        cells = _cells(line)
        if _separator(cells):
            continue
        if not table_header:
            table_header = [c.lower() for c in cells]
            continue
        if len(cells) < 2:
            continue
        names = _COMMAND.findall(cells[1])
        if not names:
            continue
        when = next((i for i, c in enumerate(table_header) if c.startswith("quando")), None)
        if when is not None and when < len(cells):
            desc = cells[when]
        else:
            desc = cells[1].split("—", 1)[1] if "—" in cells[1] else ""
        for name in dict.fromkeys(names):
            out.append((family, name, _brief(desc), n))
    return out


def build(root: Path) -> Catalog:
    """Full catalog. Declared error if CAPABILITIES.md cannot be read or has no families."""
    root = Path(root)
    path = root / CAPABILITIES
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise CatalogError(f"{CAPABILITIES} unreadable: {exc}") from exc
    if not re.search(r"^## Quando ", text, re.M):
        raise CatalogError(f"{CAPABILITIES} without `## Quando ...` headings: format not recognised")
    on_disk = commands_on_disk(root)

    entries: list = []
    seen: set = set()
    without_file: list = []
    repeated: list = []
    for family, name, desc, line in read_capabilities(text):
        if name in seen:
            repeated.append((name, line))
            continue
        if name not in on_disk:
            without_file.append((name, line))
            continue
        seen.add(name)
        rel = on_disk[name]
        entries.append(Entry(family, name, desc or file_description(root, rel),
                         f"{CAPABILITIES}:{line}", rel, argument_from_file(root, rel)))
    for name, rel in on_disk.items():
        if name not in seen:
            entries.append(Entry(OTHER_COMMANDS, name, file_description(root, rel), rel, rel, argument_from_file(root, rel)))
    return Catalog(tuple(entries), tuple(without_file), tuple(repeated))


# ── Actions on the finding candidates of the voice review ────────────────────────────────
# Three actions per candidate. None writes: each is a directive that `Submitter.send`
# sends to the session, and the session is the only one that writes in the minutes. The finding
# enters the minutes paraphrased; the verbatim quote stays in the local transcript.

FINDINGS_COMMAND = "/review-vocale"
FINDING_CLASSES = ("A", "B", "C", "D")
FINDING_ACTIONS = ("conferma", "riclassifica", "scarta")
_CANDIDATE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}")


class FindingError(ValueError):
    """Invalid action, id or class: no directive is built. The messages are shown to a person (Italian)."""


def finding_directive(action: str, candidate_id: str, *, finding_class: str | None = None,
                      reason: str | None = None) -> str:
    """Directive for the session: action, candidate id, class (reclassify only) and an
    optional reason. `riclassifica` accepts only A-D; the others carry no class."""
    if action not in FINDING_ACTIONS:
        raise FindingError(f"azione sconosciuta: {action!r}")
    if not isinstance(candidate_id, str) or not _CANDIDATE_ID.fullmatch(candidate_id):
        raise FindingError(f"id del candidato non valido: {candidate_id!r}")
    parts = [FINDINGS_COMMAND, action, candidate_id]
    if action == "riclassifica":
        if finding_class not in FINDING_CLASSES:
            raise FindingError(f"classe non ammessa (solo {'-'.join(FINDING_CLASSES)}): {finding_class!r}")
        parts.append(f"classe={finding_class}")
    elif finding_class is not None:
        raise FindingError(f"{action} non porta una classe")
    text = re.sub(r"\s+", " ", reason or "").strip()
    if text:
        parts.append(f"motivo: {text}")
    return " ".join(parts)


def send_finding(submitter, action: str, candidate_id: str, *, finding_class: str | None = None,
                  reason: str | None = None) -> dict:
    """Sends the action to the session with `Submitter.send`. The person's gesture already is
    the confirmation; the plancia neither opens nor modifies the minutes."""
    return submitter.send(finding_directive(action, candidate_id, finding_class=finding_class, reason=reason),
                           confirm=True)
