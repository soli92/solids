"""Single source of the closed list of Italian words used by the English-code checks.

Read by `check_visual_english.py` (identifiers of `visual/`) and by `check_english_code.py`
(identifiers of the changed code). One list only: two lists that drift apart would be a defect.

The list is closed and lowercase, matched on whole words after splitting an identifier on `_`
and on camel case. It covers the domain of the plancia and what the code of `voice/` and
`tools/` uses. A word that is also valid English (or a proper noun) must not be added.
"""
from __future__ import annotations

import re

ITALIAN_WORDS = frozenset("""
abilitato accesso acceso aggiorna aggiornato ascolto attivo azione azioni cancella candidati candidato
cartella catalogo classe collettore collettori comando comandi composizione concorrenza conferma
conseguenza contorno coda conta conteggio costruisci cosa dati dato descrizione direttiva direttive
dettaglio elenca errore esegui esito estrattore fatti fatto fonte fonti flusso flussi
grafo gravita guasto guasti impronta invia lettura letture leggi mappa metodo motivo nodo nodi nome
nomi osservatore pannello pannelli parole percorso periodo piano plancia principale radice
raggruppamento ragione registra registro regola regole reparto reparti rilievi rilievo rifiutata
rifiutato risposta rispondi rotta rotte scrittore scrivi scrittura sessione sessioni soglia spento
spenta spente stantio stantia stato stati tempi tempo testo titolo trascrizione turno ultimo valore
valori verbale verifica vuoto
apri campo campi carica caricamento cerca chiave chiavi chiudi chiusura cliente clienti criterio criteri
durata elabora giorno giorni inizio lavoro lavori nuovo nuova nuovi nuove ordina ordine pagina pagine
prova prove richiesta richieste riga righe ricerca ritorno salva salvataggio scrive stampa tentativo
tentativi utente utenti vecchio vecchia vecchi vecchie
accettato accoda accodate allucinazione ammette atteso attesa avanza avanzamenti avanzamento avvia azzera blocco cada
calibrazione campione campioni canali caricato centro chiamate codice commento compito congelato consecutivi consumatore contenuto
contratto controlla corto cresce dentro dipende dipendenze disattiva discrimina distanza diventa dizionario domanda dormi
dovunque duplicato emette emittenti energia escluso esiste estratta etichettate etichettato eventi fabbrica fallisce fermo
finita finto frequenza generica giudica grezzo grossolano implementazioni infinito instrada intero interrogativo intervallo inusabili
lascia larghezza lenta letti lettore libere limite locali lunghezza lungo maggioranza margine margini migliore
minuti mista modalita modelli modello moduli morte mutazione nessun normale normalizza noto orfano ottenuto
parlato parola passa passi pausa percorsi pezzi pieno presente primario riassunto ricampionamento riceve richiedi
riconosciuta riconosciuto ripetuta risorte ritaglia rovescio ruba rumore scarta scartata scartati scartato scatta schermo
secondaria segmenti segmento seguito sempre seno senza sequenza sequenze sfuggita silenzio sorgente sottosequenza spia
storia successivo tardi tasche tasso testi tipi tipo tocca trascrivi tratti trova ultimi ultima
viene violazioni visti vocali voce vuota vuote rileva rilevatore leggono ritaglio rovesciato rovesciata sente
dalla dello dei delle degli nel nella sul sulla alla gli
dichiarati dichiarato dichiarata mancanti mancante trovati trovato corpo oggetti oggetto falliti fallito esterna esterno salvato
figli profondita innocuo segreto segreti risultati risultato resto convertito letto citazione citazioni altri copia dialetto primi
prefisso diacritici caratteri speciali deterministico riconfigura indicizza manomesso fedele filtri ripiega memoria apprendimento
sblocco voci piva
agente articoli asincrono azionabile chiamata corso costi costo logica lavora monta parla riempitivi riunione verbi
""".split())

_PART = re.compile(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])|\d+")


def words(name: str) -> set[str]:
    """Lowercase words of an identifier, split on `_` and camel case."""
    return {p.lower() for chunk in name.split("_") for p in _PART.findall(chunk)}
