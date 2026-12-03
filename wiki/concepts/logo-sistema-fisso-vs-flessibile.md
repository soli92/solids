---
id: logo-sistema-fisso-vs-flessibile
type: concept
title: "Logo come sistema — marchio fisso vs identità flessibile"
status: draft
created: 2026-12-03
updated: 2026-12-03
sources:
  - "raw/2026-12-03-logo-bierut-pentagram-sistemi.md"
  - "raw/2026-12-03-logo-paul-rand-maestri.md"
  - "raw/2026-12-03-logo-ricerca-accademica-valutazione.md"
  - "raw/2026-12-03-logo-brand-guidelines-consegna-svg.md"
---

# Logo come sistema — marchio fisso vs identità flessibile

**[F]** = dalla fonte; **[I]** = inferenza del report. Fonte principale: [[logo-bierut-pentagram-sistemi]]. Tutte le citazioni di quel report sono passate da uno strumento di riepilogo: da ricontrollare. Indice: [[logo-indice]].

## 1. Tre livelli

Logo ≠ sistema d'identità ≠ brand (Bierut: il logo è «an exercise with a beginning and an end»; l'identità è «a world of associations that have accrued over time»). Vignelli: «A real Corporate Identity is based on an overall system approach, not just a logo». Proposta **[I]** per SoliDS: (a) marchio «soli» (simbolo e wordmark); (b) kit d'identità sui token esistenti (colore, tipografia, forma, motion); (c) applicazioni (Storybook, documentazione, registry, favicon, README, social).[^src: raw/2026-12-03-logo-bierut-pentagram-sistemi.md §Indicazioni operative per un protocollo di creazione logo][^src: raw/2026-12-03-logo-paul-rand-maestri.md §4. Massimo Vignelli: The Vignelli Canon]

## 2. Il nucleo fisso con trattamento variabile

- Rand 1952 (primaria): la forma base «should never change»; variano trattamento (linea, silhouette, 3D, parte per il tutto, colore, texture) e contesto.[^src: raw/2026-12-03-logo-paul-rand-maestri.md §3. Rand: altri testi primari (1952, 1987) e *Design, Form, and Chaos* (1993)]
- MIT Media Lab 2014: monogramma ML fisso da griglia 7×7, 23 glifi per i gruppi di ricerca («a fixed identity… celebrates the diversity of activity»); l'identità precedente (oltre 40.000 permutazioni) è stata ridotta. La spiegazione di Bierut («the biggest challenge») proviene da uno snippet Gizmodo: **non verificata**.[^src: raw/2026-12-03-logo-bierut-pentagram-sistemi.md §3.1 MIT Media Lab (2014, Bierut + Aron Fay)]
- Mastercard 2016: marchio semplificato e irrigidito (cerchi del 1968), la flessibilità sta nei pattern parametrici del sistema.[^src: raw/2026-12-03-logo-bierut-pentagram-sistemi.md §4.1 Mastercard (Pentagram, Bierut e Luke Hayman, 2016; seguito nel 2019)]
- Public Theater (Scher, dal 1994): evoluzione per gradi (Akzidenz Grotesk 2005, corsivo 2007, Knockout e orientamento orizzontale 2008); cambiano le campagne, non lo spirito.[^src: raw/2026-12-03-logo-bierut-pentagram-sistemi.md §3.3 The Public Theater (Paula Scher, dal 1994)]
- Hillary for America: la H come «finestra»; successo grafico (adottata dai sostenitori) e esito elettorale sono piani diversi; Walker Art la cita come adattabile ma «failed to connect with voters».[^src: raw/2026-12-03-logo-bierut-pentagram-sistemi.md §3.2 Hillary for America (2015, Bierut)]
- Pentagram: «never uniform but always consistent».[^src: raw/2026-12-03-logo-bierut-pentagram-sistemi.md §5. Pentagram sul brand come sistema]

## 3. Rischi dei sistemi troppo variabili (fonti critiche)

