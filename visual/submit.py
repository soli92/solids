"""The plancia's model actions: one `FactoryRuntime.submit()` per action, queued.

With ADR-EP121-001 (revokes US-288) the plancia itself executes the deterministic actions
(`visual/findings_actions.py`, from the single point `visual/writer.py`). The actions that need a
model stay here: each becomes a `submit()` to the runtime and the session executes it. This
module writes no file: an AST test verifies it.

Queue (EP-121 TSK-1240): an action clicked while another is running is **not refused**, it goes
into the queue and starts when the previous one ends, in arrival order (FIFO). The click returns
at once. Exactly one is always running: two parallel `submit()` calls from the same surface would
be two concurrent requests to the same session. Each action has its own status (`in coda`,
`in corso`, `fatta`, `errore`). An action that does not end within `timeout_seconds` expires with
a visible error and frees the queue. The deterministic actions do not go through here, so they
never wait for the queue.

Runtime unreachable ⇒ **fail-closed on writing, fail-open on reading**: the
commands are disabled declaring the reason, the views keep working.
"""
from __future__ import annotations

import asyncio
import re
import threading
import time
import uuid
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any, Callable

from visual.catalog import (_COMMAND, CAPABILITIES, CatalogError, _cells,
                            _separator, build)
from visual.channel import VisualChannel
from visual.parity import Tee

#: Actions offered by the plancia. They are NOT hardcoded in the frontend nor here: they are derived from the
#: catalog of the commands (`visual/catalog.py`, from CAPABILITIES.md and `.claude/commands/`) and
#: from the state of the capabilities in `factory.config.yaml` (US-290 AC1, US-454 AC2/AC4). Each
#: declares whether it is hard to undo — in which case the confirmation must describe the
#: CONSEQUENCE, not ask «are you sure». The status values are shown to people (Italian).
STATE_ON = "acceso"
STATE_OFF = "spento"
STATE_UNVERIFIABLE = "non verificabile"

#: Consequence of a command the plancia cannot classify: never direct execution. Shown to people (Italian).
DEFAULT_CONSEQUENCE = ("Questo comando non e' classificato dalla plancia: non si sa cosa "
                       "modifichera'. Parte solo dopo la tua conferma, e la sessione lo "
                       "esegue come lo eseguirebbe da terminale.")

_NONE = object()

#: Exceptions to the gate the command declares in CAPABILITIES.md (column «Sempre attiva?»):
#: `command -> (factory.config.yaml key with `enabled: true`, or None if always
#: available, reason)`. The rule is the derivation from the declared gate; an entry here
#: is written only when that gate cannot be read or is wrong, and carries the why. Today
#: no command requires it: every readable gate is read, the others stay «non
#: verificabile». An entry without a reason is a defect (test).
GATE_EXCEPTIONS: dict[str, tuple[str | None, str]] = {}

_GATE_ENABLED = re.compile(r"`([a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)*)\.enabled\b")
_RUNS_WHEN_OFF = re.compile(r"anche a flag spento|gira anche spent", re.I)
_APOSTROPHE = re.compile(r"(?<![\w'])([A-Za-z]*[aeiou])'(?![\w'])")
_ACCENTED = {"a": "à", "e": "è", "i": "ì", "o": "ò", "u": "ù"}
_ACUTE = {"perche", "poiche", "affinche", "finche", "benche", "anziche", "giacche", "cosicche",
          "sicche", "purche", "nonche", "ne", "ne'"}


def normalize_apostrophes(text: str) -> str:
    """«e'» → «è», «perche'» → «perché», «qualita'» → «qualità»: CAPABILITIES.md writes
    the accent as an apostrophe. It only touches the apostrophe that closes a word; «po'» and
    single quotes stay."""
    def replace_match(m: re.Match) -> str:
        word = m.group(1)
        if word.lower() == "po":
            return m.group(0)
        last = word[-1].lower()
        accent = "é" if last == "e" and word.lower() in _ACUTE else _ACCENTED[last]
        return word[:-1] + (accent.upper() if word[-1].isupper() else accent)
    return _APOSTROPHE.sub(replace_match, text)


def _readable_family(family: str) -> str:
    text = normalize_apostrophes(family).strip()
    return text[:1].upper() + text[1:]


@dataclass(frozen=True)
class Gate:
    """What a command declares about when it is available."""
    key: str | None            # `analytics.sprint_progress`; None if there is no key
    readable: bool               # False: the declared text is not a gate that can be read
    declared: str               # the text of the cell, for the reason
    source: str                    # `CAPABILITIES.md:56` or the exception
    also_when_off: bool = False    # the command declares it runs even with the flag off


def declared_gates(text: str) -> dict[str, Gate]:
    """The gate of each command, read from the «Sempre attiva?» column of CAPABILITIES.md
    (measured on the real repo: 72 commands out of 72 declare it; the frontmatter of
    `.claude/commands/` has a gate key in only 5 and the body cites keys even only in
    passing). The first line where the command appears with that column wins."""
    out: dict[str, Gate] = {}
    header: list[str] = []
    for n, line in enumerate(text.splitlines(), start=1):
        if line.startswith("## "):
            header = []
            continue
        if not line.lstrip().startswith("|"):
            if not line.strip():
                header = []
            continue
        cells = _cells(line)
        if _separator(cells):
            continue
        if not header:
            header = [c.lower() for c in cells]
            continue
        if len(cells) < 3 or len(header) < 3 or not header[2].startswith("sempre"):
            continue
        cell = cells[2]
        key = _GATE_ENABLED.search(cell)
        for name in dict.fromkeys(_COMMAND.findall(cells[1])):
            if name in out:
                continue
            source = f"{CAPABILITIES}:{n}"
            if key:
                out[name] = Gate(key.group(1), True, cell, source,
                                 bool(_RUNS_WHEN_OFF.search(cell)))
            elif re.match(r"si\b", cell.strip(), re.I):
                out[name] = Gate(None, True, cell, source)
            else:
                out[name] = Gate(None, False, cell, source)
    return out


