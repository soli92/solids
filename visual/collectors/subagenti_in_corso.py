"""Sub-agenti in corso e finiti di recente, letti dai transcript a ogni ciclo (TSK-1260, US-469).

Il pannello «Flussi» legge l'event store, che si riempie quando qualcuno lancia
`tools/analytics/subagenti_transcript.py`: non e' tempo reale. Qui si leggono direttamente i transcript
(`~/.claude/projects/<slug>/<sessione>/subagents/agent-*.jsonl` + `.meta.json`) delle sessioni toccate
di recente, con le stesse funzioni di quel lettore (`tempi`, `leggi_meta`, `letture`): nessuna logica
duplicata, nessuna scrittura.

Ciclo di lettura DICHIARATO: `refresh_seconds` (2 s). Il collettore non ha una fonte osservata in
`visual/invalidazione.py`, quindi la plancia lo rilegge allo scadere di quel tempo.

Riservatezza (US-469): escono solo tipo dell'agente, id, tempi e pagine della wiki lette. Mai testo.

Stati di un sub-agente:
  - `in_corso`: il meta non dice `finished` e il transcript e' stato scritto negli ultimi SILENZIO_S;
  - `senza_notizie`: il meta non dice `finished` ma il transcript tace da piu' di SILENZIO_S
    (interrotto, o la sessione e' chiusa): si dichiara, non si spaccia per «in corso»;
  - `finito`: il meta dice `finished`; si mostra solo se e' finito negli ultimi RECENTI_S.
"""
from __future__ import annotations

import importlib.util
import os
import time
from datetime import datetime
from pathlib import Path

from visual.collectors.base import Collector, Reading

#: Finestra delle sessioni e dei sub-agenti considerati (mtime dei file).
RECENTI_S = 10 * 60
#: Oltre questo silenzio un sub-agente non finito non si dice «in corso».
SILENZIO_S = 120
#: Variabile per indicare un'altra cartella dei transcript (test, adapter diversi).
VARIABILE_CARTELLA = "FACTORY_TRANSCRIPTS_DIR"
LABEL = "Sub-agenti adesso"

_TOOLS = Path(__file__).resolve().parents[2] / "tools" / "analytics" / "subagenti_transcript.py"


def _lettore():
    spec = importlib.util.spec_from_file_location("subagenti_transcript", _TOOLS)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _secondi(ts: str) -> float:
    return datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp()


class SubagentiInCorsoCollector(Collector):
    key = "subagenti_in_corso"
    source = "~/.claude/projects/<progetto>/<sessione>/subagents/agent-*.jsonl"
    titolo = LABEL
    descrizione = ("Sub-agenti al lavoro adesso e finiti negli ultimi minuti, letti dai registri delle sessioni a ogni "
                   "ciclo: tipo, da quanto, pagine della wiki lette. Nessun testo dei messaggi.")
    refresh_seconds = 2.0

    def __init__(self, root) -> None:
        super().__init__(root)
        self._modulo = None

    def _cartella(self, lettore) -> Path:
        altra = os.environ.get(VARIABILE_CARTELLA)
        return Path(altra) if altra else lettore.harvest.transcripts_dir(lettore.radice_principale())

    def collect(self) -> list[Reading]:
        lettore = self._modulo = self._modulo or _lettore()
        config = self.root / "factory.config.yaml"
        if not lettore.hook.abilitato(config):
            return [Reading.unavailable(self.key, self.source, "spenta: analytics.subagent_hook.enabled non è "
                                        "true in factory.config.yaml", label=LABEL)]
        cartella = self._cartella(lettore)
        if not cartella.is_dir():
            return [Reading.unavailable(self.key, str(cartella), f"cartella dei registri delle sessioni assente: {cartella}",
                                        label=LABEL)]
        adesso = time.time()
        agenti, ultimo = [], None
        for sessione in cartella.glob("*/subagents"):
            for f in sessione.glob("agent-*.jsonl"):
                try:
                    mtime = f.stat().st_mtime
                except OSError:
                    continue
                if adesso - mtime > RECENTI_S:
                    continue
                meta = lettore.leggi_meta(f)
                inizio, fine = lettore.tempi(f)
                if not inizio or not meta.get("agentType"):
                    continue
                if meta.get("finished"):
                    stato, rif = "finito", _secondi(fine)
                else:
                    stato, rif = ("in_corso" if adesso - mtime <= SILENZIO_S else "senza_notizie"), _secondi(inizio)
                ultimo = max(ultimo or 0.0, mtime)
                agenti.append({
                    "task_id": f.stem[len("agent-"):], "agente": meta["agentType"],
                    "sessione": sessione.parent.name[:8], "stato": stato,
                    "inizio_ts": lettore._iso_z(inizio), "fine_ts": lettore._iso_z(fine) if stato == "finito" else None,
                    "secondi": round(adesso - rif, 1), "silenzio_secondi": round(adesso - mtime, 1),
                    # pagine che esistono nella wiki della radice servita dalla plancia
                    "letture": lettore.letture(f, self.root),
                })
        ordine = {"in_corso": 0, "senza_notizie": 1, "finito": 2}
        agenti.sort(key=lambda a: (ordine[a["stato"]], a["secondi"]))
        in_corso = sum(1 for a in agenti if a["stato"] == "in_corso")
        vuoto = (f"nessun sub-agente in corso né finito negli ultimi {RECENTI_S // 60} minuti "
                 f"(registri delle sessioni letti in {cartella})")
        return [Reading.ok(self.key, agenti, str(cartella), unit="sub-agenti", label=LABEL, vuoto=vuoto,
                           data_at=ultimo, in_corso=in_corso, ciclo_secondi=self.refresh_seconds,
                           finestra_secondi=RECENTI_S, silenzio_secondi=SILENZIO_S)]
