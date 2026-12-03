"""Letture di dettaglio dei Reparti — le quattro forme della direzione C, in un solo riquadro.

Una lettura per reparto che ha una forma (US-456 AC14): Governo «soglia», Qualità «esiti»,
Rilascio «gate», Conoscenza «documenti». Ogni forma è un modulo di
`visual/collectors/letture_reparti/` con `leggi(root) -> dict` (TSK-1136..1139): qui non si
rifà nessun calcolo, si raccolgono i quattro esiti come li dichiarano.

Perché un collettore a parte e non dentro `RepartiCollector`: due forme sono lente (il gate
interroga git, fino a 5 s sotto carico; i documenti costruiscono il grafo della wiki, 14-17 s a
freddo). Dentro i Reparti terrebbero fermo anche «in corso», che deve restare una misura di
adesso. Qui si rileggono ogni `refresh_seconds`, e una lettura lenta resta in volo e aggiorna
la cache quando finisce (`Plancia.observe`): la pagina mostra l'ultima riuscita, con la sua età.

Il dato dominante di ogni forma si calcola con la stessa funzione e la stessa regola
provvisoria dei Reparti (`reparti._dominante`): la composizione non sceglie gravità.
"""
from __future__ import annotations

from visual.collectors.base import Collector, Reading
from visual.collectors.letture_reparti import documenti, esiti, gate, soglia
from visual.collectors.reparti import _dominante

FORME = (soglia, esiti, gate, documenti)


class RepartiLettureCollector(Collector):
    key = "reparti_letture"
    source = " + ".join(m.FONTE for m in FORME)
    titolo = "Letture di dettaglio dei reparti"
    descrizione = ("Soglia per Governo, esiti per Qualità, gate per Rilascio, documenti per "
                   "Conoscenza: ciascuna con la sua fonte, la sua età e la gravità che dichiara.")
    #: Le forme lente non si rileggono a ogni ciclo: si serve l'ultima lettura riuscita.
    refresh_seconds = 120.0

    def collect(self) -> list[Reading]:
        per_reparto: dict[str, dict] = {}
        for modulo in FORME:
            esito = modulo.leggi(self.root)          # non solleva: un guasto è un dato
            esito = dict(esito, dominante=_dominante(esito.get("letture") or []))
            per_reparto[modulo.REPARTO] = esito
        date = [e["data_at"] for e in per_reparto.values() if e.get("data_at")]
        return [Reading.ok(
            self.key, per_reparto, self.source, unit="reparti", label=self.titolo,
            vuoto="nessuna lettura di dettaglio",
            data_at=max(date) if date else None,
            stati={slug: e["stato"] for slug, e in per_reparto.items()},
        )]
