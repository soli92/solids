# Oracoli della plancia (V1-V14, G6, C9)

Oracoli di accettazione della plancia a compartimenti, parametrizzati sull'URL e su una mappa dei selettori.

```bash
# prototipo e baseline: servire .../03-prototipo e puntare a genui-v2/
node tools/a11y/oracoli/esegui-tutti.js --bersaglio=prototipo --url=http://127.0.0.1:18840/genui-v2/
node tools/a11y/oracoli/esegui-tutti.js --bersaglio=baseline  --url=http://127.0.0.1:18840/genui-v2/
# plancia servita da visual/ (radice sintetica)
node tools/a11y/oracoli/esegui-tutti.js --bersaglio=build --url=http://127.0.0.1:18842/
```

Ogni oracolo si lancia anche da solo (`node tools/a11y/oracoli/v1.js --bersaglio=... --url=...`) e scrive
`esiti/<bersaglio>/<oracolo>.json` con una riga per cella: `id`, `esito`, `valori`, `soglia`.

Esiti: `pass`, `fail`, `informativo`, `non_applicabile`. Quest'ultimo vuol dire che i selettori che servono
all'oracolo non ci sono nella pagina (sono elencati): **non e' un passaggio**.

I selettori stanno tutti in `bersagli.js`; per adattare gli oracoli a un'altra pagina si cambia quel file,
non gli oracoli. Il bersaglio `baseline` e' la versione del prototipo precedente alle correzioni: ogni oracolo
deve vedere li' il difetto che dichiara.

## V6 sulla build: prova per mutazione del verificatore

`v6.js` strumenta il prototipo (`var VLAB=`) e sulla build risulta `non_applicabile`. Sulla build lo
sostituisce `v6-build.mjs`, che usa il modulo servito (`/vista/verificatore.js`), muta la pagina su
ogni bersaglio (M1-M12, le tre non coperte, vocabolario), ripristina e richiama `verifica()`:

```bash
# quattro stati sintetici del Resoconto sulle porte 8816-8819 (in un altro terminale)
python3 tests/visual/_servi_stati.py 8816 8817 8818 8819      # stampa {stato: url}
node tools/a11y/oracoli/v6-build.mjs --celle='{"riposo":"http://127.0.0.1:8816/","wave":"http://127.0.0.1:8817/","worst":"http://127.0.0.1:8818/","guasta":"http://127.0.0.1:8819/"}'
# su un solo server: --url=http://127.0.0.1:8816/ ; un verificatore alternativo: --verificatore=<file>
```

Uscita 0 se base 8/8 `pass`, modifica neutra senza fallimenti, 12/12 rilevate, le tre non coperte e il
vocabolario rilevati; 1 altrimenti. Una mutazione senza bersaglio e' `non applicabile`, non rilevata.
X7 e X8 (valore e fonte con l'età nascosti) sono richieste. Le sonde P3-P6 (occultamenti oltre l'elenco) sono riportate, non giudicate. Il test pytest che lo lancia,
anche su un verificatore sabotato, e' `tests/visual/test_verificatore_mutazioni.py`.

## Prova per mutazione e stato dei dati sulla build (TSK-1175)

```bash
python3 tests/visual/_servi_stati.py 8866 8867 8868 8869      # riposo, wave, worst, guasta
# verde sulla build, poi rosso con la mutazione del difetto che l'oracolo sorveglia
node tools/a11y/oracoli/v2v3.js --bersaglio=build --url=http://127.0.0.1:8868/ --stato=worst
node tools/a11y/oracoli/v2v3.js --bersaglio=build --url=http://127.0.0.1:8868/ --stato=worst-muta --muta=v2-canale-perde-fuoco
```

- `--muta=<nome>` inietta `mutazioni/<nome>.css` o `mutazioni/<nome>.js` in ogni pagina aperta, dopo l'attesa;
  un nome sconosciuto e' un errore. Ogni file dice quale oracolo deve diventare rosso.
- `--stato=<etichetta>` da' il nome al file di uscita; sulla build la sua prima parola (o `--stato-dati=`) e' lo
  stato dei dati per gli oracoli che decidono per stato (G6): l'URL della build non lo porta.
- `--solo=` restringe `v7v8v11g6.js` (v7,v8,v11,g6) e `regress.js` (tabindex,annunci,cassetto,raggruppa).
- `ac9.js` (TSK-1128): axe con tutte le regole su VP6 x 5 compartimenti e a cassetto aperto al tocco
  (`--solo=matrice|cassetto`); mutazioni `ac9-voce-senza-nome` e `ac9-voce-contrasto`.
- `ril-*` (TSK-1222): mutazioni del pannello «Rilievi candidati». Non le usa un oracolo JS ma
  `tests/visual/test_rilievi.py`, che le inietta dopo l'attesa come `--muta=`: `ril-bersaglio-40`
  (RIL-bersagli), `ril-citazione-nascosta` (RIL-citazione), `ril-vuoto-nessun-rilievo` (RIL-vuoto).
  Si lanciano con `FACTORY_STRICT_VISUAL=1 python3 -m pytest tests/visual/test_rilievi.py`: senza strict i
  test si saltano e la copertura non e' verificata.