#: Three confirmation classes (TSK-1253 D8, TSK-1267), derived from the consequence declared here:
#: - read only (`None`): no confirmation. It modifies no versioned file nor external system;
#:   local caches and rebuildable indexes (search index) are allowed;
#: - writes (text): confirmation with the consequence in words, that of the default behaviour and
#:   of the flags that change it. A command that may write with a flag or a subcommand is here;
#: - unclassified (`DEFAULT_CONSEQUENCE`): only if the consequence cannot be declared, with
#:   the reason in `UNCLASSIFIED`. A new command not listed inherits this class, and a
#:   test flags it until it is classified.
#: The consequences are read from the `.claude/commands/<name>.md` files (2026-11-27).
#: The consequence texts are shown to people in the confirmation dialog: they stay Italian.
COMMAND_CONSEQUENCES: dict[str, str | None] = {
    # ── read only ──
    "run": None,
    "lint": None,
    "sprint-progress": None,
    "kanban-status": None,
    "onboarding": None,
    "help": None,
    "vcs-status": None,
    "repo-align": None,
    "ai-policy-check": None,
    "wiki-search": None,
    "code-search": None,
    "velocity": None,
    "prototype-status": None,
    "init-check": None,
    "token-ledger": None,
    "test": None,   # EP-126: runs the tests; writes only logs in the scratchpad and the duration cache (ADR-EP124-001)
    "pattern-view": None,
    # ── writes: wiki and sources ──
    "promote": "Cambia lo stato di una pagina della wiki. La modifica viene "
               "scritta dalla sessione e finisce nella cronologia del repository.",
    "query": "Salva la risposta come pagina nuova in wiki/query/, salvo con --ephemeral.",
    "heal": "Corregge da solo nella wiki gli errori meccanici segnalati dall'ultimo controllo di "
            "salute (al massimo tre giri): modifica pagine di wiki/.",
    "sweep-reviews": "Corregge nella wiki affermazioni senza fonte, link rotti e termini incoerenti, "
                     "con una conferma per ogni modifica: modifica pagine di wiki/.",
    "wiki-correct": "Senza --applica mostra soltanto il piano. Con --applica e il token del piano "
                    "corregge un fatto nelle pagine di wiki/ che lo ripetono e aggiunge una voce a wiki/log.md.",
    "topology": "Senza argomenti mostra soltanto. Con «set» cambia la topologia in "
                "factory.config.yaml e aggiunge una voce a wiki/log.md.",
    "sync-docs": "Estrae testo e figure dai PDF di raw/ e scrive i file nuovi in raw/ e raw/images/.",
    "figma-sync": "Legge il file Figma indicato (servizio esterno) e scrive in raw/ la base di "
                  "conoscenza estratta.",
    "repo-sync": "Legge il repository indicato senza modificarlo e scrive in raw/ le specifiche estratte.",
    "graphify-sync": "Analizza il codice indicato senza modificarlo e scrive il grafo in raw/ e in "
                     ".graphify-state/.",
    "session-close": "Scrive il report di fine sessione in raw/sessions/.",
    "session-start": "Prepara la sessione: aggiorna il repository con un pull, aggiorna i submodule "
                     "scelti e registra la sessione fra quelle attive.",
    "premortem": "Scrive la premortem come report e aggiunge una voce a wiki/log.md e alla memoria "
                 "episodica. Non applica nulla da sola.",
    "tavola-rotonda": "Avvia una deliberazione con più agenti, con un costo in token rilevante, e "
                      "scrive il registro della tavola.",
    # ── writes: code and kanban ──
    "dev": "Un agente di sviluppo implementa il TSK: modifica il codice nel code_path, aggiorna lo "
           "stato del TSK nel kanban e aggiunge una voce a wiki/log.md.",
    "review": "Valuta il codice del TSK e scrive il report in code_quality/reports/. Un verdetto "
              "negativo può rimandare il TSK allo sviluppo.",
    "cypress-gen": "Genera gli spec Cypress nel repository di test del TSK, con due conferme "
                   "(dopo l'analisi e dopo la verifica), e scrive analisi e report in code_quality/cypress/.",
    "refactor": "Riscrive le skill, gli agenti o i comandi indicati in divulgazione progressiva: "
                "modifica file in .claude/, con istantanea e conferme a ogni fase.",
    "worst-case": "Scrive nel progetto le fixture del caso peggiore e un interruttore solo di "
                  "sviluppo, poi riporta le rotture. Con --correggi applica anche i fix.",
    "prototype": "Genera il prototipo grafico in file nuovi e aggiunge una voce a wiki/log.md. "
                 "Non modifica spec, TSK né storie.",
    "visual-oracle": "Confronta le schermate e scrive l'esito nel campo visual_status del TSK "
                     "(con --dry-run no).",
    "functional-oracle": "Naviga l'app con gli scenari e scrive il report in code_quality/reports/ "
                         "(salvo --ephemeral); aggiunge sempre una voce a wiki/log.md.",
    "ux-ui-design": "Scrive wireframe e specifiche in code_quality/reports/ (salvo --ephemeral) e "
                    "aggiunge sempre una voce a wiki/log.md.",
    "ux-ui-review": "Scrive il report della revisione in code_quality/reports/ (salvo --ephemeral) "
                    "e aggiunge sempre una voce a wiki/log.md.",
    "a11y": "Scrive il report di accessibilità in code_quality/reports/ (salvo --ephemeral) e "
            "aggiunge sempre una voce a wiki/log.md.",
    "ponytail-review": "Mostra in chat i candidati alla semplificazione; con --save scrive il report "
                       "in code_quality/reports/. Non modifica il codice.",
    "ponytail-audit": "Scrive il report dello scan in code_quality/reports/. Non modifica il codice.",
    "security-scan": "Esegue gli scanner sui code_path del cliente e scrive il report in "
                     "security/reports/. Non modifica il codice né le baseline.",
    "migration-verify": "Legge i due repository senza modificarli e scrive gli artefatti della "
                        "verifica nella cartella della migrazione (default migration/).",
    "complexity-budget": "Controlla il budget senza modificare PATTERN.md e scrive il report di audit.",
    "semantic-drift-scan": "Confronta wiki e codice, può chiamare un modello (con un costo) e scrive "
                           "il report del giorno, sostituendo quello precedente.",
    # ── writes: reports, analyses, documents ──
    "coordinamento": "Scrive il report e la vista dell'avanzamento in analytics/coordinamento/. Non "
                     "modifica il kanban.",
    "digest-settimanale": "Scrive il digest in deliverables/digest/ (HTML, e Word se possibile); "
                          "con --json non scrive file.",
    "doc-tecnica": "Genera il sito HTML della wiki in deliverables/doc-tecnica/ (con --dry-run non "
                   "scrive nulla). Non modifica la wiki.",
    "doc-funzionale": "Scrive le bozze della documentazione funzionale del servizio e le rende in "
                      "HTML e Word. Restano bozze fino all'approvazione.",
    "ste-lite": "Controlla il testo senza modificarlo. Con --rewrite propone una riscrittura; con "
                "--out la scrive nel file indicato, mai sull'originale.",
    "analytics": "Scrive il report dei costi in analytics/reports/ (salvo --ephemeral).",
    "estimate": "Scrive la stima in analytics/reports/estimates/ (salvo --ephemeral).",
    "cost-alert": "Mostra i costi rispetto alle soglie. Prendere in carico un alert lo registra in "
                  "analytics/alerts/.",
    "harvest-tokens": "Registra i token della sessione corrente nell'archivio degli eventi analytics/events/.",
    "session-analysis": "Analizza la sessione e mostra il risultato in chat; con --save scrive i "
                        "report in raw/.",
    "release": "Verifica i RUN-REPORT del controllo prima del rilascio e ne mostra l'esito. Non crea "
               "mai il tag: se il controllo passa propone i comandi git da eseguire a mano.",
    # ── writes: configuration, environment, processes ──
    "compression": "Senza argomenti o con «show» mostra soltanto. Con «set» o «policy» modifica la "
                   "configurazione in factory.config.yaml.",
    "factory-upgrade": "Senza --apply mostra solo il piano. Con --apply modifica la factory indicata "
                       "con i cambi della versione di destinazione, tenendo una copia dei file sostituiti.",
    "factory-bootstrap": "Crea una factory nuova da zero nella cartella indicata.",
    "voice-install": "Installa pacchetti Python, modelli vocali e un LaunchAgent di macOS, e modifica "
                     "factory.config.yaml. Con «diagnose» e «status» legge soltanto.",
    "sm-doctor": "Ripara i submodule nei casi sicuri con comandi git (init, allineamento al "
                 "puntatore, hook); per gli altri casi mostra il comando da eseguire.",
    "plancia": "Avvia la plancia in un processo locale, con un server sulla porta configurata.",
    "review-vocale": "Avvia la review vocale: la plancia, l'ascolto continuo con il microfono e un "
                     "browser visibile. Con «stop» si ferma tutto.",
    # ── writes: environment data ──
    "log": "Legge i log dell'ambiente in sola lettura, con i dati personali mascherati. Solo "
           "«noise-add» con il token di conferma scrive una regola nel profilo dei log.",
    "db": "Legge il database dell'ambiente in sola lettura lato server. La scrittura è spenta per "
          "default; se accesa, si ferma alla prova a vuoto e chiede una conferma con un token.",
    "storage": "Legge lo storage dell'ambiente (elenchi, metadati, link firmati, download in una "
               "cartella non versionata). Caricare o cancellare è spento per default e, se acceso, "
               "passa da prova a vuoto e conferma.",
    "minio": "Come /storage: legge lo storage dell'ambiente; caricare o cancellare è spento per "
             "default e, se acceso, passa da prova a vuoto e conferma.",
    # ── writes: towards the outside ──
    "promemoria": "Pubblica il promemoria sul ramo condiviso del repository con un push: lo vedono "
                  "gli altri operatori.",
    "kanban-publish": "Pubblica epiche, storie e TSK sul tool esterno configurato, creando o "
                      "aggiornando issue e milestone. Con «show» mostra soltanto.",
    "share": "Pubblica un artefatto HTML su soli-frames tramite GitHub, dopo una conferma; con "
             "--dry-run si ferma prima dell'invio.",
    "repo-handover": "Copia il codice del code_path, a uno SHA fisso, verso il repository di "
                     "destinazione. Il push resta una conferma separata.",
    "release-artifact": "Rilascia un artefatto applicativo: dopo la conferma avvia la CI che pubblica "
                        "sul registro o modifica i manifest dell'ambiente.",
}

