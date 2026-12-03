---
title: F4 — piano di valutazione con persone e anteriorità del segno
fase: F4
protocollo: .claude/skills/logo-creation-protocol.md §F4, §Gate G4
brief: design/logo/brief.md v1.3
metodi: wiki/concepts/logo-valutazione-e-test.md §1-§2; wiki/concepts/logo-tutela-marchio-licenze.md §1
candidato: B V3 «Spina», master in design/logo/master/B-d1-04/rifinito/
controllo: logo attuale, docs/brand-assets/soli-icons/ (versioni mono)
created: 2026-12-03
stato: pronto, nessuna sessione fatta
---

# F4 — piano

Unico candidato: **B V3 «Spina»** (decisione G3 → F4 in `design/logo/decisions.md`). Controllo: **logo
attuale**, nelle versioni mono. Il lockup si testa nelle **due** forme: segno 2× + wordmark (`lockup.svg`) e
wordmark solo (`wordmark.svg`), così a G4 si decide anche B-M2.

Con 5 persone i risultati sono **un'indicazione, non una statistica** (protocollo §F4, GAP-024).

## 1. Che cosa c'è in questa cartella

| File | A che cosa serve |
|---|---|
| `piano.md` | questo piano: ordine, durate, soglie, chi fa che cosa |
| `kit-sessione.html` | guida la sessione con **una** persona: P4, P1, P3, P5, P6, lettura a 16/20 px, nome. Salva in locale e produce il Markdown |
| `richiamo.html` | P2: richiamo a memoria a 24 ore e a 7 giorni |
| `p7-esposizione/` | P7: favicon, icone, avatar, sfondo, `prova-tab.html`, `istruzioni.md`, `p7-diario.md` |
| `anteriorita-segno.md` | guida e log della ricerca di anteriorità per immagine (obbligatoria prima di G4) |
| `anteriorita-img/` | PNG del monogramma, del wordmark e del lockup da caricare nelle banche dati |
| `risultati.md` | modello dei risultati, con le soglie accanto a ogni test |
| `p8-rubrica.md` | modello della rubrica a 8 criteri, **solo per il revisore separato** |
| `stimoli/` | gli SVG usati dal kit (varianti P3, distrattori, copie dei master e del controllo) |
| `disegni/` | foto dei disegni: `<SIGLA>-p1.jpg`, `<SIGLA>-p2-24h.jpg`, `<SIGLA>-p2-7g.jpg` |
| `_build_stimoli.py`, `_build_p7.sh` | rigenerano stimoli e raster dai master (non modificano i master) |

## 2. Chi fa che cosa

**L'autore fa:**

1. Prima della prima sessione, conferma le soglie proposte di P3, P4 e P7 (§5, marcate [I]) con una riga in
   `design/logo/decisions.md`. Dopo aver visto i dati le soglie **non** si cambiano.
2. Recluta **almeno 5 persone nuove**, con **almeno 2 non tecniche e almeno 1 tecnica** (brief §B.2: profili
   misti). «Nuove» vuol dire: non hanno mai visto B, le bozze o i fogli di prova (nemmeno la persona del pre-test
   G3) e non hanno lavorato al progetto.
3. Conduce le sessioni con `kit-sessione.html` (una persona alla volta, circa 40 minuti) e i richiami con
   `richiamo.html` (circa 5 minuti ciascuno).
4. Fotografa i disegni e li salva in `disegni/`.
5. Fa P7 per 7 giorni (`p7-esposizione/istruzioni.md`) e compila `p7-esposizione/p7-diario.md`.
6. Fa la ricerca di anteriorità (`anteriorita-segno.md`) e compila il log.
7. Incolla i risultati in `risultati.md` e calcola i conteggi delle sintesi.
8. Passa tutto al revisore separato per P8 e per G4.

**L'autore non fa:**

