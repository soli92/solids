"""Reparti — gli agenti raggruppati per reparto, con chi e' in corso e le letture di ciascuno.

Tre fonti, nessuna duplicata:

- **Chi appartiene a quale reparto**: il campo `reparto:` del frontmatter di
  `.claude/agents/*.md`. Non un documento: la mappa vive negli agenti. L'elenco degli otto
  reparti (slug -> nome esteso) e' `REPARTI` di `tools/lint/check-agent-reparto.py`, importato
  da li' e non ridefinito.
- **Chi e' in corso**: l'event store, tramite `FlussoCollector` (stessa fonte e stesso calcolo
  del Flusso: lanci meno terminati). Il parser non e' riscritto qui.
- **Letture del reparto**: quelle che questo collettore puo' dichiarare con la propria fonte
  (un agente in corso). Ogni lettura porta fonte, eta' e gravita'.

Regole PROVVISORIE, dichiarate nel payload (`reparti.elenco`, `detail.regole`) e non decise
dal committente:

1. dato dominante di un reparto = la lettura piu' grave, a parita' la piu' recente;
2. la gravita' di una lettura la assegna il collettore che la dichiara; per le letture che non
   sono di coordinamento il default dichiarato e' `info`.

Nessuna affermazione che la fonte non dica: un reparto senza lettura lo dice con le parole
della regola, non con uno zero; un frontmatter illeggibile rende l'agente «non osservabile»
con la ragione e non lo conta in nessun reparto.
"""
from __future__ import annotations

import importlib.util
import time
from pathlib import Path

from visual.collectors.base import Collector, FonteAssente, Reading
from visual.collectors.flusso import FlussoCollector

GRAVITA = ("errore", "avviso", "info")
#: Peso per ordinare: piu' alto = piu' grave.
_PESO = {"errore": 3, "avviso": 2, "info": 1}
SENZA_REPARTO = "senza-reparto"
NESSUNA_LETTURA = "Nessuna lettura per questo reparto nelle fonti lette"
#: Oltre questa eta' dell'ultimo evento, «in corso» non e' piu' una misura di adesso.
DATO_STANTIO_DOPO = 24 * 3600

REGOLA_DOMINANTE = ("la lettura più grave, a parità la più recente — provvisoria, "
                    "da confermare dal committente")
REGOLA_GRAVITA = ("le letture che non sono di coordinamento hanno gravità «info» come default, "
                  "assegnata dal collettore che dichiara la lettura, mai dalla composizione — "
                  "provvisoria, da confermare dal committente")


_LINT = Path(__file__).resolve().parents[2] / "tools" / "lint"


def _carica(nome_file: str, nome_modulo: str):
    """Carica un modulo del lint dal suo file: il nome del reparto-lint ha il trattino."""
    spec = importlib.util.spec_from_file_location(nome_modulo, _LINT / nome_file)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _carica_reparti() -> dict:
    """`REPARTI` dal file del lint, unica mappa slug -> nome esteso (mai ridefinita qui)."""
    return dict(_carica("check-agent-reparto.py", "check_agent_reparto").REPARTI)


_LC: list = []


def _frontmatter(testo: str):
    if not _LC:
        _LC.append(_carica("lint_comune.py", "lint_comune_reparti"))
    return _LC[0].frontmatter_da_testo(testo)


def _lettura(testo: str, agente: str, fonte: str, quando: float | None,
             gravita: str = "info") -> dict:
    """Una lettura di reparto. La gravita' e' scelta da chi la dichiara, qui."""
    return {"testo": testo, "agente": agente, "fonte": fonte, "gravita": gravita,
            "data_at": quando,
            "eta_secondi": None if quando is None else round(max(0.0, time.time() - quando), 1)}


def _dominante(letture: list[dict]) -> dict | None:
    """Regola provvisoria: la piu' grave, a parita' la piu' recente (senza data = la meno recente)."""
    if not letture:
        return None
    return max(letture, key=lambda x: (_PESO[x["gravita"]], x["data_at"] or 0.0))


