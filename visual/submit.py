"""Le azioni col modello della plancia: una `FactoryRuntime.submit()` per azione, in coda.

Con ADR-EP121-001 (revoca di US-288) la plancia esegue da se' le azioni deterministiche
(`visual/rilievi_azioni.py`, dal punto unico `visual/scrittore.py`). Le azioni che richiedono un
modello restano qui: ognuna diventa una `submit()` al runtime e la esegue la sessione. Questo
modulo non scrive nessun file: lo verifica un test sull'AST.

Coda (EP-121 TSK-1240): un'azione cliccata mentre un'altra e' in corso **non e' rifiutata**, va
in coda e parte quando la precedente finisce, nell'ordine di arrivo (FIFO). Il clic torna subito.
In esecuzione ce n'e' sempre una sola: due `submit()` parallele dalla stessa superficie sarebbero
due richieste concorrenti alla stessa sessione. Ogni azione ha il proprio stato (`in coda`,
`in corso`, `fatta`, `errore`). Un'azione che non finisce entro `timeout_seconds` scade con un
errore visibile e libera la coda. Le azioni deterministiche non passano da qui, quindi non
aspettano mai la coda.

Runtime non raggiungibile ⇒ **fail-closed in scrittura, fail-open in lettura**: i
comandi si disabilitano dichiarando la ragione, le viste continuano a funzionare.
"""
from __future__ import annotations

import asyncio
import re
import threading
import time
import uuid
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from visual.catalogo import (_COMANDO, CAPABILITIES, CatalogoErrore, _celle,
                             _separatore, costruisci)
from visual.channel import VisualChannel
from visual.parita import Tee

#: Azioni offerte dalla plancia. NON sono hardcoded nel frontend ne' qui: si derivano dal
#: catalogo dei comandi (`visual/catalogo.py`, da CAPABILITIES.md e `.claude/commands/`) e
#: dallo stato delle capability in `factory.config.yaml` (US-290 AC1, US-454 AC2/AC4). Ognuna
#: dichiara se e' difficile da annullare — nel qual caso la conferma deve descrivere la
#: CONSEGUENZA, non chiedere «sei sicuro».
STATO_ACCESO = "acceso"
STATO_SPENTO = "spento"
STATO_NON_VERIFICABILE = "non verificabile"

#: Conseguenza di un comando che la plancia non sa classificare: mai esecuzione diretta.
CONSEGUENZA_DEFAULT = ("Questo comando non e' classificato dalla plancia: non si sa cosa "
                       "modifichera'. Parte solo dopo la tua conferma, e la sessione lo "
                       "esegue come lo eseguirebbe da terminale.")

_NESSUNA = object()

#: Eccezioni al gate che il comando dichiara in CAPABILITIES.md (colonna «Sempre attiva?»):
#: `comando -> (chiave di factory.config.yaml con `enabled: true`, o None se sempre
#: disponibile, motivazione)`. La regola e' la derivazione dal gate dichiarato; una voce qui
#: si scrive solo quando quel gate non si legge o e' sbagliato, e porta il perche'. Oggi
#: nessun comando lo richiede: ogni gate leggibile e' letto, gli altri restano «non
#: verificabile». Una voce senza motivazione e' un difetto (test).
ECCEZIONI_GATE: dict[str, tuple[str | None, str]] = {}

_GATE_ENABLED = re.compile(r"`([a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)*)\.enabled\b")
_GIRA_SPENTO = re.compile(r"anche a flag spento|gira anche spent", re.I)
_APOSTROFO = re.compile(r"(?<![\w'])([A-Za-z]*[aeiou])'(?![\w'])")
_ACCENTATE = {"a": "à", "e": "è", "i": "ì", "o": "ò", "u": "ù"}
_ACUTE = {"perche", "poiche", "affinche", "finche", "benche", "anziche", "giacche", "cosicche",
          "sicche", "purche", "nonche", "ne", "ne'"}


def normalizza_apostrofi(testo: str) -> str:
    """«e'» → «è», «perche'» → «perché», «qualita'» → «qualità»: CAPABILITIES.md scrive
    l'accento come apostrofo. Tocca solo l'apostrofo che chiude una parola; «po'» e le
    virgolette singole restano."""
    def sostituisci(m: re.Match) -> str:
        parola = m.group(1)
        if parola.lower() == "po":
            return m.group(0)
        ultima = parola[-1].lower()
        accento = "é" if ultima == "e" and parola.lower() in _ACUTE else _ACCENTATE[ultima]
        return parola[:-1] + (accento.upper() if parola[-1].isupper() else accento)
    return _APOSTROFO.sub(sostituisci, testo)


