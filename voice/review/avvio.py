"""Avvio della modalita' review: cartella della trascrizione e rifiuto di un percorso tracciato.

La trascrizione contiene parlato di riunione e resta solo sulla macchina dell'operatore: una
cartella dentro un repo git, se tracciata, finirebbe nella cronologia. Il percorso si rifiuta.
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path


class ReviewSpentaError(RuntimeError):
    """voice_channel.review.enabled e' false: la review e' un opt-in e non si avvia da spenta."""


class PercorsoTracciatoError(ValueError):
    """transcript_dir e' dentro un repo git e i suoi file sono (o possono essere) tracciati."""


def verifica_abilitata(config) -> None:
    """Rifiuta l'avvio se la review non e' accesa: il messaggio nomina la chiave da portare a true."""
    if not config.review.enabled:
        raise ReviewSpentaError(
            "la review vocale e' spenta: imposta voice_channel.review.enabled: true in "
            "factory.config.yaml per avviarla (il canale a turni non cambia)."
        )


def _git(args: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True)


def _contenitore_esistente(p: Path) -> Path:
    while not p.exists() and p != p.parent:
        p = p.parent
    return p


def _repo_root(p: Path) -> Path | None:
    r = _git(["rev-parse", "--show-toplevel"], _contenitore_esistente(p))
    if r.returncode != 0 or not r.stdout.strip():
        return None
    return Path(r.stdout.strip()).resolve()


def verifica_percorso(transcript_dir: str) -> Path:
    """Espande il percorso e lo rifiuta se sta dentro un repo git e non e' ignorato o ha file tracciati."""
    p = Path(os.path.expandvars(transcript_dir)).expanduser().resolve()
    root = _repo_root(p)
    if root is None:
        return p
    rel = p.relative_to(root).as_posix() if p != root else "."
    tracciati = _git(["ls-files", "--", rel], root).stdout.strip()
    ignorato = _git(["check-ignore", "-q", "--", rel], root).returncode == 0 if rel != "." else False
    if tracciati or not ignorato:
        raise PercorsoTracciatoError(
            f"transcript_dir {str(p)!r} e' dentro il repo {str(root)!r} e non e' ignorato da git: "
            "la trascrizione finirebbe tracciata. Scegli una cartella fuori dal repo."
        )
    return p


def prepara_cartella(transcript_dir: str) -> Path:
    """Verifica il percorso, crea la cartella con permessi 0700 e li impone anche se esisteva."""
    p = verifica_percorso(transcript_dir)
    p.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(p, 0o700)
    return p


def apri_sessione(transcript_dir: str, nome: str, annunciatore, *, confermato: bool = False,
                  esterni: bool = False, informativa: str | None = None, frase: str | None = None,
                  escludi_backup=None) -> Path:
    """Unica via per aprire una sessione dal lanciatore: ritorna il percorso della trascrizione.

    Ordine: percorso verificato (rifiutato se tracciato), consenso (l'avviso si pronuncia solo se
    il consenso c'e'), poi la cartella si crea (0700) e si esclude dai backup. Se una verifica
    fallisce solleva e nulla viene creato su disco.
    """
    from voice.review import cancella, consenso   # import tardivo: evita cicli e codice morto in avvio

    verifica_percorso(transcript_dir)
    consenso.avvia_con_consenso(annunciatore, confermato=confermato, esterni=esterni,
                                informativa=informativa, frase=frase)
    cartella = prepara_cartella(transcript_dir)
    (escludi_backup or cancella.escludi_dai_backup)(cartella)
    return cancella.trascrizione_di(nome, cartella)   # rifiuta un nome che esce dalla cartella


def main(argv=None) -> int:
    """`python3 -m voice.review.avvio`: exit 0 se la review e' accesa, 2 col messaggio se e' spenta."""
    import sys

    from voice.config import load_config
    try:
        verifica_abilitata(load_config())
    except ReviewSpentaError as e:
        print(str(e), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
