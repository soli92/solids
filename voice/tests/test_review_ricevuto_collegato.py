"""Il «ricevuto» parte appena la frase e' presa in carico, prima dell'esito, in entrambi i percorsi.

Percorso navigatore: `conRiscontro` (riscontro.cjs) scrive il sottotitolo e solo dopo esegue il passo che
produce l'esito; qui con una pagina finta, senza browser. Percorso sessione: lo stato porta `ricevuto_t`
scritto PRIMA della trascrizione. Il «ricevuto» della sessione non e' vocale: nessun tipo nuovo ammesso.
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from voice.review import parlato
from voice.review.sessione import Sessione

ROOT = Path(__file__).resolve().parents[2]
NODE = shutil.which("node")

PROVA_NODE = r"""
const { conRiscontro } = require('./voice/review/riscontro.cjs');
const eventi = [];
const page = { evaluate: async (fn, arg) => { eventi.push('sottotitolo:' + arg[1]); } };
conRiscontro(page, 'S001', async () => { eventi.push('esito'); return 'x'; })
  .then((r) => console.log(JSON.stringify({ eventi, ordine: r.ordine, esito: r.esito })));
"""


@pytest.mark.skipif(NODE is None, reason="[node-assente] serve node")
def test_navigatore_ricevuto_prima_dell_esito():
    p = subprocess.run([NODE, "-e", PROVA_NODE], cwd=ROOT, capture_output=True, text=True, timeout=30)
    assert p.returncode == 0, p.stderr
    r = json.loads(p.stdout.strip().splitlines()[-1])
    assert r["eventi"] == ["sottotitolo:ricevuto", "esito"]
    assert r["ordine"] == ["ricevuto", "esito"] and r["esito"] == "x"


def test_navigatore_chiama_il_riscontro_prima_dell_agente():
    src = (ROOT / "voice/review/naviga_prototipo.cjs").read_text()
    riga = next(l for l in src.splitlines() if "conRiscontro(page" in l)
    assert riga.index("conRiscontro(") < riga.index("navigaConAgente(")
    assert "require('./riscontro.cjs')" in src


class _Tts:
    def parla(self, frase):  # pragma: no cover - non deve servire
        pass


def test_sessione_scrive_ricevuto_prima_di_trascrivere(tmp_path):
    out = str(tmp_path / "s.jsonl")
    ordine: list[str] = []
    sess: Sessione

    def trascrittore(seg):
        stato = json.loads(Path(sess.stato_path).read_text())
        ordine.append("ricevuto" if "ricevuto_t" in stato else "assente")
        ordine.append("trascrizione")
        return []

    sess = Sessione(out, iter(()), trascrittore, lambda c: [], _Tts(), asincrono=False)
    sess._segmento(np.zeros(1600, dtype=np.float32), 0.0, 0.1)
    assert ordine == ["ricevuto", "trascrizione"]
    assert "ricevuto_t" in json.loads(Path(sess.stato_path).read_text())


def test_nessun_tipo_nuovo_nell_allowlist():
    assert "ricevuto" not in parlato.AMMESSI