- non spiega il segno, il brief o il significato prima della fine della sessione;
- non dice quale logo è nuovo e quale è in uso, né che il segno è suo (se la persona lo sa già, annotalo);
- non chiede «ti piace?» e non commenta le risposte;
- non mostra nessuno stimolo fuori dall'ordine del kit e non ripete l'esposizione di 5 secondi;
- non corregge il segno durante F4: se B cambia, le sessioni già fatte non valgono più per la nuova forma;
- non compila P8 (la rubrica la compila il revisore separato, protocollo §F4 e brief §A);
- non cambia le soglie dopo aver visto i dati;
- non usa sé stesso come partecipante per P1-P6 (è sovraesposto: wiki §2.1);
- non usa l'avatar con B dove i partecipanti lo vedrebbero prima del loro richiamo a 7 giorni (§4).

## 3. La sessione con una persona (ordine e durate)

Il kit segue questo ordine. L'ordine conta: **P4 e P1 vengono prima di tutti gli altri stimoli**, perché
misurano la prima impressione e il ricordo di una sola esposizione.

| # | Passo | Che cosa | Minuti |
|---|---|---|---|
| 0 | Inizio | sigla, profilo, «ha già visto il segno?». Se sì, la persona non si testa | 2 |
| 1 | Esposizione unica | il **lockup B** (segno 2× + wordmark), schermo bianco, **5 secondi, una volta** | 1 |
| 2 | P4 | memory dump libero, poi scala 1-7 su sei aggettivi (ordine casuale): solido, preciso, personale, curioso, freddo, di moda | 4 |
| 3 | Pausa | 10 minuti dall'esposizione, **senza nessun logo**: si fissano gli appuntamenti P2 e si parla d'altro | 10 |
| 4 | P1 | la persona disegna su carta e descrive a parole; il punteggio si compila dopo | 4 |
| 5 | P3a | falso riconoscimento: 6 segni uno alla volta (il vero + 5 distrattori mai visti), «visto oggi? sì/no + certezza» | 3 |
| 6 | P3b | scelta forzata fra 7 segni: il vero + 6 varianti a un tratto, ordine casuale | 2 |
| 7 | P5 | logo attuale, lockup B, wordmark B: neri, stessa altezza, ordine casuale; 7 domande mirate | 5 |
| 8 | P6 | per ogni segno, due cartelli con due frasi (solida / morbida): quale abbinamento funziona | 3 |
| 9 | Lettura | «che cosa c'è scritto?» a 16 e 20 px (M4 «5oli», «SOLi», C8 sole) + il nome «Soli» (C13) | 3 |
| 10 | Fine | debriefing, note, «Copia risultati (Markdown)» | 3 |
| | | **Totale per persona** | **circa 40** |

Più **P2**: due richiami di circa 5 minuti (24 h e 7 giorni), con `richiamo.html`.

### Scelte di metodo (e perché)

- **Una sola esposizione per P4 e P1.** Il protocollo vuole per P1 «mostra una volta per 5 s». Una seconda
  esposizione del segno (per P1 separato da P4) raddoppierebbe la visione. Lo stimolo è il lockup 2×: contiene
  il segno e la scritta, che è la forma primaria finché il riconoscimento è basso (protocollo §F5.5).
- **P5 e P6 non si fanno durante i 10 minuti di P1.** Mostrano di nuovo B, e il ricordo a 10 minuti non sarebbe
  più quello di una sola esposizione. La pausa resta vuota di loghi; P5 e P6 vengono dopo P1.
- **Il memory dump di P4 ripassa il ricordo** prima di P1: è un limite noto e uguale per tutte le persone.
- **P3a prima di P3b.** Le varianti di P3b assomigliano al segno vero; viste prima, alzerebbero i «sì» ai
  distrattori di P3a.
- **P5 parte con un vantaggio per B:** a quel punto la persona ha già visto B più volte e il logo attuale mai
  (effetto di esposizione). Un «P5 non perso» è quindi una prova debole; un «P5 perso» è una prova forte.
