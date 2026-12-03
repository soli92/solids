---
id: logo-vincoli-piattaforme
type: concept
title: "Logo — vincoli di piattaforma per il simbolo (Apple, Android, Google Play, Material)"
status: draft
created: 2026-12-03
updated: 2026-12-03
sources:
  - "raw/2026-12-03-logo-linee-guida-piattaforme.md"
  - "raw/2026-12-03-logo-responsive-piccole-dimensioni.md"
---

# Logo — vincoli di piattaforma per il simbolo

Specifiche **ufficiali per le app icon**; usarle come vincoli del simbolo del logo è scelta di progetto (inferenza del report), non una regola per i loghi.[^src: raw/2026-12-03-logo-linee-guida-piattaforme.md §Contraddizioni e limiti] Fonte: [[logo-linee-guida-piattaforme]]. Indice: [[logo-indice]]. Set web (favicon/manifest): [[logo-responsive-varianti-favicon]].

## 1. Tabella dei vincoli

| Piattaforma | Tela / layer | Zona sicura e forma | Varianti | Fonte |
|---|---|---|---|---|
| **Apple** iOS/iPadOS/macOS/visionOS | 1024×1024 px quadrato; watchOS 1088×1088; tvOS 800×480 | maschera applicata dal sistema (layer **senza maschera**); contenuto centrato | Default, Dark, Clear light/dark, Tinted light/dark (le mancanti le genera il sistema) | HIG `.md` al 28/10/2026[^src: raw/2026-12-03-logo-linee-guida-piattaforme.md §1.1 Specifiche (tabella ufficiale)] |
| **Android adattive** | layer 108×108 dp | safe zone 66×66 dp mai tagliata; logo ≥ 48 e ≤ 66 dp; 18 dp esterni per maschera/effetti | layer `monochrome` (Android 13+; da Android 16 QPR 2 tema automatico) | documentazione Android[^src: raw/2026-12-03-logo-linee-guida-piattaforme.md §2. Android, icone adattive (launcher)] |
| **Google Play** | PNG 32 bit, 512×512, sRGB, ≤ 1024 KB | quadrato pieno; raggio 30% e ombra applicati da Play; legacy ridotta al 75% (384 px) | — | documentazione Google Play[^src: raw/2026-12-03-logo-linee-guida-piattaforme.md §3. Google Play, icona dello store] |
| **Material 1** (storico) | icone prodotto 48 dp su 192×192 | keyline: quadrato 152, cerchio Ø176, rettangoli 176×128 / 128×176 | — | m1, «no longer maintained»[^src: raw/2026-12-03-logo-linee-guida-piattaforme.md §4.2 Griglia e keyline] |

## 2. Punti in comune e regole derivate

**[F]** Artwork vettoriale (SVG/PDF, testo convertito in tracciati); tela piena senza maschera, ombre, bevel, glow o sfocature (li applica il sistema); sfondo pieno e opaco, layer in primo piano a bordi netti; contenuto centrato; variante monocromatica (obbligatoria per il tema Android, consigliata per Mono/Clear/Tinted Apple).[^src: raw/2026-12-03-logo-linee-guida-piattaforme.md §Indicazioni operative per un protocollo di creazione logo]

**[F]** Disegno: poche forme piene sovrapposte, niente linee sottilissime né angoli vivi, prospettiva frontale; testo solo se essenziale, ammesso un monogramma (l'iniziale); sfondo del brand senza trasparenza (Play), sfondi colorati preferiti al bianco/nero puro (Apple), su watchOS mai nero.[^src: raw/2026-12-03-logo-linee-guida-piattaforme.md §1.4 Principi di disegno]

**[F]** Material m1: forme geometriche non distorte; il trattamento «carta» (luce a 45°, bordi colorati) è superato e non va adottato (valutazione del report **[I]**).[^src: raw/2026-12-03-logo-linee-guida-piattaforme.md §4.1 Principi]

## 3. Proposte di progetto (inferenza, da validare)

- **Master quadrato 1024 px** con zona sicura centrale ≈ 61% del lato (66/108), simbolo tra circa 44% e 61%, per servire Apple con maschera circolare, Android adattivo e Play. Apple non pubblica la percentuale: da verificare sui template ufficiali.[^src: raw/2026-12-03-logo-linee-guida-piattaforme.md §Indicazioni operative per un protocollo di creazione logo]
- Spessore minimo del tratto ≥ 1/24 del lato del simbolo (2 dp a 48 dp, come le icone di sistema m1): estrapolazione, non regola per loghi.
- Prova a 16, 24, 32, 48 px (le fonti non fissano soglie).
- Tre deliverable minimi: a colori su sfondo, monocromatico su trasparente, «solo primo piano» per layer adattivi e Icon Composer.

**Nota di cross-check tra report**: la safe zone Android (66/108 ≈ 61% del lato, quadrata) e la safe zone maskable web (cerchio di raggio 40%, cioè diametro 80% del lato) sono **misure diverse per superfici diverse**; il report responsive non le confronta né le unifica. Se si vuole un solo master per tutto, vale il vincolo più stretto (61%): è una conseguenza aritmetica, non dichiarata da nessuno dei due report.[^src: raw/2026-12-03-logo-responsive-piccole-dimensioni.md §Contraddizioni e limiti]

## 4. Material Symbols

Quattro assi variabili (FILL, peso 100-700, grade, dimensione ottica 20-48 dp), dimensione preferita 24 px; è un set di icone UI, **non** uno standard per i loghi: utile come riferimento di coerenza con le icone SoliDS ([[icon-system]]) (inferenza del report). Default incoerenti (opsz 48 nello snippet, 24 nel font statico).[^src: raw/2026-12-03-logo-linee-guida-piattaforme.md §5. Material 3 e Material Symbols]

## 5. Non verificato

Material 2 e 3 non letti (client-side); valori m1 di ombra/finitura non verificati; Apple non pubblica raggio e griglia (template non scaricati); nomenclatura Apple non allineata (clear/tinted vs Mono vs «monochrome glass»); specifiche in evoluzione (HIG aggiornata fino al 28/10/2026, Icon Composer richiede macOS Tahoe 26.4). Vedi GAP-022.[^src: raw/2026-12-03-logo-linee-guida-piattaforme.md §Contraddizioni e limiti]

## Pagine correlate

[[logo-indice]], [[logo-responsive-varianti-favicon]], [[logo-costruzione-geometrica-vettoriale]], [[material-3-expressive-2026]] (riferimento M3 per il resto del DS).