def _famiglia_leggibile(famiglia: str) -> str:
    testo = normalizza_apostrofi(famiglia).strip()
    return testo[:1].upper() + testo[1:]


@dataclass(frozen=True)
class Gate:
    """Cio' che un comando dichiara su quando e' disponibile."""
    chiave: str | None            # `analytics.sprint_progress`; None se non c'e' una chiave
    leggibile: bool               # False: il testo dichiarato non e' un gate che si sa leggere
    dichiarato: str               # il testo della cella, per la ragione
    fonte: str                    # `CAPABILITIES.md:56` o l'eccezione
    anche_spento: bool = False    # il comando dichiara di girare anche a flag spento


def gate_dichiarati(testo: str) -> dict[str, Gate]:
    """Il gate di ogni comando letto dalla colonna «Sempre attiva?» di CAPABILITIES.md
    (misurato sul repo reale: 72 comandi su 72 la dichiarano; il frontmatter di
    `.claude/commands/` ha una chiave di gate solo in 5 e il corpo cita chiavi anche solo
    di passaggio). Vale la prima riga in cui il comando compare con quella colonna."""
    out: dict[str, Gate] = {}
    intestazione: list[str] = []
    for n, riga in enumerate(testo.splitlines(), start=1):
        if riga.startswith("## "):
            intestazione = []
            continue
        if not riga.lstrip().startswith("|"):
            if not riga.strip():
                intestazione = []
            continue
        celle = _celle(riga)
        if _separatore(celle):
            continue
        if not intestazione:
            intestazione = [c.lower() for c in celle]
            continue
        if len(celle) < 3 or len(intestazione) < 3 or not intestazione[2].startswith("sempre"):
            continue
        cella = celle[2]
        chiave = _GATE_ENABLED.search(cella)
        for nome in dict.fromkeys(_COMANDO.findall(celle[1])):
            if nome in out:
                continue
            fonte = f"{CAPABILITIES}:{n}"
            if chiave:
                out[nome] = Gate(chiave.group(1), True, cella, fonte,
                                 bool(_GIRA_SPENTO.search(cella)))
            elif re.match(r"si\b", cella.strip(), re.I):
                out[nome] = Gate(None, True, cella, fonte)
            else:
                out[nome] = Gate(None, False, cella, fonte)
    return out


