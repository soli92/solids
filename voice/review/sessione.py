"""Motore della sessione di review in ascolto continuo (EP-117, US-447).

Prende l'audio da una sorgente e lo trascrive con un trascrittore, entrambi iniettati: si prova
senza microfono e senza modello. Il lanciatore (`ascolto_spike.py`) fornisce quelli veri.

Regole, in ordine di applicazione a ogni segmento:
- Mentre la factory parla il microfono e' MUTO, piu' una coda di `CODA_TTS_S`: l'audio non si
  trascrive e il buffer riparte (senza cancellazione dell'eco la sintesi rientrerebbe nel microfono).
- Ogni parte trascritta passa da `logica.valuta_parte` e dal filtro delle allucinazioni
  (`filtro.marca`); il filtro marca, non cancella.
- OGNI comando vale solo se detto dopo la parola chiave, avvio e navigazione compresi. Una frase
  senza parola chiave non esegue nulla. L'unica eccezione e' un suggerimento: una chiusura detta
  senza parola chiave (`comandi.riscontro_chiusura`) si dichiara alla persona e la sessione RESTA aperta.
- In sessione, una frase dopo la parola chiave che non e' un comando di sessione (inizio, fine, interruttore,
  rilievo) e' una richiesta di navigazione anche fuori dalla grammatica fissa: la decide l'agente del
  navigatore, che puo' rispondere «nessuna azione» (TSK-1232). Non ci va se dopo la parola chiave restano
  solo riempitivi («Prometeus, perfetto»). All'agente va solo `frase_comando`, il testo dopo la parola chiave.
- Fuori sessione il testo non si scrive: un comando con la parola chiave lascia solo l'esito, senza testo.
- Dentro la sessione ogni segmento e' una riga del JSONL (righe = segmenti): uno vuoto o sotto soglia
  resta con `scartato: true` e `motivo`. Il file e' in sola aggiunta e la numerazione prosegue dopo un riavvio.
- Nessun audio su disco, mai.
- Esito della navigazione (TSK-1237): il navigatore scrive in `<out>.esiti.jsonl` una riga per comando
  con un esito a categorie (`parlato.ESITI_NAVIGAZIONE`), senza il testo della richiesta. L'ascolto legge
  le righe nuove e complete (quelle gia' presenti all'avvio si saltano) e dice con l'Annunciatore, evento
  `esito_navigazione`, solo la frase fissa di «nessuna azione» e «agente non disponibile». La frase esce
  dallo stesso TTS della sessione, quindi il microfono e' muto mentre parla, come per gli altri annunci.

Riga del JSONL: id, inizio, fine, durata_audio_s, trascrizione_s, t_ricevuto / t_trascritto / t_eseguito
(secondi epoch: segmento consegnato al trascrittore / trascritto / effetto deciso e riscontro consegnato), rms (livello RMS del segmento),
testo, no_speech_prob, compression_ratio, avg_logprob, scartato, motivo, parlante, comando,
parola_chiave_letta, marcato_rilievo, effetto, interruttore, navigazione (grammatica fissa, ripiego del
navigatore Playwright), frase_comando (testo dopo la parola chiave, solo per una navigazione: quello che va
all'agente), suggerimento (solo per una chiusura senza parola chiave), testo_scartato,
ripetizione_sospetta, parti.

Stato `<out>.stato.json` (schema letto dal collector della plancia), riscritto ogni ~0,5 s
anche nel silenzio e a ogni segmento:
    stato      "attivo" | "pausa" | "fermo"
                 attivo = in ascolto; pausa = microfono muto perche' la factory parla;
                 fermo  = ascolto terminato (scritto una volta all'uscita)
    fase       "review" | "attesa_parola_chiave"   (anche a stato "fermo": l'ultima nota)
    aggiornato ISO 8601 UTC, secondi. L'ETA' dello stato e' now - aggiornato: un file con
               `aggiornato` vecchio non e' «attivo», e' un ascolto morto.
    segmenti   righe nel JSONL finora (numero dell'ultimo id)
    inizio     ISO 8601 UTC dell'avvio dell'ascolto
    in_pausa   pausa chiesta a voce (comando pausa); muto_durante_tts = microfono muto mentre parla la factory
    device     nome del dispositivo o "default"
    livello_rms_max_dall_ultimo_segmento, in_buffer_s, audio_scartato_durante_tts_s
    fuori_sessione_scartati, comandi_fuori_totale, comandi_fuori_sessione (ultimi 10)
    livello_rms_max, ultimo_segmento   (dopo la scrittura di un segmento)
    esiti_navigazione_pronunciati      (frasi dette dall'Annunciatore per gli esiti della navigazione)
"""
from __future__ import annotations