class RepartiCollector(Collector):
    key = "reparti"
    source = ".claude/agents/*.md + analytics/events/*.jsonl"
    titolo = "Reparti"
    descrizione = ("Gli agenti per reparto, dal campo `reparto:` dei loro frontmatter; "
                   "chi è in corso, dal registro degli eventi.")

    def __init__(self, root) -> None:
        super().__init__(root)
        self._flusso = FlussoCollector(root)   # tiene la cache di lettura incrementale

    # -- mappa agente -> reparto ------------------------------------------------
    def _mappa(self, reparti: dict) -> tuple[dict, dict, int]:
        """(agente -> slug|None, agente -> ragione non osservabile, file letti)."""
        cartella = self.root / ".claude" / "agents"
        if not cartella.is_dir():
            raise FonteAssente(".claude/agents non esiste sotto la radice della factory")
        assegnati: dict[str, str | None] = {}
        illeggibili: dict[str, str] = {}
        file_letti = 0
        for f in sorted(cartella.glob("*.md")):
            if f.name.upper() == "README.MD":
                continue
            file_letti += 1
            nome = f.stem
            try:
                fm = _frontmatter(f.read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError) as problema:
                illeggibili[nome] = f"file non leggibile ({type(problema).__name__})"
                continue
            if fm is None:
                illeggibili[nome] = "frontmatter assente o non chiuso"
                continue
            nome = str(fm.get("name") or nome)
            valore = fm.get("reparto")
            valore = valore.strip().strip("\"'") if isinstance(valore, str) else ""
            # un valore vuoto o fuori dagli otto non e' un reparto: va in «senza reparto»,
            # dichiarato, e non viene attribuito per somiglianza
            assegnati[nome] = valore if valore in reparti else None
        return assegnati, illeggibili, file_letti

    # -- agenti in corso, dal flusso --------------------------------------------
    def _in_corso(self) -> tuple[list[dict] | None, str | None, float | None, str | None]:
        """(agenti in corso, ragione di non osservabilita', data dell'ultimo evento, ragione stantio)."""
        letture = {r.key: r for r in self._flusso.read()}
        nodi = letture.get("flusso.nodi")
        if nodi is None or not nodi.available:
            # se il flusso non legge, restituisce una sola lettura non disponibile con la ragione
            motivo = next((r.reason for r in letture.values() if not r.available and r.reason),
                          "registro degli eventi non leggibile")
            return None, motivo, None, None
        in_corso = [{"agente": n.get("agente"), "task": n["id"], "ts": n.get("ts")}
                    for n in nodi.value if n.get("in_corso")]
        data_at = nodi.data_at
        stantio = None
        if data_at is not None and time.time() - data_at > DATO_STANTIO_DOPO:
            giorni = int((time.time() - data_at) // 86400)
            stantio = (f"l'ultimo evento registrato risale a {giorni} giorni fa: i lanci senza "
                       "terminazione possono essere conclusi senza che nessuno lo registri")
        if nodi.detail.get("parziale"):
            stantio = (stantio + "; " if stantio else "") + "lettura parziale: tempo di lettura esaurito"
        return in_corso, None, data_at, stantio

    @staticmethod
    def _frase(v: dict) -> str:
        corso = ("in corso: non osservabile" if v["in_corso"] is None
                 else f"in corso: {v['in_corso']}")
        return f"{v['nome']}: {v['agenti_n']} agenti, {corso}"

    def collect(self) -> list[Reading]:
        reparti = _carica_reparti()
        assegnati, illeggibili, file_letti = self._mappa(reparti)
        in_corso, non_oss, data_evento, stantio = self._in_corso()
        fonte_eventi = FlussoCollector.source
        ora = time.time()

        per_reparto: dict[str, list[str]] = {s: [] for s in reparti}
        senza: list[str] = []
        for agente, slug in assegnati.items():
            (per_reparto[slug] if slug else senza).append(agente)

        corso_per_agente: dict[str, list[dict]] = {}
        for c in in_corso or []:
            corso_per_agente.setdefault(c["agente"], []).append(c)
        # un lancio il cui attore non e' un agente con reparto valido finisce in «senza reparto»
        sconosciuti = sorted(a for a in corso_per_agente
                             if a not in assegnati and a not in illeggibili)

        def voce(slug: str, nome: str, agenti: list[str], extra: list[str]) -> dict:
            letture = []
            if in_corso is not None:
                for a in agenti + extra:
                    for c in corso_per_agente.get(a, []):
                        letture.append(_lettura(
                            f"{a} in corso sul task {c['task']} (lanciato, nessuna terminazione registrata)",
                            a, fonte_eventi, _ts(c["ts"])))
            conteggi = {g: sum(1 for x in letture if x["gravita"] == g) for g in GRAVITA}
            n_corso = None if in_corso is None else sum(
                len(corso_per_agente.get(a, [])) for a in agenti + extra)
            voce_ = {
                "slug": slug, "nome": nome, "agenti": sorted(agenti),
                "agenti_n": len(agenti),
                "in_corso": n_corso,
                "in_corso_osservabile": in_corso is not None,
                "in_corso_ragione": non_oss if in_corso is None else stantio,
                "in_corso_stantio": stantio is not None,
                "in_corso_perimetro": "questa factory, registro degli eventi letto: nessun altro ambiente",
                "letture": sorted(letture, key=lambda x: (-_PESO[x["gravita"]], -(x["data_at"] or 0))),
                "conteggi_gravita": conteggi,
                "dominante": _dominante(letture),
                "nessuna_lettura": None if letture else (
                    NESSUNA_LETTURA if in_corso is not None else
                    f"{NESSUNA_LETTURA}: le letture del registro degli eventi non sono osservabili ({non_oss})"),
            }
            return voce_

        elenco = [voce(s, n, per_reparto[s], []) for s, n in reparti.items()]
        voce_senza = voce(SENZA_REPARTO, "Senza reparto", senza, sconosciuti)
        voce_senza["agenti_non_in_elenco"] = sconosciuti
        elenco.append(voce_senza)

        regole = {"dato_dominante": REGOLA_DOMINANTE, "gravita_non_coordinamento": REGOLA_GRAVITA,
                  "provvisoria": True, "gravita_default": "info", "gravita": list(GRAVITA)}
        comuni = dict(data_at=data_evento)
        out = [
            # `value` e' una frase per reparto, leggibile dal rendering generico dei riquadri;
            # i dati strutturati per il compartimento stanno in `detail.reparti`.
            Reading.ok("reparti.elenco", [self._frase(v) for v in elenco], self.source,
                       unit="reparti", label="Reparti", vuoto="nessun reparto",
                       reparti=elenco, regole=regole, agenti_letti=file_letti,
                       agenti_con_reparto=sum(len(v) for v in per_reparto.values()),
                       agenti_senza_reparto=len(senza), non_osservabili=illeggibili,
                       fonte_in_corso=fonte_eventi,
                       fonte_mappa=".claude/agents/*.md (campo reparto:)",
                       letto_il=ora, **comuni),
            # le regole provvisorie, in frasi: leggibili anche dal rendering generico
            Reading.ok("reparti.regole", [f"Dato dominante: {REGOLA_DOMINANTE}",
                                          f"Gravità: {REGOLA_GRAVITA}"], self.source,
                       label="Regole provvisorie dei reparti", regole=regole, **comuni),
        ]
        if illeggibili:
            out.append(Reading.unavailable(
                "reparti.agenti_illeggibili", ".claude/agents/*.md",
                "; ".join(f"{a}: {r}" for a, r in sorted(illeggibili.items())),
                label="Agenti non osservabili"))
        return out


def _ts(raw: object) -> float | None:
    from visual.collectors.flusso import _ts as ts
    return ts(raw)
