---
title: Ricerca di anteriorità del nome «soli» — piano e log
fase: F1, attività 1
protocollo: .claude/skills/logo-creation-protocol.md §F1
riferimenti: wiki/concepts/logo-tutela-marchio-licenze.md §1-2, §8; GAP-018
stato: da eseguire (manuale)
created: 2026-12-03
---

# Ricerca di anteriorità del nome «soli»

> **Non è consulenza legale.** Questa ricerca **non vincola l'ufficio** che esamina un'eventuale domanda e
> non sostituisce quella di un professionista (`wiki/concepts/logo-tutela-marchio-licenze.md` §1). Serve a
> decidere se si può proseguire con il nome o se serve un consulente prima di disegnare.

Le interfacce dei registri non si possono interrogare in modo automatico (applicazioni JS, CAPTCHA): la
ricerca va fatta **a mano** dall'autore, registrando ogni query nel log in fondo.

## 1. Ambito

| Parametro | Valore |
|---|---|
| Segno | denominativo «soli» (in questa fase solo il nome; il segno figurativo si cerca in F4) |
| Classi di Nizza (13ª ed., dal 1/1/2026) | **9** (software), **42** (progettazione e sviluppo software, SaaS, servizi di arte grafica). Facoltative, se pertinenti alle attività future: 35, 41 |
| Territori | Italia, UE, registrazioni internazionali (Madrid) che designano IT o UE |
| Stato | marchi registrati **e** domande pendenti; annotare anche quelli scaduti da poco |

## 2. Varianti da cercare

| Gruppo | Termini |
|---|---|
| Esatto | `soli` |
| Grafia | `SOLI`, `Soli`, `s0li`, `sol-i`, `sol i` |
| Fonetiche e vicine | `solli`, `soly`, `solie`, `solee`, `sooli`, `zoli`, `soleé` |
| Prefisso | `soli*` (es. soli + parola: «solidesign», «solisoft»…), `*soli` |
| Rischio di confusione per lettura | `solid`, `solidi`, `solis`, `sol` (solo nelle classi 9 e 42) |
| Nomi usati | `soli92`, `solids`, `soli ds`, `solids design system` |

## 3. Strumenti e procedura

| # | Strumento | URL | Cosa fare |
|---|---|---|---|
| 1 | **TMview** | https://www.tmdn.org/tmview/ | Ricerca per nome con «corrispondenza esatta», poi «contiene». Filtri: classi 9 e 42; uffici IT, EM (UE), WO. Includi le domande pendenti. Esporta i risultati in Excel |
| 2 | **eSearch plus** (EUIPO) | https://euipo.europa.eu/eSearch/ | Stesse query sui marchi UE: controlla gli stati delle domande e le eventuali opposizioni |
| 3 | **WIPO Global Brand Database** | https://branddb.wipo.int | Ricerca testuale fonetica/fuzzy su «soli», filtrata per classi 9 e 42 e per territori IT, EM, WO |
| 4 | **Banca dati UIBM** | https://www.uibm.gov.it/bancadati/ | Marchi nazionali italiani per «soli» e varianti; la ricerca per classe non è confermata, quindi filtrare a mano |
| 5 | Controllo d'uso (non legale) | npm, GitHub, domini, store di app | Vedi `panorama-nome-soli.md` (desk research) |

Per ogni risultato rilevante annota titolare, numero, classi, stato, data e immagine (se figurativo).

## 4. Criteri di esito (STOP / prosegui)

| Esito | Condizione | Azione |
|---|---|---|
| **Prosegui** | nessun marchio identico o simile nelle classi 9/42 o affini; omonimi solo in classi lontane (es. alimentari, moda) | registra in `decisions.md` e passa a F2 |
| **Prosegui con nota** | omonimi in classi affini ma con prodotti chiaramente diversi o marchi scaduti | annota il rischio; in F4 la ricerca sul segno figurativo deve distanziarsi |
| **STOP** | marchio **identico o simile** in classe 9 o 42 (anche con rischio «medio») | consulente in proprietà industriale prima di F2 (`logo-tutela-marchio-licenze` §8) |

Sorveglianza: ripetere la stessa ricerca una volta all'anno (F7).

## 5. Log di ricerca

| Data | Strumento | Query | Filtri (classi, uffici, stato) | N. risultati | Rilevanti (titolare, n°, classi, stato) | Note |
|---|---|---|---|---|---|---|
| | | | | | | |

## 6. Esito

- Data: 2026-12-03
- Esito: ☐ prosegui ☐ prosegui con nota ☐ STOP — **☑ ricerca non eseguita, rischio accettato dall'autore**
- Motivazione: decisione dell'autore, che accetta il rischio per un marchio personale non registrato.
  Il tentativo di interrogare TMview in automatico è stato rifiutato dal server (2026-12-03). La desk research
  (`panorama-nome-soli.md`) ha trovato un solo marchio registrato «SOLI», Soli Organic, all'USPTO in classe 31,
  quindi lontano dalle classi 9 e 42; non sostituisce la ricerca sui registri.
- Conseguenze:
  - GAP-018 resta aperto.
  - La ricerca va fatta **prima di un'eventuale registrazione** del marchio o di un uso commerciale.
  - In F4 la verifica di somiglianza del segno resta prevista; l'autore può rinunciarvi con la stessa formula.
