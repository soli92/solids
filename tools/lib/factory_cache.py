#!/usr/bin/env python3
"""
factory_cache.py — cache persistenti degli strumenti della factory.

Posizione: `<git common dir>/factory-cache/<nome>/`, condivisa da tutti i worktree dello stesso
clone; fuori da git, `<radice>/.factory-cache/<nome>/`. Una cache non e' mai autorevole: si puo'
cancellare in ogni momento e nessuno strumento deve dipenderne.

Formato: solo JSON, scritto in modo atomico (file temporaneo nella stessa cartella, poi
`os.replace`). Niente pickle. Il nome del file di una voce e' lo sha256 della chiave serializzata in
forma canonica; dentro il file c'e' anche la chiave, ricontrollata alla lettura. La chiave e' un dict
JSON-serializzabile e deve contenere la versione dello schema della cache del chiamante.

Tetto: 50 MB per cache. Superato, si tolgono le voci con mtime piu' vecchio finche' si scende sotto
l'80 %. A ogni lettura riuscita l'mtime della voce viene aggiornato.

Fail-open: voce corrotta o con chiave diversa -> None (e sovrascrittura alla prossima scrittura);
errore di scrittura -> un solo avviso su stderr e si prosegue. Un guasto della cache non cambia mai
esito ne' exit code del chiamante. Con `FACTORY_CACHE=off` non si legge ne' si scrive nulla.

USO:
  python3 tools/lib/factory_cache.py svuota [<nome>]
  python3 tools/lib/factory_cache.py stato
DIPENDENZE: solo stdlib (Python >= 3.9) e, se disponibile, git.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
DIR_GIT = "factory-cache"
DIR_FALLBACK = ".factory-cache"
TETTO_BYTE = 50 * 1024 * 1024
SOGLIA_RIDUZIONE = 0.8

_avvisato = False


def disattivata():
    return os.environ.get("FACTORY_CACHE", "").strip().lower() == "off"


def _avvisa(msg):
    """Un solo avviso per processo: la cache rotta non deve inondare l'output."""
    global _avvisato
    if not _avvisato:
        _avvisato = True
        print(f"factory_cache: {msg} (cache ignorata)", file=sys.stderr)


_BASI = {}
_BASI_LOCK = threading.Lock()


def _base(root=None):
    """Cartella che contiene le cache: sulla git common dir, ripiego `<radice>/.factory-cache`.

    Il risultato e' memoizzato per radice assoluta: la git common dir non cambia nel processo e un
    `git rev-parse` per ogni voce letta costava, con migliaia di voci, piu' del lavoro risparmiato."""
    root = Path(root) if root else ROOT
    chiave = str(root.resolve())
    with _BASI_LOCK:
        if chiave not in _BASI:
            _BASI[chiave] = _risolvi_base(root)
        return _BASI[chiave]


def _risolvi_base(root):
    try:
        out = subprocess.run(["git", "-C", str(root), "rev-parse", "--git-common-dir"],
                             capture_output=True, text=True, timeout=5)
        raw = out.stdout.strip()
        if out.returncode == 0 and raw:
            common = Path(raw)
            if not common.is_absolute():
                common = root / common
            return common.resolve() / DIR_GIT
    except (OSError, subprocess.SubprocessError):
        pass
    return root / DIR_FALLBACK


def percorso(nome, root=None):
    """Cartella della cache `nome` (non la crea)."""
    return _base(root) / nome


def _chiave_canonica(chiave):
    return json.dumps(chiave, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def _file_voce(nome, chiave, root=None):
    h = hashlib.sha256(_chiave_canonica(chiave).encode("utf-8")).hexdigest()
    return percorso(nome, root) / (h + ".json")


def leggi(nome, chiave, root=None):
    """Valore salvato per `chiave`, oppure None (assente, corrotto, chiave diversa, cache spenta)."""
    if disattivata():
        return None
    try:
        f = _file_voce(nome, chiave, root)
        with open(f, "r", encoding="utf-8") as fh:
            voce = json.load(fh)
        if not isinstance(voce, dict) or voce.get("chiave") != json.loads(_chiave_canonica(chiave)):
            return None
        valore = voce["valore"]
        try:
            os.utime(f, None)
        except OSError:
            pass
        return valore
    except (OSError, ValueError, KeyError, TypeError):
        return None


def scrivi(nome, chiave, valore, root=None):
    """Salva `valore` per `chiave`. True se scritto; mai solleva."""
    if disattivata():
        return False
    tmp = None
    try:
        f = _file_voce(nome, chiave, root)
        f.parent.mkdir(parents=True, exist_ok=True)
        dati = json.dumps({"chiave": json.loads(_chiave_canonica(chiave)), "valore": valore},
                          ensure_ascii=False)
        fd, tmp = tempfile.mkstemp(dir=str(f.parent), prefix=".tmp-", suffix=".json")
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(dati)
        os.replace(tmp, f)
        tmp = None
        _applica_tetto(f.parent, protetto=f)
        return True
    except Exception as exc:  # fail-open: qualunque guasto della cache e' solo un avviso
        _avvisa(f"scrittura non riuscita in '{nome}': {exc}")
        return False
    finally:
        if tmp:
            try:
                os.unlink(tmp)
            except OSError:
                pass


def _voci(cartella):
    out = []
    try:
        for e in os.scandir(cartella):
            if e.is_file() and e.name.endswith(".json") and not e.name.startswith(".tmp-"):
                st = e.stat()
                out.append((st.st_mtime_ns, st.st_size, e.path))
    except OSError:
        pass
    return out


def _applica_tetto(cartella, protetto=None, tetto=None):
    """Sopra il tetto, elimina le voci piu' vecchie finche' si scende sotto l'80 %."""
    tetto = TETTO_BYTE if tetto is None else tetto
    voci = _voci(cartella)
    totale = sum(v[1] for v in voci)
    if totale <= tetto:
        return
    obiettivo = tetto * SOGLIA_RIDUZIONE
    for _, size, path in sorted(voci):
        if totale < obiettivo:
            break
        if protetto is not None and Path(path) == Path(protetto):
            continue
        try:
            os.unlink(path)
            totale -= size
        except OSError:
            pass


def svuota(nome=None, root=None):
    """Elimina la cache `nome`, o tutte se None. Restituisce il numero di voci eliminate."""
    base = _base(root)
    bersagli = [base / nome] if nome else ([base] if base.exists() else [])
    n = 0
    for b in bersagli:
        n += len(_voci(b)) if nome else sum(len(_voci(d)) for d in b.iterdir() if d.is_dir())
        shutil.rmtree(b, ignore_errors=True)
    return n


def stato(root=None):
    """{nome: {"voci": n, "byte": b}} per ogni cache esistente."""
    base = _base(root)
    out = {}
    try:
        for d in sorted(base.iterdir()):
            if d.is_dir():
                voci = _voci(d)
                out[d.name] = {"voci": len(voci), "byte": sum(v[1] for v in voci)}
    except OSError:
        pass
    return out


def main(argv=None):
    a = list(sys.argv[1:] if argv is None else argv)
    if a[:1] == ["svuota"] and len(a) <= 2:
        n = svuota(a[1] if len(a) == 2 else None)
        print(f"svuotate {n} voci")
        return 0
    if a == ["stato"]:
        print(f"cache: {_base()}")
        s = stato()
        for nome, v in s.items():
            print(f"  {nome}: {v['voci']} voci, {v['byte']} byte")
        if not s:
            print("  (vuota)")
        return 0
    print("uso: factory_cache.py svuota [<nome>] | stato", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
