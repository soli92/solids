"""Modello reale dell'estrattore: `claude -p` in cloud, con il costo di ogni blocco.

Il trasporto e' iniettabile: una funzione `prompt -> stdout` (JSON di `claude -p --output-format json`).
Quello vero parte solo con REVIEW_MODELLO_REALE=1 e se `claude` e' installato; altrimenti il provider
e' spento e si solleva `NonOsservabile`: mai una estrazione vuota spacciata per «nessun rilievo».
Verso il modello va un solo blocco di segmenti, entro `max_caratteri`: un blocco piu' grande non parte.

Per ogni blocco si registra `{token_in, token_out, costo, durata}`; `--costi <file>` ne mostra la somma.
Se la risposta non riporta i token o il costo, il campo resta None: non si stima.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from typing import Callable

from voice.review.costi_sessione import leggi as leggi_costi
from voice.review.prompt_estrattore import ISTRUZIONI, analizza_risposta, costruisci_prompt

MAX_CARATTERI = 20000
VARIABILE = "REVIEW_MODELLO_REALE"


class NonOsservabile(RuntimeError):
    """Provider spento o non raggiungibile: nessuna estrazione e' avvenuta."""


class BloccoTroppoGrande(ValueError):
    pass


def opzioni_minime(modello: str | None, sistema: str) -> list[str]:
    """Opzioni di `claude` che riducono il contesto caricato a quello del compito (verificate con `--help`):
    niente salvataggio della sessione, niente strumenti, MCP solo quelli passati (nessuno), niente comandi e
    skill, nessuna personalizzazione (`--safe-mode`: CLAUDE.md, hook, plugin), prompt di sistema SOLO quello
    del compito, modello esplicito se configurato."""
    o = ["-p", "--output-format", "json", "--no-session-persistence", "--tools", "", "--strict-mcp-config",
         "--disable-slash-commands", "--safe-mode", "--system-prompt", sistema]
    if modello:
        o += ["--model", modello]
    return o


def chiama_claude(exe: str, utente: str, sistema: str, modello: str | None = None, timeout: float = 300,
                  cartella: str | None = None) -> subprocess.CompletedProcess:
    """Una chiamata a `claude -p` a contesto minimo. La cartella di lavoro e' temporanea e fuori dal repo,
    cosi' CLAUDE.md e la memoria del progetto non si caricano. Il testo dell'utente va da stdin."""
    with tempfile.TemporaryDirectory(prefix="review-claude-") as tmp:
        return subprocess.run([exe, *opzioni_minime(modello, sistema)], input=utente, capture_output=True,
                              text=True, timeout=timeout, cwd=cartella or tmp)


def trova_claude() -> str | None:
    """`claude` quando `voice_channel.review.claude_bin` e' vuoto: PATH, poi l'estensione VS Code (la piu' recente).
    Cosi' la configurazione versionata non porta il percorso di una macchina."""
    trovato = shutil.which("claude")
    if trovato:
        return trovato
    import glob
    schema = os.path.expanduser("~/.vscode/extensions/anthropic.claude-code-*/resources/native-binary/claude")
    candidati = sorted(glob.glob(schema), reverse=True)
    return candidati[0] if candidati else None


def trasporto_claude(prompt: str, eseguibile: str | None = None, modello: str | None = None) -> str:
    """`eseguibile`: percorso di `claude` (voice_channel.review.claude_bin); vuoto = `trova_claude()` (PATH, poi estensione VS Code).
    `modello`: voice_channel.review.modello; vuoto = quello predefinito della CLI."""
    if os.environ.get(VARIABILE) != "1":
        raise NonOsservabile(f"modello reale spento: {VARIABILE}=1 non impostata")
    exe = eseguibile or trova_claude()
    if not exe or not os.access(exe, os.X_OK):
        raise NonOsservabile(f"`claude` non trovato ({exe or 'non e nel PATH'})")
    sistema, utente = ISTRUZIONI, prompt
    if prompt.startswith(ISTRUZIONI):          # il compito va nel prompt di sistema, il blocco da stdin
        utente = prompt[len(ISTRUZIONI):].lstrip()
    else:
        sistema = "Esegui il compito descritto nel messaggio dell'utente."
    r = chiama_claude(exe, utente, sistema, modello)
    if r.returncode != 0:
        raise NonOsservabile(f"`claude -p` fallito (non autenticato?): {r.stderr.strip()[:200]}")
    return r.stdout


def _record(busta: dict, durata: float) -> dict:
    uso = busta.get("usage") or {}
    return {"token_in": uso.get("input_tokens"), "token_out": uso.get("output_tokens"),
            "costo": busta.get("total_cost_usd"), "durata": round(durata, 3)}


class ModelloEstrattore:
    def __init__(self, trasporto: Callable[[str], str] | None = None, max_caratteri: int = MAX_CARATTERI,
                 orologio: Callable[[], float] | None = None, eseguibile: str | None = None,
                 modello: str | None = None):
        self.eseguibile, self.modello = eseguibile, modello
        self.trasporto = trasporto or (lambda prompt: trasporto_claude(prompt, eseguibile, modello))
        self.max_caratteri = max_caratteri
        self.orologio = orologio or time.monotonic
        self.costi: list[dict] = []

    def __call__(self, segmenti: list[dict], confermati: list[dict] | None = None) -> list[dict]:
        prompt = costruisci_prompt(segmenti, confermati)
        if len(prompt) > self.max_caratteri:
            raise BloccoTroppoGrande(f"blocco di {len(prompt)} caratteri oltre il limite {self.max_caratteri}")
        t0 = self.orologio()
        try:
            uscita = self.trasporto(prompt)
        except NonOsservabile:
            raise
        except Exception as ex:
            raise NonOsservabile(f"provider non raggiungibile: {ex}") from ex
        durata = self.orologio() - t0
        try:
            busta = json.loads(uscita)
        except ValueError as ex:
            raise NonOsservabile(f"uscita del provider non e' JSON: {ex}") from ex
        if not isinstance(busta, dict) or not isinstance(busta.get("result"), str):
            raise NonOsservabile("uscita del provider senza `result`")
        self.costi.append(_record(busta, durata))
        return analizza_risposta(busta["result"])


def somma_costi(costi: list[dict]) -> dict:
    def tot(k):
        v = [c[k] for c in costi if c.get(k) is not None]
        return sum(v) if v else None
    return {"blocchi": len(costi), "token_in": tot("token_in"), "token_out": tot("token_out"),
            "costo": tot("costo"), "durata": tot("durata")}


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[0] == "--costi":
        costi = leggi_costi(argv[1])
        print(json.dumps(somma_costi(costi), ensure_ascii=False))
        return 0
    print("uso: modello_estrattore --costi <file dei costi della sessione (.costi.jsonl)>", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