import json
import os
import threading
import time
from datetime import datetime, timezone
from typing import Callable, Iterable

import numpy as np

from voice.review import comandi, costi_sessione, estrattore, filtro
from voice.review.parlato import Annunciatore, frase_esito
from voice.review.logica import (_RIEMPITIVI, _normalizza, comando, dopo_parola_chiave, navigazione,
                                 ripetizione_sospetta, valuta_parte)

SR = 16000
SILENZIO_MS = 700          # voice_channel.vad.endpoint_silence_ms
TETTO_S = 25               # oltre, si taglia comunque al silenzio piu' recente
CODA_TTS_S = 0.5


def decidi(testo: str, in_review: bool, in_pausa: bool = False) -> dict:
    """Esito del testo di un segmento, senza effetti collaterali.

    Ritorna comando, parola_chiave_letta, interruttore, effetto, navigazione, nuova_in_review,
    parla (frase da dire o None) e suggerimento (chiusura senza parola chiave, o None).
    Nessun comando vale senza parola chiave: `comando()` la richiede per ogni ramo.
    `parla_tipo` e' il tipo di evento con cui la frase passa dall'Annunciatore. In pausa vale solo
    «riprendi» (e la chiusura); ogni altro comando e' ignorato. `nuova_in_pausa` e' il nuovo stato.
    """
    cmd, kw = comando(testo) if testo else (None, None)
    interruttore = cmd == "review"
    if interruttore:
        cmd = "fine" if in_review else "inizio"
    effetto, parla, nuova, tipo = None, None, in_review, None
    pausa = in_pausa and in_review
    if pausa and cmd not in ("riprendi", "fine"):
        return {"comando": cmd, "parola_chiave_letta": kw, "interruttore": interruttore,
                "effetto": "ignorato: in pausa", "navigazione": None, "frase_comando": None,
                "nuova_in_review": in_review, "nuova_in_pausa": True, "parla": None, "parla_tipo": None,
                "suggerimento": None}
    if cmd == "pausa":
        if in_review:
            effetto, parla, tipo, pausa = "trascrizione in pausa", "In pausa.", "pausa", True
        else:
            effetto = "ignorato: nessuna sessione aperta"
    elif cmd == "riprendi":
        if pausa:
            effetto, parla, tipo, pausa = "trascrizione ripresa", "Riprendo.", "riprendi", False
        else:
            effetto = "ignorato: non in pausa"
    elif cmd == "inizio":
        if not in_review:
            nuova, effetto, parla, tipo = True, "sessione aperta", "Ascolto la review.", "inizio"
        else:
            effetto = "ignorato: sessione gia' aperta"
    elif cmd == "fine":
        if in_review:
            nuova, effetto, pausa = False, "sessione chiusa", False
        else:
            effetto = "ignorato: nessuna sessione aperta"
    elif cmd == "sconosciuto" and in_review and _richiesta(testo):
        cmd, effetto = "naviga", "navigazione"      # fuori grammatica: decide l'agente (TSK-1232)
    elif cmd == "sconosciuto":
        effetto, parla, tipo = "comando non riconosciuto", "Comando non riconosciuto.", "non_riconosciuto"
    elif cmd == "rilievo":
        effetto = "rilievo marcato" if in_review else "ignorato: nessuna sessione aperta"
    elif cmd == "naviga":
        effetto = "navigazione" if in_review else "ignorato: nessuna sessione aperta"
    sugg = None
    if cmd is None and testo and in_review:
        r = comandi.riscontro_chiusura(testo, comandi.Sessione(aperta=in_review))
        if r:
            sugg = r["suggerimento"]
            effetto = "suggerimento: chiusura senza parola chiave"
    return {"comando": cmd, "parola_chiave_letta": kw, "interruttore": interruttore, "effetto": effetto,
            "navigazione": navigazione(testo) if cmd == "naviga" and in_review else None,
            "frase_comando": dopo_parola_chiave(testo) if cmd == "naviga" and in_review else None,
            "nuova_in_review": nuova, "nuova_in_pausa": pausa, "parla": parla, "parla_tipo": tipo,
            "suggerimento": sugg}