- **La lettura a 16/20 px viene per ultima** e la persona conosce già il nome: misura la confusione a piccole
  dimensioni, non la prima lettura. Per una prima lettura vera, mostra solo quel passo a 2-3 persone che non fanno
  il resto (facoltativo, annotalo come tale).
- **Ordini casuali** (aggettivi di P4, segni di P3a e P3b, posizioni di P5, ordine e lati di P6): il kit li
  estrae per ogni persona e li scrive nei risultati.
- **Stimoli solo neri su bianco.** Il logo attuale è nella versione mono (tracciato potrace originale, solo
  ritagliato). Il colore arriva in F5.

### Gli stimoli di P3

Varianti per la scelta forzata (P3b), ognuna cambia **un solo tratto** del segno vero
(`stimoli/p3-*.svg`, generate da `_build_stimoli.py`):

| Variante | Tratto cambiato |
|---|---|
| v1 punto quadrato | il punto è un quadrato della stessa area |
| v2 punto spostato | il punto è spostato a destra di 2 u, sopra il terminale |
| v3 punto piccolo | diametro del punto 0,68× |
| v4 spina sottile | spina di circa 92 unità invece di 135: più leggera delle pance, come in una grottesca |
| v5 terminali obliqui | terminali tagliati perpendicolari al tratto invece che in verticale |
| v6 S Helvetica + punto | la S di Helvetica Bold alla stessa altezza, con lo stesso punto (B-M1 di G3) |

La variante «bocca chiusa / terminali chiusi» è stata provata e scartata: prolungare i terminali per estrapolazione
deformava la curva, e una variante visibilmente difettosa si riconosce come falsa per un motivo sbagliato. La
chiusura dei terminali è comunque presente nella v6 (Helvetica ha terminali chiusi e orizzontali), insieme ad altri
tratti.

Distrattori per il falso riconoscimento (P3a), mai mostrati prima, adattati da quelli di `tests/g3/`:
d1 S DM Sans Black + punto (la S puntata generica: il distrattore più vicino), d2 S Futura Bold, d3 S Georgia Bold,
d4 «$» (Arial Bold), d5 S Inter dentro un anello (il cliché «lettera nel cerchio»). I font servono solo a questi
stimoli di test.

## 4. P2 e P7 nel calendario

```
giorno 0     sessioni (una o più persone al giorno)            P7 inizia: favicon, tab, sfondo (privati)
giorno 1     richiami P2 a 24 h (± 2 h)
giorno 7     richiami P2 a 7 giorni (± 1 giorno)               P7: almeno 7 giorni compiuti
dopo l'ultimo richiamo a 7 giorni                              P7: avatar pubblico (GitHub, chat), se vuoi
poi          anteriorità chiusa, risultati.md completo → P8 (revisore) → G4
```

- **P2 si contamina facilmente.** Se una persona vede l'avatar dell'autore con B fra la sessione e il richiamo,
  il richiamo non misura più la memoria di una sessione. Per questo l'avatar pubblico va dopo i richiami, oppure su
  account che i partecipanti non vedono. `richiamo.html` chiede sempre «hai rivisto il segno?».
- **P7 lo fa l'autore** su di sé (è un test di abituazione: «non decidere sul primo impatto»). Non sostituisce P1-P6.

## 5. Soglie di superamento

Le soglie del protocollo valgono così come sono. Dove il protocollo non dà un numero, la soglia qui è una
**proposta [I]**, da confermare in `decisions.md` prima della prima sessione.