#: Commands that stay «unclassified», with the reason: the consequence cannot be declared.
#: Empty on 2026-11-27: every command of the catalog has a declarable consequence.
UNCLASSIFIED: dict[str, str] = {}

CLASS_READ_ONLY = "solo-lettura"
CLASS_WRITES = "scrive"
CLASS_UNCLASSIFIED = "non-classificato"


#: Readable labels of the commands already known to the interface (shown to people, Italian); the others are called by the command.
COMMAND_LABELS = {
    "run": "Stato del progetto",
    "lint": "Controllo di salute",
    "sprint-progress": "Avanzamento sprint",
    "kanban-status": "Chi sta su cosa",
    "promote": "Promuovi una pagina",
}


#: Description shown for the commands known to the interface. Those of CAPABILITIES.md are
#: written with the apostrophe in place of the accent («e'», «integrita'») and on the page would
#: read like that: for the other commands the catalog description is used.
COMMAND_DESCRIPTIONS = {
    "run": "Mostra lo stato del progetto e il prossimo passo suggerito",
    "lint": "Verifica wiki/ e management/kanban/. Solo report, non corregge nulla",
    "sprint-progress": "Burndown dello sprint corrente",
    "kanban-status": "Chi lavora su cosa nel kanban e quanti si pestano i piedi",
    "promote": "Promuove una pagina wiki allo stato successivo",
}