def _richiesta(testo: str) -> bool:
    """Dopo la parola chiave c'e' qualcosa oltre ai riempitivi («Prometeus, perfetto» no)."""
    resto = _normalizza(dopo_parola_chiave(testo) or "").split()
    return any(p not in _RIEMPITIVI for p in resto)


class Sessione:
    """sorgente: iterabile di chunk float32 mono a SR Hz (None = nessun audio in questo giro).
    trascrittore: audio -> lista di parti con text, no_speech_prob, avg_logprob, compression_ratio.
    vad: audio -> [{"start": campione, "end": campione}] del parlato.
    tts: oggetto con parla(frase) e in_corso() -> bool.
    clock: secondi correnti (iniettabile per i test).
    modello, trigger: estrattore a blocchi. `trigger` (`blocchi.TriggerBlocchi`) decide QUANDO, `modello`
    (segmenti -> candidati grezzi, per esempio `modello_estrattore.ModelloEstrattore`) fa l'estrazione.
    Senza entrambi la sessione non chiama nessun modello. Verso il modello va solo il blocco nuovo.
    L'estrazione gira in un thread (`asincrono`, default): il ciclo audio non la aspetta, un solo blocco alla
    volta e un blocco non riparte finche' il precedente non e' finito. Il risultato si raccoglie al giro
    successivo; alla chiusura si attende il blocco in volo prima di scrivere lo stato finale."""

    def __init__(self, out: str, sorgente: Iterable, trascrittore: Callable, vad: Callable, tts,
                 device: str | None = None, clock: Callable[[], float] = time.time,
                 ferma: Callable[[], bool] = lambda: False, modello: Callable | None = None, trigger=None,
                 asincrono: bool = True, annunciatore: Annunciatore | None = None):
        self.out, self.sorgente, self.trascrittore, self.vad, self.tts = out, sorgente, trascrittore, vad, tts
        self.device, self.clock, self.ferma = device or "default", clock, ferma
        self.stato_path, self.stop_path = out + ".stato.json", out + ".stop"
        self.in_review = False
        self.in_pausa = False
        self.pausa_scartati = 0
        self.fuori_scartati, self.fuori = 0, []
        self.muto_fino, self.muto_scartati_s = 0.0, 0.0
        self.buf, self.buf_t0 = np.zeros(0, dtype=np.float32), self.clock()
        self.n = sum(1 for _ in open(out)) if os.path.exists(out) else 0   # la numerazione prosegue
        self.livello_max = 0.0
        self.inizio = self._ora()
        self.ultimo_controllo = self.clock()
        self.pausa = False
        self.modello, self.trigger = modello, trigger
        self.errore_estrattore = None
        self.asincrono = asincrono
        self._thread: threading.Thread | None = None
        self._esito: dict | None = None      # scritto dal thread, letto e azzerato solo dal ciclo audio
        # Esiti della navigazione: stesso TTS della sessione, quindi lo scarto dell'audio vale anche qui.
        self.annunciatore = annunciatore or Annunciatore(backend=tts.parla)
        self.esiti_path = out + ".esiti.jsonl"
        self.esiti_pos = os.path.getsize(self.esiti_path) if os.path.exists(self.esiti_path) else 0
        self.esiti_pronunciati = 0

    def _ora(self) -> str:
        return datetime.fromtimestamp(self.clock(), timezone.utc).isoformat(timespec="seconds")

    def _stato(self, stato: str | None = None, **kw) -> None:
        d = {"stato": stato or ("pausa" if self.pausa else "attivo"), "aggiornato": self._ora(),
             "segmenti": self.n, "inizio": self.inizio, "device": self.device}
        d["fase"] = "review" if self.in_review else "attesa_parola_chiave"
        d.update(fuori_sessione_scartati=self.fuori_scartati, comandi_fuori_totale=len(self.fuori),
                 comandi_fuori_sessione=self.fuori[-10:], esiti_navigazione_pronunciati=self.esiti_pronunciati,
                 in_pausa=self.in_pausa, pausa_scartati=self.pausa_scartati,
                 muto_durante_tts=self.pausa)
        if getattr(self, "ricevuto_t", None) is not None:   # resta nello stato: non sparisce a fine segmento
            d["ricevuto_t"] = self.ricevuto_t
        if self.errore_estrattore:
            d["estrattore_errore"] = self.errore_estrattore
        d.update(kw)
        with open(self.stato_path, "w") as f:
            json.dump(d, f, ensure_ascii=False)

    def esegui(self) -> None:
        self._stato()
        for chunk in self.sorgente:
            if self.ferma() or os.path.exists(self.stop_path):
                break
            self.esiti()
            if chunk is not None:
                self.alimenta(chunk)
        self._attendi()                  # il blocco in volo finisce prima della chiusura
        self._blocco(forza=True)
        self._attendi()
        self._stato("fermo")

    def esiti(self) -> None:
        """Legge le righe nuove e COMPLETE degli esiti del navigatore e pronuncia quelle ammesse.
        Una riga a meta' (scrittura in corso) resta per il giro dopo; una riga illeggibile si salta."""
        if not os.path.exists(self.esiti_path):
            return
        with open(self.esiti_path, "rb") as f:
            f.seek(self.esiti_pos)
            dati = f.read()
        fine = dati.rfind(b"\n")
        if fine < 0:
            return
        self.esiti_pos += fine + 1
        for riga in dati[: fine + 1].splitlines():
            try:
                esito = json.loads(riga).get("esito")
            except (ValueError, AttributeError):
                continue
            frase = frase_esito(esito)
            if frase and self.annunciatore.annuncia("esito_navigazione", frase):
                self.esiti_pronunciati += 1

    def _raccogli(self) -> None:
        """Applica l'esito del blocco finito, se c'e': errore dichiarato nello stato e cursore del trigger."""
        e, self._esito = self._esito, None
        if e is None:
            return
        self._thread = None
        self.errore_estrattore = e["errore"]
        self.trigger.giro_fatto(e["fino_a"])

    def _attendi(self) -> None:
        if self._thread is not None:
            self._thread.join()
        self._raccogli()

    def _lavora(self, segmenti: list[dict], fino_a: str | None) -> None:
        errore = None
        percorso = estrattore.percorso_stato(self.out)
        try:
            stato = estrattore.elabora_blocco(estrattore.carica(percorso), segmenti, self.modello,
                                              costi_su=costi_sessione.percorso_costi(self.out))
            estrattore.salva(stato, percorso)
        except Exception as ex:
            errore = f"{type(ex).__name__}: {ex}"[:200]
        self._esito = {"errore": errore, "fino_a": fino_a}

    def _blocco(self, forza: bool = False) -> None:
        """Un giro dell'estrattore se il trigger lo chiede. Un errore del modello non ferma l'ascolto:
        si dichiara nello stato, il cursore non avanza e il blocco si riprova al giro successivo.
        Con un blocco ancora in volo non parte nulla: lo stesso blocco non gira due volte."""
        self._raccogli()
        if self._thread is not None:
            return
        if not (self.modello and self.trigger and self.trigger.da_eseguire(forza)):
            return
        segmenti = []
        with open(self.out, encoding="utf-8") as f:
            for r in map(json.loads, f):
                segmenti.append({"id": r["id"], "testo": r["testo"], "testo_scartato": r.get("testo_scartato", ""),
                                 "ora": r["inizio"][11:16]})
        fino_a = segmenti[-1]["id"] if segmenti else None
        self._thread = threading.Thread(target=self._lavora, args=(segmenti, fino_a), daemon=True)
        self._thread.start()
        if not self.asincrono:
            self._attendi()

    def alimenta(self, chunk: np.ndarray) -> None:
        t = self.clock()
        self.pausa = self.tts.in_corso()
        if self.pausa:
            self.muto_fino = t + CODA_TTS_S
        if t < self.muto_fino:
            # audio scartato, non trascritto; il buffer riparte da qui
            self.muto_scartati_s += len(chunk) / SR
            self.buf, self.buf_t0 = np.zeros(0, dtype=np.float32), t
            return
        self.livello_max = max(self.livello_max, float(np.sqrt(np.mean(chunk ** 2))))
        self.buf = np.concatenate([self.buf, chunk])
        if t - self.ultimo_controllo < 0.5:
            return
        self.ultimo_controllo = t
        self._stato(livello_rms_max_dall_ultimo_segmento=round(self.livello_max, 4),
                    in_buffer_s=round(len(self.buf) / SR, 1),
                    audio_scartato_durante_tts_s=round(self.muto_scartati_s, 1))
        self._blocco()
        durata = len(self.buf) / SR
        ts = self.vad(self.buf)
        if not ts:
            if durata > 5:                      # solo silenzio: si scarta il buffer
                self.buf, self.buf_t0 = self.buf[-SR:], t - 1
            return
        chiuso = (durata - ts[-1]["end"] / SR) * 1000 >= SILENZIO_MS
        if not chiuso and durata < TETTO_S:
            return
        taglio = int(ts[-1]["end"]) if chiuso else int(ts[-1]["start"]) if len(ts) > 1 else len(self.buf)
        seg = self.buf[: max(taglio, int(ts[0]["start"]) + SR // 2)]
        t_ini = self.buf_t0 + ts[0]["start"] / SR
        t_fin = self.buf_t0 + len(seg) / SR
        self.buf, self.buf_t0 = self.buf[len(seg):], t_fin
        self._segmento(seg, t_ini, t_fin)

    def _segmento(self, seg: np.ndarray, t_ini: float, t_fin: float) -> None:
        t0 = self.clock()            # t_ricevuto: il segmento e' chiuso e consegnato al trascrittore
        # Riscontro «ricevuto» NON vocale (nessun tipo nuovo nell'allowlist): il navigatore lo mostra a schermo
        # appena legge `ricevuto_t` nuovo, prima di trascrizione ed esito.
        self.ricevuto_t = round(t0, 3)
        self._stato()
        segs = list(self.trascrittore(seg))
        t_trascritto = self.clock()
        durata_s = len(seg) / SR
        # Filtro PER PARTE, non sul massimo del segmento: una parte e' silenzio solo se
        # no_speech_prob alto E avg_logprob basso. Poi il filtro delle allucinazioni sul silenzio.
        tutte = []
        for s in segs:
            tx = s.text.strip()
            m = valuta_parte(tx, s.no_speech_prob, s.avg_logprob, s.compression_ratio)
            tutte.append({"testo": tx, "no_speech_prob": round(s.no_speech_prob, 3),
                          "avg_logprob": round(s.avg_logprob, 3),
                          "compression_ratio": round(s.compression_ratio, 3), "scartata": m is not None, "motivo": m})
        tutte = filtro.marca(tutte, durata_s)
        parti = [p for p in tutte if not p["scartata"]]
        scartate = [p for p in tutte if p["scartata"]]
        testo = " ".join(p["testo"] for p in parti).strip()
        testo_scartato = " ".join(p["testo"] for p in scartate).strip()
        era_in_pausa = self.in_pausa
        e = decidi(testo, self.in_review, self.in_pausa)
        self.in_review, self.in_pausa = e["nuova_in_review"], e["nuova_in_pausa"]
        # Ogni frase detta in review passa dall'Annunciatore: solo gli eventi in allowlist si pronunciano.
        if e["effetto"] == "sessione chiusa":
            self.annunciatore.annuncia("fine", f"Fine della review. {self.n + 1} segmenti raccolti.")
        elif e["parla"]:
            self.annunciatore.annuncia(e["parla_tipo"], e["parla"])
        elif e["suggerimento"]:
            self.annunciatore.annuncia("suggerimento", e["suggerimento"])
        if era_in_pausa and e["effetto"] != "sessione chiusa":
            # Sospensione reale: in pausa nessun segmento si scrive, nemmeno quello che riprende.
            self.pausa_scartati += 1
            self.livello_max = 0.0
            self._stato()
            return
        t_eseguito = self.clock()    # effetto deciso e frase di riscontro consegnata alla sintesi
        if not self.in_review and e["effetto"] != "sessione chiusa":
            # Fuori sessione il TESTO non si scrive; di un comando con parola chiave resta l'esito.
            self.fuori_scartati += 1
            if e["comando"]:
                self.fuori.append({"ora": self._ora(), "comando": e["comando"], "interruttore": e["interruttore"],
                                   "effetto": e["effetto"] or "ignorato: nessuna sessione aperta"})
            self.livello_max = 0.0
            self._stato()
            return
        motivo = None if testo else ("tutte le parti scartate" if scartate else "testo vuoto")
        self.n += 1
        rms = float(np.sqrt(np.mean(seg ** 2))) if len(seg) else 0.0

        def iso(x):
            return datetime.fromtimestamp(x, timezone.utc).isoformat(timespec="seconds")

        riga = {"id": f"S{self.n:03d}", "inizio": iso(t_ini), "fine": iso(t_fin),
                "durata_audio_s": round(durata_s, 2), "trascrizione_s": round(t_trascritto - t0, 2),
                "t_ricevuto": round(t0, 3), "t_trascritto": round(t_trascritto, 3),
                "t_eseguito": round(t_eseguito, 3),
                "rms": round(rms, 5), "testo": testo,
                "no_speech_prob": round(max((s.no_speech_prob for s in segs), default=1.0), 3),
                "compression_ratio": round(max((s.compression_ratio for s in segs), default=0.0), 3),
                "avg_logprob": round(min((s.avg_logprob for s in segs), default=0.0), 3),
                "scartato": motivo is not None, "motivo": motivo, "parlante": "non attribuito",
                "comando": e["comando"], "parola_chiave_letta": e["parola_chiave_letta"],
                "marcato_rilievo": e["comando"] == "rilievo", "effetto": e["effetto"],
                "interruttore": e["interruttore"], "navigazione": e["navigazione"],
                "frase_comando": e["frase_comando"],
                "suggerimento": e["suggerimento"], "testo_scartato": testo_scartato,
                "ripetizione_sospetta": ripetizione_sospetta(testo), "parti": parti + scartate}
        with open(self.out, "a") as f:
            f.write(json.dumps(riga, ensure_ascii=False) + "\n")
        self._stato(livello_rms_max=round(self.livello_max, 4), ultimo_segmento=riga["id"])
        self.livello_max = 0.0
        if self.trigger and (testo or testo_scartato):
            self.trigger.segmento(riga["id"])
        if e["effetto"] == "sessione chiusa":
            self._blocco(forza=True)
