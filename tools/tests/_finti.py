"""Scanner e binari finti eseguibili anche su Windows (TSK-1168, issue #286). Condiviso dai test."""
import os
import shutil
import stat
import sys


def _scrivi(p, testo):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(testo, encoding="utf-8")


def scrivi_finto(exe, testo, windows=None):
    """Scrive lo scanner di prova `exe` e ne ritorna il percorso da eseguire (TSK-1168, #286).

    POSIX: script con shebang e bit di esecuzione, come prima. Windows non esegue gli shebang
    (WinError 193 / esito NON_VERIFICABILE): li' si scrive lo script come `<exe>.py` e un
    wrapper `<exe>.cmd` che lo lancia con `sys.executable`. Nessun cambio al codice di
    produzione: riceve sempre un percorso eseguibile unico, e il `.cmd` e' un eseguibile per
    CreateProcess; il sha256 pinnato e' quello del wrapper. `windows` forza il ramo (per i test)."""
    if windows is None:
        windows = os.name == "nt"
    if not windows:
        _scrivi(exe, testo)
        exe.chmod(exe.stat().st_mode | stat.S_IEXEC)
        return exe
    script = exe.with_name(exe.name + ".py")
    _scrivi(script, testo)
    wrapper = exe.with_name(exe.name + ".cmd")
    _scrivi(wrapper, '@"%s" "%s" %%*\r\n' % (sys.executable, script))
    return wrapper


def _rimuovi(path):
    """rmtree che toglie anche i file di sola lettura (oggetti git su Windows)."""
    def _ro(func, p, _exc):
        os.chmod(p, stat.S_IWRITE)
        func(p)
    shutil.rmtree(str(path), onerror=_ro)


def da_template(cache, chiave, tmp_path_factory, costruisci):
    """Ambiente di prova costruito UNA volta per `chiave` e ripristinato identico a ogni chiamata.

    `costruisci(cartella)` crea l'ambiente (repo git, scanner finti, config, pin) dentro `cartella` e
    ritorna un dict con i percorsi, tutti sotto `cartella`. La prima volta l'ambiente viene copiato in
    una copia intatta; ogni chiamata ricrea `cartella` da quella copia, allo stesso percorso: i pin e le
    config che contengono percorsi assoluti restano validi e ogni test parte da uno stato pulito, come
    se l'ambiente fosse stato ricostruito (stesso contenuto, stessi bit di esecuzione, stessi symlink)."""
    voce = cache.get(chiave)
    if voce is None:
        base = tmp_path_factory.mktemp("tpl")
        live = base / "live"
        meta = costruisci(live)
        shutil.copytree(str(live), str(base / "intatta"), symlinks=True)
        voce = cache[chiave] = (live, base / "intatta", meta)
    live, intatta, meta = voce
    if live.exists():
        _rimuovi(live)
    shutil.copytree(str(intatta), str(live), symlinks=True)
    return dict(meta)


def copia_template(cache, chiave, tmp_path_factory, costruisci, destinazione):
    """Come `da_template`, per gli ambienti senza percorsi assoluti al loro interno (solo repo git e file):
    `costruisci(cartella)` gira una volta; ogni chiamata ne copia il risultato in `destinazione`."""
    origine = cache.get(chiave)
    if origine is None:
        origine = cache[chiave] = tmp_path_factory.mktemp("tpl") / "origine"
        costruisci(origine)
    shutil.copytree(str(origine), str(destinazione), symlinks=True, dirs_exist_ok=True)
    return destinazione