#: Tre classi di conferma (TSK-1253 D8, TSK-1267), derivate dalla conseguenza dichiarata qui:
#: - solo lettura (`None`): nessuna conferma. Non modifica file versionati ne' sistemi esterni;
#:   cache e indici locali ricostruibili (indice di ricerca) sono ammessi;
#: - scrive (testo): conferma con la conseguenza in parole, quella del comportamento di default e
#:   dei flag che la cambiano. Un comando che puo' scrivere con un flag o un sottocomando sta qui;
#: - non classificato (`CONSEGUENZA_DEFAULT`): solo se la conseguenza non si puo' dichiarare, con
#:   la ragione in `NON_CLASSIFICATI`. Un comando nuovo non elencato eredita questa classe, e un
#:   test lo segnala finche' non viene classificato.
#: Le conseguenze sono lette dai file `.claude/commands/<nome>.md` (2026-11-27).
CONSEGUENZE_COMANDI: dict[str, str | None] = {
    # ── solo lettura ──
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
    "test": None,   # EP-126: lancia i test; scrive solo log nello scratchpad e la cache delle durate (ADR-EP124-001)
    "pattern-view": None,
    # ── scrive: wiki e sorgenti ──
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
    # ── scrive: codice e kanban ──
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
    # ── scrive: report, analisi, documenti ──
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
    # ── scrive: configurazione, ambiente, processi ──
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
    # ── scrive: dati degli ambienti ──
    "log": "Legge i log dell'ambiente in sola lettura, con i dati personali mascherati. Solo "
           "«noise-add» con il token di conferma scrive una regola nel profilo dei log.",
    "db": "Legge il database dell'ambiente in sola lettura lato server. La scrittura è spenta per "
          "default; se accesa, si ferma alla prova a vuoto e chiede una conferma con un token.",
    "storage": "Legge lo storage dell'ambiente (elenchi, metadati, link firmati, download in una "
               "cartella non versionata). Caricare o cancellare è spento per default e, se acceso, "
               "passa da prova a vuoto e conferma.",
    "minio": "Come /storage: legge lo storage dell'ambiente; caricare o cancellare è spento per "
             "default e, se acceso, passa da prova a vuoto e conferma.",
    # ── scrive: verso l'esterno ──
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

#: Comandi che restano «non classificato», con la ragione: la conseguenza non si puo' dichiarare.
#: Vuoto il 2026-11-27: ogni comando del catalogo ha una conseguenza dichiarabile.
NON_CLASSIFICATI: dict[str, str] = {}

CLASSE_SOLO_LETTURA = "solo-lettura"
CLASSE_SCRIVE = "scrive"
CLASSE_NON_CLASSIFICATO = "non-classificato"


#: Etichette leggibili dei comandi gia' noti all'interfaccia; gli altri si chiamano col comando.
ETICHETTE_COMANDI = {
    "run": "Stato del progetto",
    "lint": "Controllo di salute",
    "sprint-progress": "Avanzamento sprint",
    "kanban-status": "Chi sta su cosa",
    "promote": "Promuovi una pagina",
}


#: Descrizione mostrata per i comandi noti all'interfaccia. Quelle di CAPABILITIES.md sono
#: scritte con l'apostrofo al posto dell'accento («e'», «integrita'») e in pagina andrebbero
#: lette cosi': per gli altri comandi si usa la descrizione del catalogo.
DESCRIZIONI_COMANDI = {
    "run": "Mostra lo stato del progetto e il prossimo passo suggerito",
    "lint": "Verifica wiki/ e management/kanban/. Solo report, non corregge nulla",
    "sprint-progress": "Burndown dello sprint corrente",
    "kanban-status": "Chi lavora su cosa nel kanban e quanti si pestano i piedi",
    "promote": "Promuove una pagina wiki allo stato successivo",
}


@dataclass(frozen=True)
class Azione:
    nome: str
    direttiva: str
    descrizione: str
    #: `None` = nessuna conferma. Altrimenti e' il testo che dice cosa accadra'.
    conseguenza: str | None = None
    #: Flag di `factory.config.yaml` che deve essere acceso perche' l'azione esista.
    richiede_capability: str | None = None
    stato: str = STATO_ACCESO
    #: Perche' non e' «acceso»: dalla config, mai inventata.
    ragione: str | None = None
    #: Il gate dichiarato dal comando (o dall'eccezione): da qui si deriva lo stato.
    gate: "Gate | None" = None
    #: Famiglia di CAPABILITIES.md in cui il comando compare («Altri comandi» se in nessuna).
    famiglia: str = ""
    #: Argomento dichiarato dal file del comando (`visual/catalogo.Argomento`), None se non ne prende.
    argomento: Any = None

    @property
    def difficile_da_annullare(self) -> bool:
        return self.conseguenza is not None

    @property
    def classe(self) -> str:
        """Classe di conferma (TSK-1267): derivata dalla conseguenza, mai scritta a parte."""
        if self.conseguenza is None:
            return CLASSE_SOLO_LETTURA
        return CLASSE_NON_CLASSIFICATO if self.conseguenza == CONSEGUENZA_DEFAULT else CLASSE_SCRIVE

    @property
    def obbligatorio(self) -> bool:
        return bool(self.argomento and self.argomento.obbligatorio)

    def as_dict(self) -> dict:
        return {"nome": self.nome, "direttiva": self.direttiva,
                "descrizione": self.descrizione, "conseguenza": self.conseguenza,
                "difficile_da_annullare": self.difficile_da_annullare,
                "stato": self.stato, "ragione": self.ragione, "famiglia": self.famiglia,
                "classe": self.classe,
                "ragione_non_classificato": NON_CLASSIFICATI.get(self.direttiva.lstrip("/")),
                "argomento": self.argomento.as_dict() if self.argomento else None,
                "obbligatorio": self.obbligatorio,
                # In evidenza nel pannello Comandi (TSK-1253, DECISIONI I7): i comandi che l'interfaccia
                # conosce per nome. Gli altri si raggiungono da «Tutti i comandi» e dalla tavolozza.
                "in_evidenza": self.direttiva.lstrip("/") in ETICHETTE_COMANDI}


def _mappa_enabled(testo: str) -> dict[tuple[str, ...], str | None]:
    """In un solo passaggio: percorso di chiavi (`("a",)` o `("a", "b")`) -> `true`/`false` del suo
    `enabled:`, `None` se il valore e' altro. Vale la prima occorrenza di ogni percorso.
    Riconosce solo la forma a uno o due livelli, come `Plancia.capability_attive()`."""
    mappa: dict[tuple[str, ...], str | None] = {}
    attuale: list[str] = []   # percorso di chiavi aperto: indice = livello di rientro / 2
    for riga in testo.splitlines():
        corpo = riga.split("#")[0].rstrip() if not riga.lstrip().startswith("#") else ""
        if not corpo.strip():
            continue
        livello = (len(corpo) - len(corpo.lstrip())) // 2
        voce = re.match(r"([A-Za-z_][\w.-]*):\s*(.*)$", corpo.strip())
        if not voce:
            continue
        del attuale[livello:]
        if livello > len(attuale):
            continue
        if voce.group(1) == "enabled":
            valore = voce.group(2).strip()
            mappa.setdefault(tuple(attuale), valore if valore in ("true", "false") else None)
        attuale.append(voce.group(1))
    return mappa


def _valore_enabled(testo: str, chiave: str) -> str | None:
    """`true`/`false` dell'`enabled:` di `chiave` (`a` o `a.b`), `None` se non si legge."""
    return _mappa_enabled(testo).get(tuple(chiave.split(".")))


#: Config gia' letta e analizzata, per file: `(st_mtime_ns, st_size) -> (testo, mappa)`. In memoria,
#: nel processo; si rinnova da sola quando il file cambia (la plancia chiede lo stato ogni 0,25 s).
_CONFIG_IN_CACHE: dict[str, tuple[tuple[int, int], str, dict]] = {}
_CONFIG_LOCK = threading.Lock()


def _config_in_cache(root: Path) -> tuple[str, dict]:
    """(testo, mappa enabled) di `factory.config.yaml` di `root`. Alza `OSError` se non si legge."""
    percorso = root / "factory.config.yaml"
    stato = percorso.stat()
    chiave = (stato.st_mtime_ns, stato.st_size)
    with _CONFIG_LOCK:
        voce = _CONFIG_IN_CACHE.get(str(percorso))
    if voce is not None and voce[0] == chiave:
        return voce[1], voce[2]
    testo = percorso.read_text(encoding="utf-8", errors="replace")
    mappa = _mappa_enabled(testo)
    with _CONFIG_LOCK:
        _CONFIG_IN_CACHE[str(percorso)] = (chiave, testo, mappa)
    return testo, mappa


def stato_capability(root: Path, chiave: str, testo: str | dict | None = None) -> tuple[str, str | None]:
    """(stato, ragione) di una capability dalla config. Non verificabile e' un esito, non un errore.
    `testo`: la config gia' letta, come testo o come mappa di `_config_in_cache` (chi valuta molti
    comandi la legge una volta sola)."""
    try:
        if testo is None:
            testo = _config_in_cache(root)[1]
    except OSError as problema:
        return STATO_NON_VERIFICABILE, f"factory.config.yaml non leggibile: {problema.strerror or problema}"
    mappa = testo if isinstance(testo, dict) else _mappa_enabled(testo)
    valore = mappa.get(tuple(chiave.split(".")))
    if valore == "true":
        return STATO_ACCESO, None
    if valore == "false":
        return STATO_SPENTO, f"`{chiave}.enabled: false` in factory.config.yaml (serve true)"
    return STATO_NON_VERIFICABILE, (f"`{chiave}.enabled` non trovato in factory.config.yaml "
                                    "come true o false a uno o due livelli")


@dataclass
class Turno:
    """Un'azione col modello: in coda, in corso o conclusa. In esecuzione ce n'e' una sola alla
    volta, di proposito: due turni paralleli dalla stessa superficie sarebbero due richieste
    concorrenti alla stessa sessione. Le altre aspettano in coda (TSK-1240)."""

    id: str
    direttiva: str
    avviato_a: float = field(default_factory=time.time)
    concluso: bool = False
    errore: str | None = None
    accodato_a: float = field(default_factory=time.time)
    partito: bool = False

    @property
    def stato(self) -> str:
        if not self.partito:
            return "in coda"
        if not self.concluso:
            return "in corso"
        return "errore" if self.errore else "fatta"

    def as_dict(self) -> dict:
        return {"id": self.id, "direttiva": self.direttiva, "stato": self.stato, "errore": self.errore,
                "inviato_a": self.accodato_a}


class RuntimeNonDisponibile(RuntimeError):
    """Nessun adapter utilizzabile. Porta con se' la ragione: un comando disabilitato
    senza spiegazione manda a indovinare."""


def _config_vocale(root: Path, VoiceConfig: Any, load_config: Any) -> Any:
    """La configurazione del runtime dal `factory.config.yaml` di `root`, o i default."""
    percorso = root / "factory.config.yaml"
    if not percorso.is_file():
        return VoiceConfig()
    try:
        return load_config(str(percorso))
    except Exception:  # noqa: BLE001 — una config vocale invalida non spegne la plancia
        return VoiceConfig()


class Submitter:
    """L'unico percorso di scrittura. Non scrive: chiede alla sessione di scrivere."""

    def __init__(self, root: Path, channel: VisualChannel, *, runtime: Any | None = None,
                 tee: Tee | None = None, timeout_seconds: int = 300) -> None:
        self.root, self.channel = root, channel
        self.timeout_seconds = timeout_seconds
        # Un solo flusso, N consumatori. Il canale audio si registra qui con
        # `tee.aggiungi(...)`: i due canali non hanno due fonti da riconciliare.
        self.tee = tee or Tee(channel)
        self._runtime = runtime
        self._turno: Turno | None = None
        #: Azioni in attesa, nell'ordine di arrivo, e le ultime concluse (per lo stato per azione).
        self._coda: list[Turno] = []
        self._concluse: list[Turno] = []
        #: Traccia in memoria delle direttive inviate. NON e' l'event store: scriverci
        #: violerebbe US-288, e il record durevole lo produce la sessione quando esegue
        #: la direttiva. Questa e' la risposta alla domanda «cosa ho chiesto io da qui»,
        #: che nessuna altra fonte sa dare perche' la sessione registra l'azione, non
        #: la sua provenienza. Va persa al riavvio, ed e' il prezzo di non scrivere.
        self.storico: list[dict] = []
        self._lock = threading.Lock()
        self._motivo_indisponibile: str | None = None
        self._catalogo_cache: tuple | None = None
        self.errore_catalogo: str | None = None

    # -- disponibilita' -------------------------------------------------------
    def runtime(self) -> Any:
        if self._runtime is not None:
            return self._runtime
        try:
            from voice.config import VoiceConfig, load_config
            from voice.runtime.claude_code_adapter import ClaudeCodeAdapter
        except ImportError as mancante:
            self._motivo_indisponibile = f"adapter non importabile: {mancante}"
            raise RuntimeNonDisponibile(self._motivo_indisponibile) from mancante
        try:
            # Si riusa la configurazione del Voice Channel: i due canali parlano allo
            # stesso runtime, quindi devono parlarci con gli stessi parametri —
            # `allowed_tools`, timeout, binario. Una seconda configurazione sarebbe una
            # seconda verita' sullo stesso oggetto, ed e' da li' che nasce la deriva.
            # Letta davvero dal `factory.config.yaml` della factory osservata: con il solo
            # `VoiceConfig()` la plancia usava sempre i default del codice e ignorava la config
            # (2026-11-18, `claude_code_allowed_tools`). Config assente o illeggibile: default.
            configurazione = _config_vocale(self.root, VoiceConfig, load_config)
            # Stesso adapter, attesa diversa: il default di 120 s e' tarato su una domanda
            # parlata, e una direttiva come `/run` non ci sta dentro — il primo test
            # funzionale e' scaduto esattamente li'. Cambiare il parametro NON e'
            # modificare il Voice Channel: `git diff voice/` resta a zero.
            configurazione.runtime.claude_code_timeout = self.timeout_seconds
            adapter = ClaudeCodeAdapter(configurazione, repo_dir=str(self.root))
            if getattr(adapter, "_startup_error", ""):
                self._motivo_indisponibile = adapter._startup_error
                raise RuntimeNonDisponibile(self._motivo_indisponibile)
            self._runtime = adapter
        except RuntimeNonDisponibile:
            raise
        except Exception as problema:  # noqa: BLE001
            self._motivo_indisponibile = f"adapter non inizializzabile: {problema}"
            raise RuntimeNonDisponibile(self._motivo_indisponibile) from problema
        return self._runtime

    def disponibile(self) -> tuple[bool, str | None]:
        """(scrittura possibile, ragione se no). Fail-closed: in dubbio, no."""
        try:
            self.runtime()
        except RuntimeNonDisponibile as problema:
            return False, str(problema)
        return True, None

    def catalogo(self) -> tuple[Azione, ...]:
        """Le azioni derivate da CAPABILITIES.md e `.claude/commands/` (stato non applicato).
        Catalogo illeggibile: vuoto e ragione in `errore_catalogo`, mai un elenco a mano."""
        try:
            chiave = tuple((self.root / f).stat().st_mtime_ns
                           for f in ("CAPABILITIES.md", ".claude/commands"))
        except OSError:
            chiave = None
        if chiave is not None and self._catalogo_cache and self._catalogo_cache[0] == chiave:
            return self._catalogo_cache[1]
        try:
            voci = costruisci(self.root).voci
        except CatalogoErrore as problema:
            self.errore_catalogo = str(problema)
            return ()
        self.errore_catalogo = None
        try:
            gate = gate_dichiarati((self.root / CAPABILITIES).read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError):
            gate = {}
        for nome, (chiave, motivo) in ECCEZIONI_GATE.items():
            gate[nome] = Gate(chiave, True, motivo, "eccezione in visual/submit.py")
        azioni = tuple(
            Azione(ETICHETTE_COMANDI.get(v.nome, f"/{v.nome}"), f"/{v.nome}",
                   normalizza_apostrofi(DESCRIZIONI_COMANDI.get(v.nome, v.descrizione)),
                   conseguenza=CONSEGUENZE_COMANDI.get(v.nome, CONSEGUENZA_DEFAULT),
                   richiede_capability=gate[v.nome].chiave if v.nome in gate else None,
                   gate=gate.get(v.nome), famiglia=_famiglia_leggibile(v.famiglia),
                   argomento=v.argomento)
            for v in voci)
        if chiave is not None:
            self._catalogo_cache = (chiave, azioni)
        return azioni

    def _con_stato(self, azione: Azione, attive: set[str] | None,
                   config: str | dict | None = None) -> Azione:
        gate = azione.gate
        if gate is None:
            return replace(azione, stato=STATO_NON_VERIFICABILE,
                           ragione=f"nessun gate dichiarato per {azione.direttiva} in "
                                   f"{CAPABILITIES}: lo stato non si puo' verificare")
        if not gate.leggibile:
            return replace(azione, stato=STATO_NON_VERIFICABILE,
                           ragione=f"il gate dichiarato ({gate.fonte}) non e' una chiave "
                                   f"`enabled` che la plancia sa leggere: «{gate.dichiarato}»")
        chiave = gate.chiave
        if chiave is None or (attive is not None and chiave in attive):
            return azione
        stato, ragione = stato_capability(self.root, chiave, config)
        if stato == STATO_ACCESO and attive is not None:
            # la config dice acceso ma chi ha chiamato no: non si sceglie
            stato, ragione = (STATO_NON_VERIFICABILE,
                              f"`{chiave}` e' acceso in factory.config.yaml ma non fra le capability attive")
        elif stato == STATO_SPENTO and gate.anche_spento:
            stato, ragione = (STATO_NON_VERIFICABILE,
                              f"`{chiave}.enabled` e' false ma il comando dichiara di girare "
                              f"anche a flag spento ({gate.fonte}): il flag non decide se parte")
        return replace(azione, stato=stato, ragione=ragione)

    def azioni(self, capability_attive: set[str] | None = None, *, tutte: bool = False) -> list[dict]:
        """Le azioni derivate dal catalogo e dallo stato delle capability. Di default solo quelle
        accese (cio' che si puo' lanciare); con `tutte=True` anche spente e non verificabili,
        ciascuna con la propria ragione. `capability_attive=None`: lo stato viene dalla config."""
        try:
            config = _config_in_cache(self.root)[1]
        except OSError:
            config = None   # stato_capability lo rilegge e dichiara «non leggibile»
        out = [self._con_stato(a, capability_attive, config) for a in self.catalogo()]
        # le ragioni sono lette in pagina: l'accento scritto come apostrofo si rende come accento
        return [{**a.as_dict(), "ragione": normalizza_apostrofi(a.ragione) if a.ragione else None}
                for a in out if tutte or a.stato == STATO_ACCESO]

    # -- invio ----------------------------------------------------------------
    def invia(self, direttiva: str, *, conferma: bool = False) -> dict:
        """Manda una direttiva al runtime. Non tocca nessun file della factory."""
        parole = direttiva.split()
        azione = next((a for a in self.catalogo() if parole and a.direttiva == parole[0]), None)
        # Argomento obbligatorio assente: rifiutato dal server, prima di ogni conferma (TSK-1266).
        if azione is not None and azione.obbligatorio and len(parole) < 2:
            return {"stato": "argomento-mancante", "direttiva": direttiva,
                    "argomento": azione.argomento.as_dict(),
                    "ragione": f"{azione.direttiva} richiede l'argomento «{azione.argomento.nome}» "
                               f"({azione.argomento.descrizione})"}
        # Un comando che il catalogo non conosce non parte mai da solo: da confermare.
        conseguenza = azione.conseguenza if azione else CONSEGUENZA_DEFAULT
        if conseguenza is not None and not conferma:
            return {"stato": "conferma-richiesta", "conseguenza": conseguenza,
                    "direttiva": direttiva}

        ok, ragione = self.disponibile()
        if not ok:
            # Fail-closed in scrittura: si rifiuta dichiarando la ragione, non si prova.
            return {"stato": "non-disponibile", "ragione": ragione}

        turno = Turno(id=str(uuid.uuid4())[:8], direttiva=direttiva)
        with self._lock:
            self.storico.append({"turno": turno.id, "direttiva": direttiva,
                                 "origine": "canale-visivo", "a": turno.accodato_a})
            del self.storico[:-50]
            if self._turno and not self._turno.concluso:
                self._coda.append(turno)
                return {"stato": "in-coda", "turno": turno.id, "direttiva": direttiva,
                        "posizione": len(self._coda),
                        "ragione": "un'altra azione è in corso: questa parte quando finisce (ordine di arrivo)"}
            self._avvia(turno)
        return {"stato": "avviato", "turno": turno.id, "direttiva": direttiva}

    def _avvia(self, turno: Turno) -> None:
        """Mette in esecuzione `turno`. Va chiamata con `self._lock` preso."""
        turno.partito, turno.avviato_a = True, time.time()
        self._turno = turno
        self.channel.begin_turn()
        threading.Thread(target=self._consuma, args=(turno,), daemon=True).start()

    def _prossimo(self, concluso: Turno) -> None:
        """Turno concluso (fatto, errore o scaduto): lo segna concluso, lo archivia e avvia il primo
        della coda, tutto sotto lo stesso lock (il passaggio e' atomico per `stato()`)."""
        with self._lock:
            concluso.concluso = True
            if concluso not in self._concluse:
                self._concluse.append(concluso)
                del self._concluse[:-10]
            if self._turno is concluso and self._coda:
                self._avvia(self._coda.pop(0))

    def _consuma(self, turno: Turno) -> None:
        """Consuma gli eventi del runtime nel canale visivo. Nessuna scrittura su disco."""
        from voice.runtime.factory_runtime import Done, Error

        async def scorri() -> None:
            async for evento in self.runtime().submit(turno.direttiva, turno.id):
                self.tee.dispatch(evento)
                if isinstance(evento, (Done, Error)):
                    # `concluso` lo mette `_prossimo`, insieme alla partenza del successivo:
                    # nessun istante in cui la plancia risulta libera con la coda piena.
                    turno.errore = getattr(evento, "message", None)

        async def con_scadenza() -> None:
            # Un'azione appesa non tiene ferma la coda: scade dopo il timeout dichiarato.
            await asyncio.wait_for(scorri(), timeout=self.timeout_seconds)

        try:
            asyncio.run(con_scadenza())
        except asyncio.TimeoutError:
            frase = (f"azione scaduta dopo {self.timeout_seconds} s senza risposta dalla sessione: "
                     "la coda riparte con la successiva")
            self.tee.dispatch(Error(frase))
            turno.errore = frase
        except Exception as problema:  # noqa: BLE001
            from voice.runtime.factory_runtime import Error as ErroreRuntime
            self.tee.dispatch(ErroreRuntime(f"{type(problema).__name__}: {problema}"))
            turno.errore = str(problema)
        finally:
            self._prossimo(turno)

    def attivita_del_turno(self, turno: Turno) -> list[dict]:
        """Cosa sta facendo la sessione che esegue la direttiva, adesso.

        Non e' telemetria nuova: e' il transcript che il runtime scrive comunque, e che
        nessuno stava leggendo. Read-only, come tutto il resto.
        """
        try:
            from visual.collectors.sessione import azioni_da, transcript_del_turno
            azioni: list[dict] = []
            for percorso in transcript_del_turno(self.root, turno.avviato_a):
                azioni += azioni_da(percorso, self.root, turno.avviato_a)
            azioni.sort(key=lambda a: a["a"])
            return azioni[-12:][::-1]
        except Exception:  # noqa: BLE001 — il dettaglio e' un di piu', non deve rompere il turno
            return []

    def rispondi(self, testo: str) -> dict:
        """Risponde all'agente: a un `Question` esplicito **o** a un turno concluso.

        **Perche' non basta il `Question`.** Il tipo esiste nel contratto dal 2026-07-08 e
        lo emette **un solo adapter su sei** (quello di Claude Code, e solo quando c'e' una
        domanda): verificato il 2026-11-19 con `grep -c 'yield Question' voice/runtime/*.py`,
        che da' 1 in `claude_code_adapter.py` e 0 negli altri. Una domanda dell'agente
        arriva dentro il `SpokenSummary` — «Palla a te: approvi Wave 1?» — e il turno si chiude
        come qualunque altro.

        Fino al 2026-09-24 questo metodo rifiutava la risposta con «nessun gate aperto»:
        la domanda finiva in un vicolo cieco, e la plancia diceva «Il lavoro si e' concluso»
        mentre l'agente aspettava. US-289 era verde perche' il suo test usava un runtime
        finto che `Question` lo emetteva — il difetto che questa factory chiama **handle
        falso**, introdotto qui da chi scriveva il test.

        Il rimedio non e' indovinare se la sintesi contenga una domanda: e' **non far
        dipendere la risposta da un evento che nessuno produce**. Si risponde quando c'e'
        un turno concluso, perche' proseguire una conversazione e' sempre legittimo. Il
        `Question` esplicito resta trattato come tale — piu' prominente, con il focus —
        quando un adapter comincera' a emetterlo.
        """
        istantanea = self.channel.snapshot()
        if istantanea.get("question"):
            self.channel.answer_question()
        elif istantanea.get("phase") == "inattivo":
            return {"stato": "nessun-turno",
                    "ragione": "non c'è nessun lavoro a cui rispondere: avvia prima un comando"}
        return self.invia(testo, conferma=True)

    def coda(self) -> list[dict]:
        with self._lock:
            corrente = [self._turno] if self._turno and not self._turno.concluso else []
            return [t.as_dict() for t in self._concluse[-5:] + corrente + self._coda]

    def stato(self) -> dict:
        with self._lock:
            turno = self._turno
        ok, ragione = self.disponibile()
        return {
            "scrittura_disponibile": ok,
            "ragione_indisponibile": ragione,
            "timeout_secondi": self.timeout_seconds,
            "turno_in_corso": None if turno is None or turno.concluso else {
                "id": turno.id, "direttiva": turno.direttiva,
                "da_secondi": round(time.time() - turno.avviato_a, 1),
                # La scadenza e' DICHIARATA mentre si attende, non rivelata quando scatta.
                # Serviva perche' l'adapter non era streaming e fra l'acknowledgment e la
                # fine non arrivava nulla; da TSK-689 gli avanzamenti arrivano, ma la
                # scadenza resta comunque un'informazione che l'utente deve avere PRIMA
                # che scatti, non dopo.
                "scade_fra_secondi": max(0, round(
                    turno.avviato_a + self.timeout_seconds - time.time())),
                # Il dettaglio di cosa sta facendo, letto dal transcript della sessione
                # FIGLIA. Nato perche' il contratto non emetteva `Progress`; da TSK-689
                # `ClaudeCodeAdapter` lo emette, e **questa lettura resta lo stesso** —
                # decisione esplicita, non inerzia:
                #   - vale per i cinque adapter che NON fanno streaming, che altrimenti
                #     tornerebbero alla pagina ferma su una riga;
                #   - da la storia ORDINATA delle azioni, mentre `turn.progress` tiene solo
                #     l'ultima: sono due informazioni diverse, non due copie della stessa;
                #   - non dipende dal formato di output della CLI, che e' cambiato una volta
                #     e puo' cambiare ancora.
                "attivita": self.attivita_del_turno(turno)},
            "storico": self.storico[-10:][::-1],
            # Stato per azione (TSK-1240): le concluse piu' recenti, quella in corso, poi la coda
            # nell'ordine in cui partira'.
            "coda": self.coda(),
            "parita": self.tee.stato(),
        }