@dataclass(frozen=True)
class Action:
    name: str
    directive: str
    description: str
    #: `None` = no confirmation. Otherwise it is the text that says what will happen.
    consequence: str | None = None
    #: `factory.config.yaml` flag that must be on for the action to exist.
    requires_capability: str | None = None
    status: str = STATE_ON
    #: Why it is not «acceso» (on): from the config, never invented.
    reason: str | None = None
    #: The gate declared by the command (or by the exception): the status is derived from here.
    gate: "Gate | None" = None
    #: CAPABILITIES.md family in which the command appears («Altri comandi» if in none).
    family: str = ""
    #: Argument declared by the command file (`visual/catalog.Argument`), None if it takes none.
    argument: Any = None

    @property
    def hard_to_undo(self) -> bool:
        return self.consequence is not None

    @property
    def confirmation_class(self) -> str:
        """Confirmation class (TSK-1267): derived from the consequence, never written separately."""
        if self.consequence is None:
            return CLASS_READ_ONLY
        return CLASS_UNCLASSIFIED if self.consequence == DEFAULT_CONSEQUENCE else CLASS_WRITES

    @property
    def required(self) -> bool:
        return bool(self.argument and self.argument.required)

    def as_dict(self) -> dict:
        return {"name": self.name, "directive": self.directive,
                "description": self.description, "consequence": self.consequence,
                "hard_to_undo": self.hard_to_undo,
                "status": self.status, "reason": self.reason, "family": self.family,
                "class": self.confirmation_class,
                "unclassified_reason": UNCLASSIFIED.get(self.directive.lstrip("/")),
                "argument": self.argument.as_dict() if self.argument else None,
                "required": self.required,
                # Highlighted in the Commands panel (TSK-1253, DECISIONI I7): the commands the interface
                # knows by name. The others are reached from «Tutti i comandi» and from the palette.
                "highlighted": self.directive.lstrip("/") in COMMAND_LABELS}


def _enabled_map(text: str) -> dict[tuple[str, ...], str | None]:
    """In a single pass: key path (`("a",)` or `("a", "b")`) -> `true`/`false` of its
    `enabled:`, `None` if the value is something else. The first occurrence of each path wins.
    It only recognises the one- or two-level form, like `Dashboard.active_capabilities()`."""
    mapping: dict[tuple[str, ...], str | None] = {}
    current: list[str] = []   # open key path: index = indentation level / 2
    for line in text.splitlines():
        body = line.split("#")[0].rstrip() if not line.lstrip().startswith("#") else ""
        if not body.strip():
            continue
        level = (len(body) - len(body.lstrip())) // 2
        entry = re.match(r"([A-Za-z_][\w.-]*):\s*(.*)$", body.strip())
        if not entry:
            continue
        del current[level:]
        if level > len(current):
            continue
        if entry.group(1) == "enabled":
            value = entry.group(2).strip()
            mapping.setdefault(tuple(current), value if value in ("true", "false") else None)
        current.append(entry.group(1))
    return mapping


def _enabled_value(text: str, key: str) -> str | None:
    """`true`/`false` of the `enabled:` of `key` (`a` or `a.b`), `None` if it cannot be read."""
    return _enabled_map(text).get(tuple(key.split(".")))