| Test | Passa se | Origine | Bloccante a G4 |
|---|---|---|---|
| P1 | l'idea centrale («una S con un punto sopra»: caratteristiche f1+f2+f3) compare in **≥ 4/5** persone (con N persone: ≥ 80%) | protocollo | **sì** |
| P2 | l'idea centrale compare nella **maggioranza** dei disegni, a 24 h e a 7 giorni (separatamente) | protocollo | no (indicativo) |
| P3 | (a) scelta forzata corretta in **≥ 4/5** persone; (b) «sì» ai distrattori **≤ 20%** delle prove (con 5 persone: ≤ 5 su 25); (c) d1 (S puntata generica) riconosciuto da **≤ 1/5** | protocollo («falso riconoscimento basso») + numeri [I] | **sì** |
| P4 | media di solido e preciso **≥ 5/7**; media di freddo e di moda **≤ 3/7**; personale e curioso si riportano | [I] | no (indicativo) |
| P5 | una forma vince se scelta da **> 70%** sulla domanda principale. **B non perde** se il logo attuale è scelto da **≤ 70%** (con 5 persone: al massimo 3) | protocollo + brief §F | **sì** («non perso») |
| P6 | per ciascuna delle due forme di B l'abbinamento con la frase solida è scelto da **> 50%** | protocollo | no (indicativo) |
| P7 | ≥ 7 giorni d'uso reale; **nessuna regressione**: nessun calo ≥ 2 punti su solido o preciso fra il giorno 1 e il giorno 7, nessun aumento ≥ 2 su freddo o di moda, nessun difetto nuovo annotato in ≥ 3 giorni | protocollo + definizione [I] | **sì** |
| P8 | nessun criterio ≤ 2; media ≥ 3,5 | protocollo | **sì** |
| Anteriorità | nessuna somiglianza media o alta con un marchio anteriore nelle classi 9 e 42 | protocollo | **sì** |
| Lettura 16/20 px | si riporta quante persone leggono «5oli», «SOLi», «$», sole o figura | G3 §7 | no: se ≥ 2/5 leggono «5» o «Z» a 16 px, va riaperta la small 16 (B-m3) |

**Da portare a G4 anche se non bloccante:** la scelta fra lockup 2× e wordmark solo (B-M2), con P5 (domanda
principale e «personale»), P6 e P1 (quante persone ricordano la scritta).

## 6. Come si registrano i risultati

1. A fine sessione, nel kit: «Copia risultati (Markdown)». Il testo ha una riga per ogni tabella di
   `risultati.md` (§0, P4, P1, P3a, P3b, P5, P6, Lettura, C13, piano P2) e un blocco «Dettaglio».
   Incolla ogni riga nella tabella con lo stesso nome, e il blocco in fondo al file.
2. Il kit salva la sessione in corso nel browser (localStorage) e tiene un archivio di quelle copiate
   («Mostra archivio»). Se il browser blocca lo storage, il kit funziona lo stesso ma non ricorda nulla a pagina
   ricaricata: copia i risultati prima di chiudere.
3. Il punteggio P1 si compila dopo, tornando al passo P1 del kit, prima di copiare.
4. P2: `richiamo.html` produce una riga per la tabella §P2.
5. P7: `p7-esposizione/p7-diario.md`, poi la sintesi in §P7 di `risultati.md`.
6. Anteriorità: il log è in `anteriorita-segno.md`; in `risultati.md` va solo l'esito.
7. Le sintesi (conteggi, medie, «passa / non passa») si calcolano a mano quando tutte le persone hanno finito.
8. L'esito di F4 e la decisione G4 vanno in `design/logo/decisions.md` (protocollo: «una direzione scelta, con la
   motivazione»).

## 7. Prima della prima sessione (lista di controllo)

- [ ] Soglie [I] confermate in `decisions.md`.
- [ ] Aperto `kit-sessione.html#selftest` una volta: il titolo della scheda deve diventare «SELFTEST OK»
      (la prova non tocca la sessione salvata).
- [ ] Una sessione di prova con una persona che **non** conterà nei risultati (o con te stesso), per prendere
      la mano con i tempi.
- [ ] Carta bianca, pennarello nero, telefono per le foto.
- [ ] Browser a zoom 100%, a tutto schermo; se possibile uno schermo 1× per la lettura a 16 px.
- [ ] `p7-esposizione/` installato (giorno 0).
