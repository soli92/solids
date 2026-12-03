"""Agente che sceglie l'azione di navigazione: adattatore di `claude -p` per `scegli_azione`.

Verso il modello partono solo la frase del comando e l'elenco delle azioni (id, ruolo, nome),
quello che costruisce `scegli_azione.payload`. La risposta non e' fidata: la valida `scegli`.

La chiamata reale a `claude -p --output-format json` si attiva solo con la variabile d'ambiente
`REVIEW_NAV_CLAUDE_REALE=1` (o `REVIEW_MODELLO_REALE=1`, la stessa dell'estrattore); senza, `modello_claude` rifiuta di partire. I testi escono dalla
macchina verso un servizio cloud: i partecipanti vanno avvisati all'avvio della review.
"""
from __future__ import annotations

import json
import os
import re
import time
from dataclasses import dataclass
from typing import Callable

from voice.review.modello_estrattore import chiama_claude, trova_claude
from voice.review.scegli_azione import Scelta, payload, scegli

VARIABILE_ATTIVAZIONE = "REVIEW_NAV_CLAUDE_REALE"

ISTRUZIONE = (
    "Sei l'interprete dei comandi vocali di navigazione di una pagina web. "
    "Ti arrivano una frase e l'elenco delle azioni disponibili (id, ruolo, nome). "
    "Scegli al massimo UNA azione dell'elenco che la frase chiede di eseguire; la frase puo' essere "
    "lunga e il comando stare in coda. Se la frase non chiede nessuna azione dell'elenco, "
    "rispondi con id null. Non inventare id. "
    'Rispondi solo con un oggetto JSON: {"id": "<id dell\'elenco>"} oppure {"id": null}.\n\n'
)
# TSK-1235: il primo passo resta questo, parola per parola. Quattro varianti misurate col modello reale
# (azione piu' vicina, sezione piu' probabile, etichetta `segue`, etichetta `manca`) hanno spostato le scelte:
# S005 -> nessuna azione, «tema scuro» -> Preferenze, S009 -> nessuna. La risposta `{"id": null, "manca": true}`
# resta accettata da `scegli_azione` (guardia), ma qui non si chiede.

# Secondo passo (TSK-1235): prompt di sistema separato, cosi' il primo passo non cambia.
ISTRUZIONE_SECONDO_PASSO = (
    "Sei l'interprete dei comandi vocali di navigazione di una pagina web. Per la frase che ricevi "
    "l'azione gia_eseguita ha appena cambiato sezione, e l'elenco e' quello delle azioni della sezione "
    "nuova (id, ruolo, nome). Se la frase chiedeva proprio questa sezione, rispondi con id null. "
    "Se chiedeva una cosa che sta dentro questa sezione, scegli UNA azione dell'elenco che la apre o la "
    "mostra (per esempio il pannello che la contiene); mai di nuovo gia_eseguita. Se nessuna azione "
    "dell'elenco la apre o la mostra, rispondi con id null. Non inventare id. "
    'Rispondi solo con un oggetto JSON: {"id": "<id dell\'elenco>"} oppure {"id": null}.\n\n'
)


def istruzione(p: dict) -> str:
    return ISTRUZIONE_SECONDO_PASSO if p.get("gia_eseguita") else ISTRUZIONE


class ChiamataRealeDisattivata(RuntimeError):
    pass


def perche_non_disponibile(eseguibile: str | None = None, env: dict | None = None) -> str | None:
    """Perche' la chiamata reale non partirebbe ora (None = partirebbe), senza chiamare il modello.
    Stesse condizioni di `modello_claude`: e' la verifica dell'avvio del navigatore (TSK-1234)."""
    ambiente = os.environ if env is None else env
    if "1" not in (ambiente.get(VARIABILE_ATTIVAZIONE), ambiente.get("REVIEW_MODELLO_REALE")):
        return "chiamata reale spenta (manca REVIEW_MODELLO_REALE=1)"
    exe = eseguibile or trova_claude()
    if not exe:
        return "claude non trovato"
    if not (os.path.isfile(exe) and os.access(exe, os.X_OK)):
        return f"claude non eseguibile: {exe}"
    return None


def prompt(p: dict) -> str:
    return istruzione(p) + json.dumps(p, ensure_ascii=False)


def stima_token(testo: str) -> int:
    """Stima grossolana (~4 caratteri per token): registra l'ordine di grandezza, non fattura."""
    return max(1, (len(testo) + 3) // 4)


def estrai_json(uscita: str) -> dict | None:
    """Primo oggetto JSON della risposta (il modello puo' circondarlo di testo o di recinti)."""
    m = re.search(r"\{.*?\}", uscita, re.S)
    if not m:
        return None
    try:
        v = json.loads(m.group(0))
    except ValueError:
        return None
    return v if isinstance(v, dict) else None


def _busta(uscita: str) -> dict | None:
    """Busta di `claude -p --output-format json` (oggetto con `result` e `total_cost_usd`), o None."""
    try:
        v = json.loads(uscita)
    except ValueError:
        return None
    return v if isinstance(v, dict) and "result" in v else None


@dataclass
class Misura:
    token_in: int = 0
    chiamate: int = 0
    latenze_s: tuple = ()
    costo_usd: float | None = None     # somma di `total_cost_usd` delle risposte; None se mai riportato


def modello_claude(eseguibile: str | None = None, timeout: float = 60.0, misura: Misura | None = None,
                   env: dict | None = None, modello: str | None = None) -> Callable[[dict], dict | None]:
    """Modello per `scegli`: invoca `claude -p`. Solo con la variabile d'ambiente esplicita."""
    ambiente = os.environ if env is None else env

    def chiama(p: dict):
        motivo = perche_non_disponibile(eseguibile, ambiente)
        if motivo and motivo.startswith("chiamata reale spenta"):
            raise ChiamataRealeDisattivata(f"imposta {VARIABILE_ATTIVAZIONE}=1 per chiamare il modello reale")
        if motivo:
            raise FileNotFoundError(motivo)
        exe = eseguibile or trova_claude()
        testo = prompt(p)
        t0 = time.monotonic()
        # contesto minimo (vedi `modello_estrattore.opzioni_minime`): istruzione = prompt di sistema,
        # frase + elenco da stdin, cartella di lavoro temporanea fuori dal repo
        r = chiama_claude(exe, json.dumps(p, ensure_ascii=False), istruzione(p).strip(), modello, timeout)
        if misura is not None:
            misura.chiamate += 1
            misura.token_in += stima_token(testo)
            misura.latenze_s += (time.monotonic() - t0,)
        if r.returncode != 0:
            return None
        busta = _busta(r.stdout)
        if busta is None:                       # uscita non in busta JSON: si prova come testo semplice
            return estrai_json(r.stdout)
        if misura is not None and isinstance(busta.get("total_cost_usd"), (int, float)):
            misura.costo_usd = (misura.costo_usd or 0.0) + busta["total_cost_usd"]
        if busta.get("is_error") or not isinstance(busta.get("result"), str):
            return None
        return estrai_json(busta["result"])

    return chiama


def scegli_con_claude(frase: str, elenco: dict, modello: Callable[[dict], object] | None = None,
                      gia_eseguita: str | None = None) -> Scelta:
    return scegli(frase, elenco, modello or modello_claude(), gia_eseguita)