#: Config already read and parsed, per file: `(st_mtime_ns, st_size) -> (text, mapping)`. In memory,
#: in the process; it renews itself when the file changes (the plancia asks for the state every 0.25 s).
_CONFIG_CACHE: dict[str, tuple[tuple[int, int], str, dict]] = {}
_CONFIG_LOCK = threading.Lock()


def _cached_config(root: Path) -> tuple[str, dict]:
    """(text, enabled map) of the `factory.config.yaml` of `root`. Raises `OSError` if it cannot be read."""
    path = root / "factory.config.yaml"
    status = path.stat()
    key = (status.st_mtime_ns, status.st_size)
    with _CONFIG_LOCK:
        entry = _CONFIG_CACHE.get(str(path))
    if entry is not None and entry[0] == key:
        return entry[1], entry[2]
    text = path.read_text(encoding="utf-8", errors="replace")
    mapping = _enabled_map(text)
    with _CONFIG_LOCK:
        _CONFIG_CACHE[str(path)] = (key, text, mapping)
    return text, mapping


def capability_state(root: Path, key: str, text: str | dict | None = None) -> tuple[str, str | None]:
    """(status, reason) of a capability from the config. Unverifiable is an outcome, not an error.
    `text`: the config already read, as text or as the map of `_cached_config` (whoever evaluates
    many commands reads it only once)."""
    try:
        if text is None:
            text = _cached_config(root)[1]
    except OSError as problem:
        return STATE_UNVERIFIABLE, f"factory.config.yaml non leggibile: {problem.strerror or problem}"
    mapping = text if isinstance(text, dict) else _enabled_map(text)
    value = mapping.get(tuple(key.split(".")))
    if value == "true":
        return STATE_ON, None
    if value == "false":
        return STATE_OFF, f"`{key}.enabled: false` in factory.config.yaml (serve true)"
    return STATE_UNVERIFIABLE, (f"`{key}.enabled` non trovato in factory.config.yaml "
                                    "come true o false a uno o due livelli")


@dataclass
class Turn:
    """A model action: queued, running or finished. Exactly one runs at a time, on
    purpose: two parallel turns from the same surface would be two concurrent requests to the
    same session. The others wait in the queue (TSK-1240)."""

    id: str
    directive: str
    started_at: float = field(default_factory=time.time)
    finished: bool = False
    error: str | None = None
    queued_at: float = field(default_factory=time.time)
    started: bool = False
    #: Stopped by a person (`Submitter.stop`): its own state, not an error.
    stopped: bool = False
    #: Thread to continue, asked when the turn starts (the previous turn of the thread may still be
    #: queued when this one is sent). `None`: a fresh conversation (EP-134, ADR-EP134-001).
    thread_from: Callable[[], str | None] | None = field(default=None, repr=False, compare=False)
    #: Called with each runtime event of the turn, then with `None` once the turn is finished.
    observer: Callable[["Turn", Any], None] | None = field(default=None, repr=False, compare=False)

    @property
    def status(self) -> str:
        if not self.started and not self.finished:
            return "in coda"
        if not self.finished:
            return "in corso"
        if self.stopped:
            return "fermata"
        return "errore" if self.error else "fatta"

    def as_dict(self) -> dict:
        return {"id": self.id, "directive": self.directive, "status": self.status, "error": self.error,
                "sent_at": self.queued_at}


class RuntimeUnavailable(RuntimeError):
    """No usable adapter. It carries the reason with it: a command disabled
    without explanation sends people guessing."""


def _voice_config(root: Path, VoiceConfig: Any, load_config: Any) -> Any:
    """The runtime configuration from the `factory.config.yaml` of `root`, or the defaults."""
    path = root / "factory.config.yaml"
    if not path.is_file():
        return VoiceConfig()
    try:
        return load_config(str(path))
    except Exception:  # noqa: BLE001 — an invalid voice config does not switch the plancia off
        return VoiceConfig()


