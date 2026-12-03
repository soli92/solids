---
id: logo-costruzione-geometrica-vettoriale
type: concept
title: "Logo — costruzione geometrica, correzioni ottiche e vettoriale pulito"
status: draft
created: 2026-12-03
updated: 2026-12-03
sources:
  - "raw/2026-12-03-logo-costruzione-geometria-ottica.md"
  - "raw/2026-12-03-logo-audit-logo-attuale.md"
  - "raw/2026-12-03-logo-logotipo-tipografia.md"
---

# Logo — costruzione geometrica, correzioni ottiche e vettoriale pulito

**[F]** = dalla fonte; **[I]** = inferenza del report. Le fonti sono di type design e iconografia: il trasferimento al logo è ragionevole ma inferenza.[^src: raw/2026-12-03-logo-costruzione-geometria-ottica.md §Contraddizioni e limiti] Fonte: [[logo-costruzione-geometria-ottica]]. Indice: [[logo-indice]].

## 1. Griglie di costruzione

- **[F]** Nate negli anni '50 come strumenti per sign maker e stampatori (misure numeriche, non descrizioni); oggi spesso razionalizzazioni a posteriori (fonti venditore: Vistaprint, Inkbot).[^src: raw/2026-12-03-logo-costruzione-geometria-ottica.md §1. Griglie di costruzione: quando servono e quando sono teatro]
- **[F]** Se si usa una griglia deve essere strumento di lavoro o consegna; se ricostruita a posteriori, va dichiarato; la guida consegnata esprime misure in numeri.[^src: raw/2026-12-03-logo-costruzione-geometria-ottica.md §Indicazioni operative per un protocollo di creazione logo]
- **[F]** La sezione aurea come fondamento estetico non è dimostrata (Livio, Devlin, Markowsky, via Wikipedia, **non lette direttamente**); la costruzione aurea del logo Apple è smentita (da Vistaprint; Fast Company 403). Rapporti semplici ammessi come convenzione interna, non come giustificazione. **Conflitto** con la preferenza per la proporzione aurea riportata da [[logo-ricerca-accademica-valutazione]] (via review): vedi [[logo-criteri-buon-logo]].[^src: raw/2026-12-03-logo-costruzione-geometria-ottica.md §2. Rapporti e il mito della sezione aurea]
- **[I]** Unità base (es. 1/24 del lato della keyline) da cui derivare spessori e raggi, allineata alla scala spacing/radius dei token.[^src: raw/2026-12-03-logo-costruzione-geometria-ottica.md §Indicazioni operative per un protocollo di creazione logo]

## 2. Correzioni ottiche

| Tema | Valore dalle fonti | Natura / limite |
|---|---|---|
| Overshoot tondi | 1-3% (Wikipedia, senza citazione diretta); 3% O / 5% A (Karow 2012, citato); 2-4% (blog senza fonti) | **Nessun valore normativo**; «dipende dalla forma» (Scannerlicker, type designer)[^src: raw/2026-12-03-logo-costruzione-geometria-ottica.md §3.1 Overshoot (tondi e punte)] |
| Zone di allineamento (Glyphs) | zona ≤ 25 unità su 1000 UPM; default 16 | dimensione di zona, non overshoot prescritto (1,6-2,5% è calcolo del report) |
| Cerchio vs quadrato | Material 1: cerchio Ø20dp, quadrato 18dp (circa +11%); icone prodotto: quadrato 152, cerchio Ø176 | Material 1 «non più mantenuto»; M2/M3 non letti[^src: raw/2026-12-03-logo-costruzione-geometria-ottica.md §3.5 Coerenza di spessori e raggi, spazio negativo] |
| Orizzontali vs verticali | orizzontali al ~90% delle verticali nei caratteri geometrici (Google Fonts) | non verificato per simboli non tipografici[^src: raw/2026-12-03-logo-costruzione-geometria-ottica.md §3.2 Orizzontali vs verticali] |
| Traverse | sopra il punto medio (Google Fonts) | in conflitto apparente con «centro ottico leggermente sotto» (johnny-sh, nota non autorevole); probabilmente cose diverse |
| Giunzioni / ink trap | assottigliare o intagliare dove si accumula massa (Omagari: «il problema è di natura ottica») | pratica di type design |
| Centratura | base matematica + verifica ottica nel contesto; **nessuna percentuale universale** (Inkbot, venditore) | [^src: raw/2026-12-03-logo-costruzione-geometria-ottica.md §3.4 Centratura ottica vs matematica e peso visivo] |

Più il tratto è spesso, più servono compensazioni; correzioni solo dentro le forme base, senza skew **[F]** (Material 1).[^src: raw/2026-12-03-logo-costruzione-geometria-ottica.md §Indicazioni operative per un protocollo di creazione logo]

## 3. Coerenza di spessori e raggi

Material 1 (icone di sistema): tratto 2dp ovunque (eccezione 1,5dp), raggio 2dp sugli angoli esterni, angoli interni vivi, coordinate intere.[^src: raw/2026-12-03-logo-costruzione-geometria-ottica.md §3.5 Coerenza di spessori e raggi, spazio negativo] **[I]** Raggi e spessori del marchio coerenti con le icone in `registry/solids/icons/` (da verificare con chi gestisce i token); vedi [[icon-system]].

## 4. Vettoriale pulito (regole Glyphs, fonte primaria di type design)

- Nodi sugli estremi x/y; maniglie orizzontali/verticali; nel «triangolo magico»; lunghezze circa 55-56% per cerchi/ellissi, nel type design da poco meno di 60% a oltre 70%.[^src: raw/2026-12-03-logo-costruzione-geometria-ottica.md §4. Pulizia del vettoriale]
- Meno nodi possibile, niente inflessioni inutili, continuità G2; tracciati chiusi, esterni antiorari e counter orari; sovrapposizioni rimosse nel file di consegna.
- Tratti espansi, testo in tracciati, niente punti orfani (blog senza fonti).
- **Ricalco automatico**: Image Trace «non abbastanza accurato per loghi» (forum Adobe, **aneddotico, letto da snippet**); il master si disegna con nodi posizionati a mano **[F]**.
- Coordinate intere sulla griglia per nodi strutturali, soprattutto nelle versioni piccole (Material 1).
- **[I]** Controllo automatizzabile in CI: script che conta i nodi, verifica la `Z` di chiusura, segnala `stroke` residui e coordinate non intere nella variante small.

## 5. Confronto con lo stato attuale

Gli SVG attuali sono ricalchi da bitmap con 1-13 `<path>` ciascuno e centinaia di segmenti, viewBox non quadrati, coordinate relative irregolari: violano la regola «nessun ricalco automatico nel master».[^src: raw/2026-12-03-logo-audit-logo-attuale.md §2. Qualità del vettoriale] Vedi [[logo-audit-logo-attuale]] e [[brand-assets]].

## 6. Test di riduzione

**[I]** 16, 24, 32, 48 px e 512 px; controllare giunzioni, allineamento apparente, counter che si chiudono; variante «small» con meno dettaglio e meno contrasto, in analogia con le optical size.[^src: raw/2026-12-03-logo-costruzione-geometria-ottica.md §Indicazioni operative per un protocollo di creazione logo] Dettaglio in [[logo-responsive-varianti-favicon]].

## Pagine correlate

[[logo-indice]], [[logo-responsive-varianti-favicon]], [[concepts/logo-logotipo-tipografia]], [[logo-linee-guida-consegna-svg-react]].
