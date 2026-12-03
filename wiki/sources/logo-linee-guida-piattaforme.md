---
id: source-logo-linee-guida-piattaforme
type: source
title: "Sorgente — Linee guida ufficiali di piattaforma per app icon e simbolo del logo"
status: draft
created: 2026-12-03
updated: 2026-12-03
sources:
  - "raw/2026-12-03-logo-linee-guida-piattaforme.md"
---

# Sorgente — Linee guida ufficiali di piattaforma per app icon e simbolo del logo

Report di ricerca (2026-12-03) su Apple HIG App icons (variante `.md`, change log al 28/10/2026), WWDC25 sessione 220, Icon Composer, Android Adaptive icons, Google Play icon specs, Material Design 1 (non più mantenuto), Material Symbols. Fonti **ufficiali**, tranne dove indicato. File raw: `raw/2026-12-03-logo-linee-guida-piattaforme.md`.[^src: raw/2026-12-03-logo-linee-guida-piattaforme.md §Fonti e metodo]

## Cosa dice, in breve

- Apple: tela 1024×1024 px (iOS, iPadOS, macOS, visionOS), 1088×1088 (watchOS), 800×480 (tvOS); layer senza maschera; effetti Liquid Glass applicati dal sistema; aspetti Default/Dark/Clear/Tinted.[^src: raw/2026-12-03-logo-linee-guida-piattaforme.md §1. Apple Human Interface Guidelines, App icons]
- Android adattive: layer 108×108 dp, safe zone 66×66 dp, logo tra 48 e 66 dp, 18 dp esterni riservati; layer `monochrome` per il tema (Android 13+).[^src: raw/2026-12-03-logo-linee-guida-piattaforme.md §2. Android, icone adattive (launcher)]
- Google Play: PNG 32 bit, 512×512, sRGB, ≤ 1024 KB, quadrato pieno; raggio 30% e ombra applicati da Play.[^src: raw/2026-12-03-logo-linee-guida-piattaforme.md §3. Google Play, icona dello store]
- Material (m1, storico): icone prodotto 48 dp disegnate su 192; keyline quadrato 152, cerchio Ø176, rettangoli 176×128.[^src: raw/2026-12-03-logo-linee-guida-piattaforme.md §4. Material Design, icone di prodotto (m1, versione storica)]
- Denominatore comune: artwork vettoriale a tela piena, senza maschera né ombre proprie, contenuto in zona centrale protetta, variante monocromatica.[^src: raw/2026-12-03-logo-linee-guida-piattaforme.md §Sintesi]

## Cosa è stato ingerito

Tutto in [[logo-vincoli-piattaforme]]. Il tema Material Symbols è ingerito solo come riferimento di coerenza con le icone UI (non è specifica di logo).

## Limiti dichiarati dalla sorgente

- **Material 2 e 3 non letti** (renderizzati lato client, web.archive.org non raggiungibile): i numeri keyline vengono da m1, dichiarato «no longer maintained». Valori m1 di ombra/finitura (20%, Y 4dp, blur 4dp, 10%) **non verificati** nel testo grezzo.[^src: raw/2026-12-03-logo-linee-guida-piattaforme.md §Contraddizioni e limiti]
- **Apple non pubblica raggio degli angoli né griglia interna**: stanno nei template di Design Resources, non scaricati. Nomenclatura non allineata (HIG «clear/tinted», Icon Composer «Mono», WWDC25 «monochrome glass»); la corrispondenza è un'inferenza.[^src: raw/2026-12-03-logo-linee-guida-piattaforme.md §Contraddizioni e limiti]
- Default di Material Symbols incoerenti (opsz 48 vs 24). Date: Icon Composer richiede macOS Tahoe 26.4, Design Resources elenca template «iOS 27»: le specifiche possono cambiare. Google Play ha date di migrazione 2019.[^src: raw/2026-12-03-logo-linee-guida-piattaforme.md §Contraddizioni e limiti]
- **Le regole valgono per le app icon, non per i loghi**: usarle come vincoli del simbolo è scelta di progetto (inferenza); non coprono logotipo, versioni orizzontali, regole d'uso.[^src: raw/2026-12-03-logo-linee-guida-piattaforme.md §Contraddizioni e limiti]

## Pagine correlate

[[logo-indice]], [[logo-vincoli-piattaforme]], [[logo-responsive-varianti-favicon]], `wiki/gaps.md` (GAP-022).