class Submitter:
    """The only writing path. It does not write: it asks the session to write."""

    def __init__(self, root: Path, channel: VisualChannel, *, runtime: Any | None = None,
                 tee: Tee | None = None, timeout_seconds: int = 300) -> None:
        self.root, self.channel = root, channel
        self.timeout_seconds = timeout_seconds
        # One flow, N consumers. The audio channel registers here with
        # `tee.add(...)`: the two channels do not have two sources to reconcile.
        self.tee = tee or Tee(channel)
        self._runtime = runtime
        self._turn: Turn | None = None
        #: Actions waiting, in arrival order, and the last finished ones (for the per-action status).
        self._queue: list[Turn] = []
        self._finished: list[Turn] = []
        #: In-memory trace of the directives sent. It is NOT the event store: writing there
        #: would violate US-288, and the durable record is produced by the session when it executes
        #: the directive. This answers the question «what did I ask from here»,
        #: which no other source can give because the session records the action, not
        #: its provenance. It is lost on restart, and that is the price of not writing.
        self.history: list[dict] = []
        self._lock = threading.Lock()
        self._unavailable_reason: str | None = None
        self._catalog_cache: tuple | None = None
        self.catalog_error: str | None = None

    # -- availability ---------------------------------------------------------
    def runtime(self) -> Any:
        if self._runtime is not None:
            return self._runtime
        try:
            from voice.config import VoiceConfig, load_config
            from voice.runtime.claude_code_adapter import ClaudeCodeAdapter
        except ImportError as missing:
            self._unavailable_reason = f"adapter non importabile: {missing}"
            raise RuntimeUnavailable(self._unavailable_reason) from missing
        try:
            # The Voice Channel configuration is reused: the two channels talk to the
            # same runtime, so they must talk to it with the same parameters —
            # `allowed_tools`, timeout, binary. A second configuration would be a
            # second truth about the same object, and that is where drift is born.
            # Actually read from the `factory.config.yaml` of the observed factory: with plain
            # `VoiceConfig()` the plancia always used the code defaults and ignored the config
            # (2026-11-18, `claude_code_allowed_tools`). Config missing or unreadable: defaults.
            configuration = _voice_config(self.root, VoiceConfig, load_config)
            # Same adapter, different wait: the 120 s default is tuned for a spoken
            # question, and a directive like `/run` does not fit in it — the first functional
            # test expired exactly there. Changing the parameter is NOT
            # modifying the Voice Channel: `git diff voice/` stays at zero.
            configuration.runtime.claude_code_timeout = self.timeout_seconds
            adapter = ClaudeCodeAdapter(configuration, repo_dir=str(self.root))
            if getattr(adapter, "_startup_error", ""):
                self._unavailable_reason = adapter._startup_error
                raise RuntimeUnavailable(self._unavailable_reason)
            self._runtime = adapter
        except RuntimeUnavailable:
            raise
        except Exception as problem:  # noqa: BLE001
            self._unavailable_reason = f"adapter non inizializzabile: {problem}"
            raise RuntimeUnavailable(self._unavailable_reason) from problem
        return self._runtime

    def available(self) -> tuple[bool, str | None]:
        """(writing possible, reason if not). Fail-closed: when in doubt, no."""
        try:
            self.runtime()
        except RuntimeUnavailable as problem:
            return False, str(problem)
        return True, None

    def catalog(self) -> tuple[Action, ...]:
        """The actions derived from CAPABILITIES.md and `.claude/commands/` (status not applied).
        Unreadable catalog: empty and reason in `catalog_error`, never a hand-written list."""
        try:
            key = tuple((self.root / f).stat().st_mtime_ns
                           for f in ("CAPABILITIES.md", ".claude/commands"))
        except OSError:
            key = None
        if key is not None and self._catalog_cache and self._catalog_cache[0] == key:
            return self._catalog_cache[1]
        try:
            entries = build(self.root).entries
        except CatalogError as problem:
            self.catalog_error = str(problem)
            return ()
        self.catalog_error = None
        try:
            gate = declared_gates((self.root / CAPABILITIES).read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError):
            gate = {}
        for name, (key, reason) in GATE_EXCEPTIONS.items():
            gate[name] = Gate(key, True, reason, "eccezione in visual/submit.py")
        actions = tuple(
            Action(COMMAND_LABELS.get(v.name, f"/{v.name}"), f"/{v.name}",
                   normalize_apostrophes(COMMAND_DESCRIPTIONS.get(v.name, v.description)),
                   consequence=COMMAND_CONSEQUENCES.get(v.name, DEFAULT_CONSEQUENCE),
                   requires_capability=gate[v.name].key if v.name in gate else None,
                   gate=gate.get(v.name), family=_readable_family(v.family),
                   argument=v.argument)
            for v in entries)
        if key is not None:
            self._catalog_cache = (key, actions)
        return actions

    def _with_status(self, action: Action, active: set[str] | None,
                   config: str | dict | None = None) -> Action:
        gate = action.gate
        if gate is None:
            return replace(action, status=STATE_UNVERIFIABLE,
                           reason=f"nessun gate dichiarato per {action.directive} in "
                                   f"{CAPABILITIES}: lo stato non si puo' verificare")
        if not gate.readable:
            return replace(action, status=STATE_UNVERIFIABLE,
                           reason=f"il gate dichiarato ({gate.source}) non e' una chiave "
                                   f"`enabled` che la plancia sa leggere: «{gate.declared}»")
        key = gate.key
        if key is None or (active is not None and key in active):
            return action
        status, reason = capability_state(self.root, key, config)
        if status == STATE_ON and active is not None:
            # the config says on but the caller says no: we do not choose
            status, reason = (STATE_UNVERIFIABLE,
                              f"`{key}` e' acceso in factory.config.yaml ma non fra le capability attive")
        elif status == STATE_OFF and gate.also_when_off:
            status, reason = (STATE_UNVERIFIABLE,
                              f"`{key}.enabled` e' false ma il comando dichiara di girare "
                              f"anche a flag spento ({gate.source}): il flag non decide se parte")
        return replace(action, status=status, reason=reason)

    def actions(self, active_capabilities: set[str] | None = None, *, include_all: bool = False) -> list[dict]:
        """The actions derived from the catalog and from the state of the capabilities. By default only
        the ones that are on (what can be launched); with `include_all=True` also off and unverifiable,
        each with its own reason. `active_capabilities=None`: the state comes from the config."""
        try:
            config = _cached_config(self.root)[1]
        except OSError:
            config = None   # capability_state re-reads it and declares «non leggibile»
        out = [self._with_status(a, active_capabilities, config) for a in self.catalog()]
        # the reasons are read on the page: the accent written as an apostrophe is rendered as an accent
        return [{**a.as_dict(), "reason": normalize_apostrophes(a.reason) if a.reason else None}
                for a in out if include_all or a.status == STATE_ON]

    # -- sending --------------------------------------------------------------
    def send(self, directive: str, *, confirm: bool = False,
             thread_from: Callable[[], str | None] | None = None,
             observer: Callable[[Turn, Any], None] | None = None) -> dict:
        """Sends a directive to the runtime. It touches no file of the factory.

        `thread_from` and `observer` are for the conversation (EP-134): the thread to continue, asked when
        the turn starts, and a callback for each event of the turn. Same queue, same confirmation, same
        deadline as the commands: a message is a turn like any other."""
        words = directive.split()
        action = next((a for a in self.catalog() if words and a.directive == words[0]), None)
        # Required argument missing: refused by the server, before any confirmation (TSK-1266).
        if action is not None and action.required and len(words) < 2:
            return {"status": "argomento-mancante", "directive": directive,
                    "argument": action.argument.as_dict(),
                    "reason": f"{action.directive} richiede l'argomento «{action.argument.name}» "
                               f"({action.argument.description})"}
        # A command the catalog does not know never starts on its own: it must be confirmed.
        consequence = action.consequence if action else DEFAULT_CONSEQUENCE
        if consequence is not None and not confirm:
            return {"status": "conferma-richiesta", "consequence": consequence,
                    "directive": directive}

        ok, reason = self.available()
        if not ok:
            # Fail-closed on writing: it is refused declaring the reason, not attempted.
            return {"status": "non-disponibile", "reason": reason}

        turn = Turn(id=str(uuid.uuid4())[:8], directive=directive, thread_from=thread_from, observer=observer)
        with self._lock:
            self.history.append({"turn": turn.id, "directive": directive,
                                 "origin": "canale-visivo", "queued_at": turn.queued_at})
            del self.history[:-50]
            if self._turn and not self._turn.finished:
                self._queue.append(turn)
                return {"status": "in-coda", "turn": turn.id, "directive": directive,
                        "position": len(self._queue),
                        "reason": "un'altra azione è in corso: questa parte quando finisce (ordine di arrivo)"}
            self._start(turn)
        return {"status": "avviato", "turn": turn.id, "directive": directive}

    def _start(self, turn: Turn) -> None:
        """Mette in esecuzione `turno`. Va chiamata con `self._lock` preso."""
        turn.started, turn.started_at = True, time.time()
        self._turn = turn
        self.channel.begin_turn()
        threading.Thread(target=self._consume, args=(turn,), daemon=True).start()

    def _next(self, finished: Turn) -> None:
        """Turn finished (done, error or expired): marks it finished, archives it and starts the first
        of the queue, all under the same lock (the handover is atomic for `status()`)."""
        with self._lock:
            finished.finished = True
            if finished not in self._finished:
                self._finished.append(finished)
                del self._finished[:-10]
            # Before the next turn starts: a thread continued by the next one is the one this turn
            # declared (`thread_from` is asked when the next turn starts). The observer must not take
            # this lock.
            self._observe(finished, None)
            if self._turn is finished and self._queue:
                self._start(self._queue.pop(0))

    @staticmethod
    def _observe(turn: Turn, event: Any) -> None:
        """The turn's observer, if any; a broken observer never breaks the turn nor the queue."""
        if turn.observer is None:
            return
        try:
            turn.observer(turn, event)
        except Exception:  # noqa: BLE001
            pass

    def find(self, turn_id: str) -> Turn | None:
        """The running, queued or recently finished turn with this id."""
        with self._lock:
            pool = ([self._turn] if self._turn else []) + self._queue + self._finished
        return next((t for t in pool if t.id == turn_id), None)

    def stop(self, turn_id: str) -> dict:
        """Stops a turn: a queued one leaves the queue, a running one gets `FactoryRuntime.cancel()`.

        A stopped turn ends as «fermata», not as an error. The queue moves on as after any other end."""
        with self._lock:
            index = next((i for i, t in enumerate(self._queue) if t.id == turn_id), None)
            queued = self._queue[index] if index is not None else None
            if queued is not None:
                del self._queue[index]
                queued.stopped, queued.finished = True, True
                self._finished.append(queued)
                del self._finished[:-10]
            running = self._turn if self._turn and self._turn.id == turn_id and not self._turn.finished else None
            if running is not None:
                running.stopped = True
        if queued is not None:
            self._observe(queued, None)
            return {"status": "fermata", "turn": turn_id, "reason": "tolta dalla coda prima di partire"}
        if running is None:
            return {"status": "nessun-turno", "turn": turn_id,
                    "reason": "nessuna azione in coda o in corso con questo id"}
        try:
            asyncio.run(self.runtime().cancel(turn_id))
        except Exception as problem:  # noqa: BLE001
            return {"status": "non-disponibile", "turn": turn_id, "reason": f"fermo non riuscito: {problem}"}
        return {"status": "in-arresto", "turn": turn_id,
                "reason": "richiesta di fermo inviata: la sessione si ferma alla prossima riga che legge"}

    def _consume(self, turn: Turn) -> None:
        """Consumes the runtime events into the visual channel. No writing to disk."""
        from voice.runtime.factory_runtime import Done, Error

        async def stream() -> None:
            runtime = self.runtime()
            thread = turn.thread_from() if turn.thread_from else None
            # The thread goes only when there is one: a runtime written before the argument still works.
            events = (runtime.submit(turn.directive, turn.id, thread=thread) if thread
                      else runtime.submit(turn.directive, turn.id))
            async for event in events:
                self.tee.dispatch(event)
                self._observe(turn, event)
                if isinstance(event, (Done, Error)):
                    # `finished` is set by `_next`, together with the start of the next one:
                    # there is no instant in which the plancia looks free with the queue full.
                    turn.error = getattr(event, "message", None)

        async def with_deadline() -> None:
            # A hung action does not hold the queue: it expires after the declared timeout.
            await asyncio.wait_for(stream(), timeout=self.timeout_seconds)

        try:
            asyncio.run(with_deadline())
        except asyncio.TimeoutError:
            sentence = (f"azione scaduta dopo {self.timeout_seconds} s senza risposta dalla sessione: "
                     "la coda riparte con la successiva")
            self.tee.dispatch(Error(sentence))
            self._observe(turn, Error(sentence))
            turn.error = sentence
        except Exception as problem:  # noqa: BLE001
            from voice.runtime.factory_runtime import Error as RuntimeErrorEvent
            failure = RuntimeErrorEvent(f"{type(problem).__name__}: {problem}")
            self.tee.dispatch(failure)
            self._observe(turn, failure)
            turn.error = str(problem)
        finally:
            self._next(turn)

    def turn_activity(self, turn: Turn) -> list[dict]:
        """What the session executing the directive is doing, right now.

        It is not new telemetry: it is the transcript the runtime writes anyway, and that
        nobody was reading. Read-only, like everything else.
        """
        try:
            from visual.collectors.current_session import actions_since, turn_transcripts
            actions: list[dict] = []
            for path in turn_transcripts(self.root, turn.started_at):
                actions += actions_since(path, self.root, turn.started_at)
            actions.sort(key=lambda a: a["at"])
            return actions[-12:][::-1]
        except Exception:  # noqa: BLE001 — the detail is an extra, it must not break the turn
            return []

    def reply(self, text: str) -> dict:
        """Replies to the agent: to an explicit `Question` **or** to a finished turn.

        **Why `Question` is not enough.** The type has existed in the contract since 2026-07-08 and
        is emitted by **only one adapter out of six** (the Claude Code one, and only when there is a
        question): verified on 2026-11-19 with `grep -c 'yield Question' voice/runtime/*.py`,
        which gives 1 in `claude_code_adapter.py` and 0 in the others. An agent's question
        arrives inside the `SpokenSummary` — «Palla a te: approvi Wave 1?» — and the turn closes
        like any other.

        Until 2026-09-24 this method refused the reply with «nessun gate aperto»:
        the question ended in a dead end, and the plancia said «Il lavoro si e' concluso»
        while the agent was waiting. US-289 was green because its test used a fake runtime
        that emitted `Question` — the defect this factory calls a **false
        handle**, introduced here by whoever wrote the test.

        The remedy is not to guess whether the summary contains a question: it is **to not make the
        reply depend on an event nobody produces**. It replies when there is a finished
        turn, because continuing a conversation is always legitimate. The explicit
        `Question` is still treated as such — more prominent, with the focus —
        once an adapter starts emitting it.
        """
        snapshot = self.channel.snapshot()
        if snapshot.get("question"):
            self.channel.answer_question()
        elif snapshot.get("phase") == "inattivo":
            return {"status": "nessun-turno",
                    "reason": "non c'è nessun lavoro a cui rispondere: avvia prima un comando"}
        return self.send(text, confirm=True)

    def queue(self) -> list[dict]:
        with self._lock:
            current_one = [self._turn] if self._turn and not self._turn.finished else []
            return [t.as_dict() for t in self._finished[-5:] + current_one + self._queue]

    def status(self) -> dict:
        with self._lock:
            turn = self._turn
        ok, reason = self.available()
        return {
            "write_available": ok,
            "unavailable_reason": reason,
            "timeout_seconds": self.timeout_seconds,
            "current_turn": None if turn is None or turn.finished else {
                "id": turn.id, "directive": turn.directive,
                "elapsed_seconds": round(time.time() - turn.started_at, 1),
                # The deadline is DECLARED while waiting, not revealed when it fires.
                # It was needed because the adapter was not streaming and between the acknowledgment
                # and the end nothing arrived; since TSK-689 progress arrives, but the
                # deadline remains information the user must have BEFORE
                # it fires, not after.
                "expires_in_seconds": max(0, round(
                    turn.started_at + self.timeout_seconds - time.time())),
                # The detail of what it is doing, read from the transcript of the CHILD
                # session. Born because the contract did not emit `Progress`; since TSK-689
                # `ClaudeCodeAdapter` emits it, and **this reading stays the same** —
                # an explicit decision, not inertia:
                #   - it holds for the five adapters that do NOT stream, which would otherwise
                #     return to the page stuck on one line;
                #   - it gives the ORDERED history of the actions, while `turn.progress` keeps only
                #     the last: two different pieces of information, not two copies of the same;
                #   - it does not depend on the CLI output format, which changed once
                #     and may change again.
                "activity": self.turn_activity(turn)},
            "history": self.history[-10:][::-1],
            # Per-action status (TSK-1240): the most recent finished ones, the running one, then the queue
            # in the order in which it will start.
            "queue": self.queue(),
            "parity": self.tee.status(),
        }
