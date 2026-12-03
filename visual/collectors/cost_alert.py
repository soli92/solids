"""Soglie di costo — riuso di `tools/analytics/cost_alert.py check --json` (cost-alert).

Il tool calcola costi e verdetti; qui li si mostra soltanto. Le note del verdetto (cosa il
numero non copre: altre macchine, Cursor, modelli a prezzo stimato) vanno in pagina insieme
ai numeri: senza, un costo parziale si legge come completo.

`stdin=DEVNULL` per la stessa ragione di `visual.collectors.tokens`: un sottoprocesso
lanciato da un servizio non deve restare con stdin aperto.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

from visual.collectors import attribuzione_costi
from visual.collectors.parole_costi import in_parole, riscrivi_ragioni
from visual.collectors.base import Collector, Reading, spenta_in_config

# Il controllo settimanale rilegge i transcript della settimana: ~2 s su una macchina
# carica. La scadenza lo copre; il refresh evita di pagarlo a ogni ciclo.
TIMEOUT = 15
PERIODO = {"session": "Sessione", "daily": "Giorno", "weekly": "Settimana"}

# Il dettaglio (per modello e per sessione) e' una seconda chiamata allo stesso strumento, sulla
# settimana: si paga una volta ogni `refresh_seconds`, non a ogni ciclo.
DETTAGLIO_TIMEOUT = 15
# Quanto del fondo di una registrazione si legge per cercare il titolo della sessione: Claude Code lo
# riscrive di tanto in tanto e l'ultimo e' quello che vale.
CODA_REGISTRAZIONE = 256 * 1024


def titolo_della_sessione(session_id):
    """Il titolo che Claude Code registra per la sessione, se c'e'; altrimenti None (mai l'id).

    Cerca `<id>.jsonl` sotto le cartelle dei progetti di Claude Code e legge il fondo del file per il
    record `ai-title` (o `custom-title`, scelto da chi usa la sessione, che prevale)."""
    if not session_id or not re.fullmatch(r"[0-9A-Za-z-]{8,64}", str(session_id)):
        return None
    base = Path(os.environ.get("CLAUDE_CONFIG_DIR") or (Path.home() / ".claude")) / "projects"
    try:
        trovati = list(base.glob(f"*/{session_id}.jsonl"))
    except OSError:
        return None
    migliore = None
    for percorso in trovati:
        try:
            dimensione = percorso.stat().st_size
            with open(percorso, "rb") as f:
                f.seek(max(0, dimensione - CODA_REGISTRAZIONE))
                coda = f.read().decode("utf-8", errors="replace")
        except OSError:
            continue
        scelto = {}
        for riga in coda.splitlines():
            if "title" not in riga:
                continue
            try:
                r = json.loads(riga)
            except json.JSONDecodeError:
                continue
            if r.get("type") == "ai-title" and r.get("aiTitle"):
                scelto["ai"] = str(r["aiTitle"])
            elif r.get("type") == "custom-title" and r.get("customTitle"):
                scelto["custom"] = str(r["customTitle"])
        titolo = scelto.get("custom") or scelto.get("ai")
        if titolo and (migliore is None or dimensione > migliore[0]):
            migliore = (dimensione, titolo.strip())
    return migliore[1] if migliore else None


class CostAlertCollector(Collector):
    key = "cost_alert"
    titolo = "Soglie di costo"
    descrizione = "Costo dell'operatore su questa macchina contro analytics/alert-rules.yaml."
    deadline_seconds = 3.0
    refresh_seconds = 60.0
    source = "tools/analytics/cost_alert.py check --json"

    def collect(self) -> list[Reading]:
        return riscrivi_ragioni(self._collect())

    def _collect(self) -> list[Reading]:
        # Spento non e' guasto: con la capability spenta lo strumento non si lancia. Prima lo si
        # lanciava per sapere se era spenta, e sotto carico il suo timeout di 15 s trasformava
        # una fonte spenta in «non ha risposto» (TSK-1146, misura della chat D).
        if spenta_in_config(self.root, "analytics", "cost_alert"):
            return [Reading(self.key, None, self.source, time.time(), False,
                            "spenta: il controllo dei costi è spento nella configurazione",
                            detail={"stato": "spenta"}, label=self.key),
                    attribuzione_costi.leggi(self.root)]
        tool = self.root / "tools/analytics/cost_alert.py"
        if not tool.is_file():
            return [Reading.unavailable(self.key, self.source, "cost_alert.py non presente")]
        try:
            done = subprocess.run([sys.executable, str(tool), "check", "--json"],
                                  capture_output=True, text=True, timeout=TIMEOUT,
                                  cwd=str(self.root), stdin=subprocess.DEVNULL, encoding="utf-8", errors="replace")
        except subprocess.TimeoutExpired:
            return [Reading.unavailable(self.key, self.source,
                                        f"cost_alert.py non ha risposto entro {TIMEOUT}s")]
        try:
            v = json.loads((done.stdout or "").strip() or "{}")
        except json.JSONDecodeError:
            return [Reading.unavailable(self.key, self.source, "cost_alert.py non ha restituito JSON")]
        if not v.get("enabled"):
            return [Reading.unavailable(self.key, self.source,
                                        "; ".join(v.get("notes") or ["capability spenta"]))]

        readings = []
        for r in v.get("results") or []:
            stato = "superata" if r["breached"] else f"{r['ratio'] * 100:.0f}% della soglia"
            readings.append(Reading.ok(
                f"cost_alert.{r['period']}", round(r["cost_usd"], 2), self.source, unit="USD",
                label=f"{PERIODO.get(r['period'], r['period'])} — soglia "
                      f"{r['threshold_usd']:.0f} USD, {stato} ({r['action']})",
                threshold_usd=r["threshold_usd"], breached=r["breached"], action=r["action"],
                # L'importo con piu' decimali: a 2 un costo di 0,004 USD arriverebbe uguale a «nessuna
                # sessione». Il valore resta a 2 decimali per chi lo legge dalle fonti.
                costo_esatto=round(r["cost_usd"], 4), ratio=r.get("ratio"),
                finestra=r.get("window") if isinstance(r.get("window"), dict) else None))
        readings.append(Reading.ok("cost_alert.pending", v.get("pending", 0), self.source,
                                   unit="alert", vuoto="nessun alert pendente",
                                   label="Alert da prendere in carico"))
        rel = v.get("reliability")
        if isinstance(rel, dict) and rel.get("label"):
            readings.append(Reading.ok("cost_alert.affidabilita", rel["label"], self.source,
                                       label="Affidabilità della misura",
                                       motivo=in_parole(rel.get("reason")), soglia=rel.get("threshold")))
        for i, nota in enumerate(v.get("notes") or [], 1):
            readings.append(Reading.ok(f"cost_alert.nota_{i}", in_parole(nota), self.source, label="Nota"))
        readings.append(self._dettaglio(tool))
        readings.append(attribuzione_costi.leggi(self.root))
        return readings

    def _dettaglio(self, tool: Path) -> Reading:
        """Costo per modello e sessioni piu' costose della settimana: `cost_alert.py breakdown`.
        Se non si legge, lo si dice con la ragione: il resto dei costi resta valido."""
        chiave = "cost_alert.dettaglio"
        etichetta = "Dettaglio per modello e per sessione (settimana)"
        try:
            done = subprocess.run([sys.executable, str(tool), "breakdown", "--period", "weekly", "--json"],
                                  capture_output=True, text=True, timeout=DETTAGLIO_TIMEOUT,
                                  cwd=str(self.root), stdin=subprocess.DEVNULL, encoding="utf-8", errors="replace")
            b = json.loads((done.stdout or "").strip() or "{}")
        except subprocess.TimeoutExpired:
            return Reading.unavailable(chiave, self.source,
                                       f"il dettaglio non ha risposto entro {DETTAGLIO_TIMEOUT}s", label=etichetta)
        except (json.JSONDecodeError, OSError):
            return Reading.unavailable(chiave, self.source, "il dettaglio non è leggibile", label=etichetta)
        if not isinstance(b, dict) or "by_model" not in b:
            return Reading.unavailable(chiave, self.source, "il dettaglio non è disponibile", label=etichetta)
        modelli = [{"modello": m, "costo": c} for m, c in (b.get("by_model") or {}).items()]
        sessioni = [{"titolo": titolo_della_sessione(s.get("session_id")), "costo": s.get("cost_usd")}
                    for s in (b.get("top_sessions") or []) if isinstance(s, dict)]
        return Reading.ok(chiave, len(modelli), self.source, unit="modelli", label=etichetta,
                          vuoto="nessun consumo nella settimana", modelli=modelli, sessioni=sessioni,
                          stimati=list(b.get("fallback_models") or []), costo_totale=b.get("cost_usd"))