Walker Art Center Reader 2017: obsolescenza, controllo che passa alle piattaforme, incoerenze nei fallback (Google). Speak Up 2008: pro-flessibilità (Hewitt) vs consistenza e governance (Whitley, Tanner, Armin); distinguere **logo flessibile** da **identità flessibile** («a kit of parts»).[^src: raw/2026-12-03-logo-bierut-pentagram-sistemi.md §6. Rischi dei sistemi troppo variabili (fonti critiche)] «Launch pad, not rocket ship»: nessuna fonte trovata, non citare.

## 4. Il termine «dinamico» in letteratura accademica

Due accezioni: **movimento percepito/animazione** (Cian et al. 2014; Brasel & Hagtvedt 2016, solo abstract: l'animazione «ad agente» aiuta le aziende dinamiche e danneggia quelle percepite come stabili) e **identità variabile**, per la quale **non risultano studi sperimentali peer-reviewed con risultati** (Labayru et al. 2025 è una proposta).[^src: raw/2026-12-03-logo-ricerca-accademica-valutazione.md §8. Loghi dinamici e movimento] Quindi le raccomandazioni sull'identità variabile poggiano su pratica di studio e critica, non su evidenza sperimentale.

## 5. Regole proposte dal report Bierut/Pentagram (**[I]**, da validare)

1. **Il logo di SoliDS è FISSO**: geometria unica, set chiuso di lockup (orizzontale, verticale, solo simbolo), versioni colore e monocromatiche derivate dai token. Motivo: un DS esiste per garantire coerenza.
2. **La flessibilità sta nel sistema**: pattern, illustrazioni, header, badge per gruppi di componenti possono derivare dalla geometria del marchio ma restano subordinati.
3. Varianti **enumerate e versionate** (es. `logo/variants/*.svg`), non generate liberamente; tema chiaro/scuro e tema M3 dinamico agiscono sul colore via token, mai sulla geometria.
4. Modifiche al marchio trattate come una major di libreria: ADR e changelog; evoluzione per gradi.
5. Mantenere il lockup simbolo + wordmark come primario finché il riconoscimento è basso; il solo simbolo per favicon/avatar.

[^src: raw/2026-12-03-logo-bierut-pentagram-sistemi.md §C. Fisso vs flessibile (il punto centrale per un design system)]

Tensione con la consegna tecnica: `currentColor` rende banale il tema scuro, ma IBM mostra che un buon logo può richiedere un disegno negativo distinto: vedi [[logo-linee-guida-consegna-svg-react]].

## 6. Redesign ed equity

Rand e Vignelli: non cambiare per cambiare, ritocchi che non disturbano l'immagine (Rand: UPS 1961 rifiutato, ABC 1962 abbandonato dopo un sondaggio). Ricerca: un cambiamento sostanziale rallenta l'elaborazione ma poche esposizioni la neutralizzano (van Grinsven & Das 2015, abstract); arrotondare un logo angolare peggiora l'atteggiamento dei clienti molto legati (Walsh et al. 2010, solo abstract). Misure diverse (velocità vs atteggiamento).[^src: raw/2026-12-03-logo-ricerca-accademica-valutazione.md §Contraddizioni e limiti] Per SoliDS l'audit indica cosa salvare (nome, S, oro): [[logo-audit-logo-attuale]].

## Pagine correlate

[[logo-indice]], [[logo-criteri-buon-logo]], [[logo-processo-design]], [[pentagram]], [[paul-rand]].

## Aggiornamenti (v2026-12-03)

[[da-008-marchio-personale-soli-tre-forme]]: il logo è il marchio personale «soli», usato sempre e ovunque, in tre forme (wordmark, lockup, monogramma); i prodotti lo usano come marchio ombrello con lockup di prodotto.[^src: raw/2026-12-03-logo-decisioni-brand.md §Conseguenze] Il livello «sistema» di questa pagina riguarda quindi anche l'uso fuori da SoliDS.
