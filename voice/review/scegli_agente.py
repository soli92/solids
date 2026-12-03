"""Ponte fra il navigatore (node) e l'agente di navigazione: una frase e l'elenco delle azioni in ingresso
(JSON su stdin), l'azione scelta e validata in uscita (JSON su stdout).

    {"frase": "...", "elenco": {"azioni": [{"id", "ruolo", "nome"}, ...]}, "gia_eseguita": "<nome>"?}
        ->   {"id": "az-5" | null, "motivo": ...}

`gia_eseguita` (facoltativo) e' il secondo passo dopo un cambio di compartimento (TSK-1235).

La scelta la propone il modello (`agente_nav`) e la valida `scegli_azione.scegli`: un id fuori elenco non esce mai.
Codici di uscita: 0 = risposta valida (anche «nessuna azione»), 3 = agente non disponibile (chiamata reale
spenta, `claude` assente, risposta non utilizzabile): il chiamante usa il ripiego dichiarato.

Opzioni: --claude <eseguibile> e --modello <nome>; se mancano si leggono da `voice_channel.review`.
--verifica: nessuna frase in ingresso e nessuna chiamata al modello; dice se l'agente partirebbe
(0 e {"agente": true, "modello": ...}) o perche' no (3 e {"agente": false, "motivo": ...}). Lo usa il
navigatore all'avvio, per scriverlo nella riga «navigatore pronto» (TSK-1234).
"""
from __future__ import annotations

import argparse
import json
import sys

from voice.review import agente_nav
from voice.review.scegli_azione import scegli

NON_DISPONIBILE = 3
RISPOSTA_NON_VALIDA = "risposta del modello non valida"


def da_configurazione() -> tuple[str | None, str | None]:
    try:
        from voice.config import load_config
        r = load_config().review
        return r.claude_bin or None, r.modello or None
    except Exception:
        return None, None


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--claude")
    ap.add_argument("--modello")
    ap.add_argument("--verifica", action="store_true")
    a = ap.parse_args(argv)
    exe, modello = da_configurazione()
    exe, modello = a.claude or exe, a.modello or modello
    if a.verifica:
        motivo = agente_nav.perche_non_disponibile(exe)
        print(json.dumps({"agente": True, "modello": modello} if motivo is None else
                         {"agente": False, "motivo": motivo}, ensure_ascii=False))
        return 0 if motivo is None else NON_DISPONIBILE
    try:
        entrata = json.load(sys.stdin)
        frase, elenco = entrata["frase"], entrata["elenco"]
        gia = entrata.get("gia_eseguita")
        s = scegli(frase, elenco, agente_nav.modello_claude(exe, modello=modello),
                   gia if isinstance(gia, str) and gia else None)
    except Exception as ex:   # chiamata reale disattivata, claude assente, ingresso non valido...
        print(f"agente non disponibile: {type(ex).__name__}: {ex}", file=sys.stderr)
        return NON_DISPONIBILE
    if s.id is None and s.motivo == RISPOSTA_NON_VALIDA:
        print("agente non disponibile: " + RISPOSTA_NON_VALIDA, file=sys.stderr)
        return NON_DISPONIBILE
    print(json.dumps({"id": s.id, "motivo": s.motivo}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
