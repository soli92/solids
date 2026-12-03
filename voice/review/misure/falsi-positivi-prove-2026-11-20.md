# Falsi positivi della navigazione sulle frasi delle prove del 20/11

Corpus: `voice/tests/fixtures/prove_2026_11_20_frasi.json`, 9 frasi con fonte (`file:riga`), ricostruite dalle
citazioni del verbale `deliverables/plancia-redesign/08-sessione-revisione.md`. Non esistono trascrizioni
conservate. Il corpus e' **parziale**: i comandi di navigazione detti nelle prove (4 su 4 della terza, 1 su 5
della quarta) non sono citati nel verbale e non sono recuperabili. Nessuna delle 9 frasi chiede un'azione
sulla pagina, quindi ogni azione eseguita e' un falso positivo.

| Misura | Esito | Come |
|---|---|---|
| modello finto (che non trova azioni, o dice «manca») | **0 / 9** | `voice/tests/test_review_falsi_positivi_prove.py` |
| modello finto eccessivo (sceglie sempre un'azione) | 9 / 9 (la misura vede il difetto) | stesso file |
| modello reale (`sonnet`, `claude` 2.1.332, 2026-12-02) | **0 / 9** — tutte «nessuna richiesta nella frase», 3,1-5,1 s per chiamata | comando sotto, elenco statico delle 6 voci della barra (non letto dal browser) |

## Misura reale (da fare nel checkout principale, con la chiamata reale attiva)

Stima: 9 chiamate a `claude -p` (modello `sonnet`), circa 6 000 token in ingresso e 0,026 USD ciascuna
(TSK-1223), cioe' circa 54 000 token e 0,24 USD in tutto. Elenco = azioni della plancia iniziale.

```
REVIEW_NAV_CLAUDE_REALE=1 python3 - <<'EOF'
import json
from voice.review.agente_nav import scegli_con_claude
elenco = {"azioni": [{"id": f"az-{i}", "ruolo": "link", "nome": n} for i, n in enumerate(
    ["Panoramica", "Grafo della wiki", "Flusso degli agenti", "Reparti", "Stato dei dati", "Impostazioni"], 1)]}
corpus = json.load(open("voice/tests/fixtures/prove_2026_11_20_frasi.json"))["segmenti"]
fp = [s["id"] for s in corpus if scegli_con_claude(s["frase"], elenco).id is not None]
print("falsi positivi:", len(fp), "/", len(corpus), fp)
EOF
```

Per la plancia vera (elenco letto dal browser) servono `node_modules/` con Playwright e
`python3 -m visual --force`, come in `navigazione-2026-11-26.md`.
