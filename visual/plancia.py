"""Stato osservabile della plancia: la classe `Plancia`.

Vive qui, fuori da `visual.server`, perche' il server e' il collo di bottiglia di ogni
endpoint nuovo. `visual.server` la ri-esporta: i test e gli import esistenti non cambiano.
"""
from __future__ import annotations

import concurrent.futures
import json
import queue
import re
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

from visual import PATTERN_VERSION_EXPECTED, __version__
from visual.stato_dati import CAPABILITY_DEI_PANNELLI
from visual.channel import VisualChannel
from visual.collectors.base import Reading, ragione_del_guasto
from visual.config import VisualConfig
from visual import registro_accessi
from visual.grafo import Grafo, registra
from visual.invalidazione import (CONTORNO, DIPENDONO_DAL_TEMPO, RILETTURA_MINIMA_S,
                                  Osservatore, fonti_predefinite)
from visual.submit import Submitter
from visual.voce import CanaleVocale

#: Pannello «Dipendenze» (stadio 2 del grafo della conoscenza): esiste solo a capability accesa.
GRAFO_CAPABILITY = "grafo_conoscenza"


def _collectors():
    """L'elenco dei collettori si legge da `visual.server` a ogni uso: e' li' che lo
    sostituiscono i test, e che l'alias `COLLECTORS` e' documentato."""
    import visual.server as server
    return server.COLLECTORS


class Plancia:
    """Stato osservabile. Non scrive nulla sulla factory. Unica eccezione, opt-in e spenta
    di default: il registro degli accessi (`visual.registro_accessi`), vedi `identity()`."""

    def __init__(self, root: Path, config: VisualConfig) -> None:
        self.root, self.config = root, config
        self.channel = VisualChannel()
        self.started_at = datetime.now(timezone.utc)
        # Executor di lunga vita, MAI dentro un `with`. Uscire da un blocco `with`
        # chiama `shutdown(wait=True)`, che attende ogni future ancora in corso: la
        # scadenza per collettore diventava allora puramente decorativa, perche' la
        # richiesta si bloccava comunque fino alla fine della lettura piu' lenta.
        # Qui una lettura in ritardo continua in sottofondo e il suo esito e'
        # scartato; la richiesta successiva ne avvia una nuova. Non puo' accumularsi
        # senza limite: l'unico collettore che esce dal processo ha un timeout proprio.
        self._pool = concurrent.futures.ThreadPoolExecutor(
            max_workers=len(_collectors()) * 3, thread_name_prefix="plancia-lettura")
        self._cache: dict[str, list] = {}      # ultima lettura riuscita, per collettore
        # Ultimo esito NON disponibile (fonte spenta o illeggibile), per collettore. Non e' la
        # cache: le letture riuscite restano servibili anche se una rilettura fallisce, questo
        # no. Serve solo a non ripiegare su «lettura in corso» per uno stato gia' noto.
        self._esito_non_disponibile: dict[str, list] = {}
        self._pendenti: dict[str, concurrent.futures.Future] = {}
        # Stato condiviso fra le richieste HTTP (una per thread), i lettori del pool e
        # l'osservatore delle fonti: tutto sotto un solo lock, mai tenuto durante una lettura.
        self._lock = threading.RLock()
        self._istanze: dict = {}               # factory del collettore -> istanza tenuta viva
        self._ultime: dict[str, list] = {}     # ultima lettura conclusa, anche non riuscita
        self._avviata_a: dict[str, float] = {}
        self._sporchi: dict[str, str] = {}     # collettore -> perche' va riletto
        self._iscritti: list = []              # client del canale push
        self._osservatore: Osservatore | None = None
        self._sequenza = 0
        self._contorno_cache: dict = {}
        self._concorrenza_in_volo: concurrent.futures.Future | None = None
        self._contorno_a = 0.0
        self._contorno_firma: str | None = None
        # Il grafo della conoscenza vive in memoria: nessun file, nessun collettore del ciclo di
        # osservazione (si costruisce solo se qualcuno interroga il pannello).
        self.grafo = registra(root, Grafo(root))
        self.registro = registro_accessi.RegistroAccessi(
            root / "analytics", registro_accessi.acceso(root))
        self.submitter = Submitter(root, self.channel,
                                   timeout_seconds=config.runtime_timeout_seconds)
        # Il canale vocale e' un SECONDO CONSUMATORE dello stesso flusso, non un secondo
        # sistema: si registra sul Tee costruito per la parita' (US-295). Registrato
        # sempre, attivo solo su richiesta — a canale spento `consume()` filtra e basta,
        # e continua a contare gli artefatti che non ha pronunciato.
        self.voce = CanaleVocale(root)
        self.submitter.tee.aggiungi(self.voce)

    def capability_attive(self) -> set[str]:
        """I blocchi di `factory.config.yaml` con `enabled: true`. Le azioni della
        plancia si derivano da qui e non da un elenco scritto a mano (US-290 AC1):
        accendere una capability la fa comparire senza toccare la plancia."""
        testo = (self.root / "factory.config.yaml").read_text(encoding="utf-8", errors="replace")
        attive, blocco = set(), None
        for riga in testo.splitlines():
            if riga[:1].isalpha():
                blocco = riga.split(":")[0]
            elif blocco and re.match(r"  enabled:\s*true", riga):
                attive.add(blocco)
            elif blocco and re.match(r"\s+[a-z_]+:\s*$", riga):
                pass
        # sotto-blocchi nella forma `padre.figlio` usati dal catalogo
        for padre, figlio in re.findall(r"^([a-z_]+):[\s\S]{0,4000}?\n  ([a-z_]+):\n    enabled: true",
                                        testo, re.M):
            attive.add(f"{padre}.{figlio}")
        return attive

    def grafo_acceso(self) -> bool:
        """Il pannello dipende da `capability_attive()`, non da un elenco scritto a mano.
        Una config illeggibile e' «spento»: il pannello non compare, la plancia non si rompe."""
        try:
            return GRAFO_CAPABILITY in self.capability_attive()
        except OSError:
            return False

    def concorrenza(self) -> dict:
        """US-291 — rileva un'altra sessione attiva sullo stesso repo e la DICHIARA.

        Non arbitra: nessun lock, nessun lease, nessun tentativo di risolvere la
        contesa. E' la posizione che EP-064 ha raggiunto sul kanban dopo averne
        misurato il costo, e qui non si ri-delibera. La visibilita' e' al ciclo di
        scrittura del file dei claim: **minuti, non secondi**, e viene dichiarato.
        """
        from visual.collectors.sessions import SessionCollector
        letture = SessionCollector(self.root).read()
        prima = letture[0]
        if not prima.available:
            return {"altre_sessioni": None, "osservabile": False, "ragione": prima.reason,
                    "arbitra": False}
        voci = prima.value if isinstance(prima.value, list) else []
        return {
            "altre_sessioni": len(voci),
            "osservabile": True,
            "voci": voci,
            "eta_osservazione_s": round(prima.age_seconds(), 1),
            "arbitra": False,
            "avvertenza": (
                f"{len(voci)} altra/e sessione/i risultano attive su questo repo. "
                "La plancia NON impedisce il conflitto e NON garantisce alcuna latenza: "
                "il lavoro delle altre sessioni si vede solo quando lo pubblicano, quindi dopo qualche minuto."
            ) if voci else None,
        }

    def identity(self) -> dict:
        expected = PATTERN_VERSION_EXPECTED
        actual = self.config.pattern_version or "?"
        return {
            # Il nome che la pagina porta in testa: `visual_channel.titolo`, default «Plancia».
            # Chi apre la pagina riconosce il proprio progetto, non lo strumento.
            "titolo": self.config.titolo,
            "plancia_version": __version__,
            "pattern_version": actual,
            "pattern_version_expected": expected,
            "pattern_version_drift": bool(actual and actual != expected),
            "root": str(self.root),
            "started_at": self.started_at.isoformat(),
            "stale_after_seconds": self.config.stale_after_seconds,
            # Non piu' sola lettura (ADR-EP121-001, revoca di US-288): la plancia scrive nel
            # perimetro dell'ADR, dal punto unico `visual/scrittore.py`. Il registro degli accessi
            # (opt-in, spento di default) resta un'eccezione a parte, nominata qui sotto.
            "read_only": False,
            "perimetro_scrittura": "ADR-EP121-001",
            "eccezioni_read_only": (["registro_accessi"] if self.registro.abilitato else []),
        }

    # ── lettura dei collettori: una sola strada, per /api/state e per il canale ──────────

    def _valida(self, c, fresca) -> bool:
        """La cache di `c` si puo' servire senza rileggere?

        A canale acceso, per un collettore di cui si osservano le fonti decide l'EVENTO: la
        cache vale finche' una fonte non cambia. `refresh_seconds` resta solo come tetto,
        perche' alcune letture invecchiano anche senza che un file cambi (la sessione passa
        da «attiva» a «in pausa» col solo passare del tempo). A canale spento, come prima.
        """
        if not fresca:
            return False
        if self._osservatore is not None and c.key in self._osservatore.osservati:
            if c.key in self._sporchi:
                return False
            return (c.key not in DIPENDONO_DAL_TEMPO or not c.refresh_seconds
                    or fresca[0].age_seconds() < c.refresh_seconds)
        return bool(c.refresh_seconds) and fresca[0].age_seconds() < c.refresh_seconds

    def _leggi(self, c) -> concurrent.futures.Future:
        """Avvia la lettura di `c` nel pool. All'esito la cache si aggiorna e il canale riceve
        il riquadro: non serve che qualcuno lo raccolga al giro dopo."""
        with self._lock:
            lavoro = self._pool.submit(c.read)
            self._pendenti[c.key] = lavoro
            self._avviata_a[c.key] = time.monotonic()
            causa = self._sporchi.pop(c.key, None)
        lavoro.add_done_callback(lambda f, c=c, causa=causa: self._conclusa(c, f, causa))
        return lavoro

    def _conclusa(self, c, lavoro, causa) -> None:
        try:
            letture = lavoro.result()
        except Exception as problema:  # noqa: BLE001 — un guasto e' un dato
            letture = [Reading.unavailable(c.key, c.source,
                                           ragione_del_guasto(problema, c.key))]
        with self._lock:
            if self._pendenti.get(c.key) is lavoro:
                del self._pendenti[c.key]
            if any(r.available for r in letture):
                self._cache[c.key] = letture
                self._esito_non_disponibile.pop(c.key, None)
            else:
                self._esito_non_disponibile[c.key] = letture
            self._ultime[c.key] = letture
            ascolto = bool(self._iscritti)
        if ascolto:
            pannello = self._pannello(c, letture)
            pannello.update(in_lettura=False, causa=causa or "lettura richiesta dallo stato")
            self._pubblica("pannello", pannello)
            self._lancia_sporchi()

    def _noto(self, chiave: str):
        """L'ultimo esito noto di una fonte, il PIU' RECENTE: se l'ultima lettura e' fallita,
        quel guasto (con la sua eta'); altrimenti l'ultima lettura riuscita. `None` solo per una
        fonte mai letta. `_esito_non_disponibile` si svuota a ogni lettura riuscita, quindi se
        c'e' e' piu' recente della cache: servire la cache farebbe oscillare la fonte fra
        osservabile e no mentre si rilegge (TSK-1146, correzione dopo la chiusura)."""
        with self._lock:
            return self._esito_non_disponibile.get(chiave) or self._cache.get(chiave)

    def _in_volo_da(self, chiave: str) -> float | None:
        """Secondi dall'avvio della lettura IN VOLO di `chiave`; `None` se nessuna e' in volo
        (in coda fra gli sporchi, o gia' finita): allora non c'e' una durata da confrontare col
        limite. L'avvio si registra una volta per lettura (`_leggi`) e non si rinnova mentre
        resta in volo: la durata cresce finche' la lettura non finisce."""
        with self._lock:
            avviata = self._avviata_a.get(chiave) if chiave in self._pendenti else None
        return round(max(0.0, time.monotonic() - avviata), 1) if avviata is not None else None

    def _spenta_da_config(self, chiave: str) -> bool:
        """La capability che accende la fonte e' spenta in `factory.config.yaml` (tabella
        dichiarata in `visual.stato_dati`). Config illeggibile: nessuna fonte si dice spenta."""
        blocco = CAPABILITY_DEI_PANNELLI.get(chiave)
        if not blocco:
            return False
        try:
            return blocco not in self.capability_attive()
        except OSError:
            return False

    def _pannello(self, c, letture) -> dict:
        readings = [r.as_dict(self.config.stale_after_seconds) for r in letture]
        pannello = {
            "key": c.key,
            "titolo": c.titolo,
            "descrizione": c.descrizione,
            "source": c.source,
            # Osservabile se ALMENO una lettura lo e'. Fail-open in lettura.
            "observable": any(r["available"] for r in readings),
            "readings": readings,
        }
        # Spenta per scelta, non guasta: lo dice il pannello stesso, cosi' la Panoramica, la riga
        # di testata e l'annuncio contano come il settore Stato dei dati (TSK-1250, finding 5').
        if not pannello["observable"] and self._spenta_da_config(c.key):
            pannello["spento"] = True
        return pannello

    def _istanza(self, factory):
        """Il collettore di questa plancia per `factory`: uno solo, tenuto vivo fra le letture.

        Costruirne uno nuovo a ogni lettura buttava le sue cache d'istanza (la lettura per offset
        del flusso, i transcript gia' letti dei sub-agenti). Le cache restano in memoria del
        processo e si invalidano per impronta del file, non a tempo: vedi i singoli collettori.
        """
        with self._lock:
            istanza = self._istanze.get(factory)
            if istanza is None:
                istanza = self._istanze[factory] = factory(self.root)
            return istanza

    def observe(self) -> dict:
        """Legge tutte le fonti IN PARALLELO, ciascuna con la propria scadenza.

        Sequenziale era sbagliato in modo non ovvio: `visual.collectors.tokens` lancia
        un sottoprocesso, e finche' quello non rispondeva la pagina restava vuota —
        tutti e quattro i riquadri fermi per colpa di uno. «Un collettore rotto non
        abbatte gli altri» (US-281 AC3) vale anche quando il guasto e' la lentezza.
        """
        collettori = [self._istanza(factory) for factory in _collectors()]
        inizio = time.monotonic()

        # Le fonti costose non si rileggono a ogni ciclo: si serve l'ultima lettura
        # riuscita, con la sua eta' vera. Mentirebbe solo se `Reading` non portasse
        # `observed_at` — e lo porta, quindi la vista la marca stantia da sola.
        #
        # Una lettura che sfora la scadenza non si butta: resta in volo e, quando finisce,
        # aggiorna la cache da se' (`_conclusa`). Scartarla significherebbe ripagarla ogni
        # volta e non mostrarla mai — che e' esattamente come si comportava il ledger dei
        # token: lento a intermittenza, quindi «non osservabile» a intermittenza.
        lavori = []
        for c in collettori:
            with self._lock:
                in_volo = self._pendenti.get(c.key)
                noto = self._esito_non_disponibile.get(c.key) or self._cache.get(c.key)
                valida = self._valida(c, noto)
            if in_volo is not None and in_volo.done():
                lavori.append((c, in_volo))       # finita, esito non ancora registrato
            elif in_volo is not None or valida:
                lavori.append((c, None))          # gia' in volo: non se ne avvia un'altra
            else:
                lavori.append((c, self._leggi(c)))

        panels: list[dict] = []
        for collector, lavoro in lavori:                      # ordine = ordine dei collettori
            # Nessun valore noto e una lettura in volo: la fonte e' «in lettura», e il server
            # dice da quanto (TSK-1250 D4). Riconoscerlo dal testo della ragione era fragile.
            in_volo = False
            if lavoro is None:
                noto = self._noto(collector.key)
                in_volo = noto is None
                letture = noto or [Reading.unavailable(
                    collector.key, collector.source,
                    "prima lettura in corso: il valore comparirà al prossimo aggiornamento")]
            else:
                # Scadenza INDIVIDUALE, misurata dall'inizio comune: un collettore
                # paziente non impone la propria attesa agli altri. Con la scadenza
                # condivisa, una fonte da 0,5 s aspettava i 4 s del vicino piu' lento.
                resta = max(0.0, inizio + collector.deadline_seconds - time.monotonic())
                try:
                    letture = lavoro.result(timeout=resta)
                except concurrent.futures.TimeoutError:
                    noto = self._noto(collector.key)
                    in_volo = noto is None
                    letture = noto or [Reading.unavailable(
                        collector.key, collector.source,
                        f"lettura in corso da oltre {collector.deadline_seconds:.1f}s: "
                        f"comparirà al prossimo aggiornamento")]
            pannello = self._pannello(collector, letture)
            if in_volo:
                pannello.update(in_lettura=True, in_lettura_da_s=self._in_volo_da(collector.key))
            panels.append(pannello)
        return {
            "identity": self.identity(),
            "panels": panels,
            "turn": self.channel.snapshot(),
            "scrittura": {**self.submitter.stato(),
                          "azioni": self.submitter.azioni(self.capability_attive()),
                          "comandi": self.submitter.azioni(self.capability_attive(), tutte=True)},
            "concorrenza": self.concorrenza(),
            "voce": self.voce.stato().as_dict(),
            "observed_at": datetime.now(timezone.utc).isoformat(),
        }

    # ── canale push (SSE): iscritti, invalidazione, cornice ────────────────────────────
    #
    # Il canale NON chiama `observe()`: `observe()` attende fino alla scadenza di ciascun
    # collettore, e il coordinamento a freddo ne impiega sette volte tanto. Qui nessuna
    # risposta attende una lettura. Lo stato iniziale si compone da cio' che c'e' (cache o
    # «lettura in corso» con la sua ragione), e ogni riquadro parte da solo, come messaggio
    # a se', appena la sua lettura finisce. Il collettore lento non trattiene gli altri.

    def iscrivi(self, massimo: int, coda_max: int = 256):
        """Un client del canale. `None` se gli iscritti sono gia' `massimo`.

        Il primo iscritto accende l'osservatore delle fonti; l'ultimo che esce lo spegne:
        senza nessuno che guardi, la plancia non spende nulla per accorgersi dei cambi.
        """
        with self._lock:
            if len(self._iscritti) >= massimo:
                return None
            iscritto = Iscritto(queue.Queue(maxsize=coda_max))
            self._iscritti.append(iscritto)
            if self._osservatore is None:
                self._osservatore = Osservatore(fonti_predefinite(self.root),
                                                su_cambio=self._invalida,
                                                ad_ogni_giro=self._giro)
                self._contorno_firma = None
                self._osservatore.avvia()
        return iscritto

    def disiscrivi(self, iscritto) -> None:
        with self._lock:
            # Non `list.remove`: il divieto di scrittura sull'AST lo legge per nome.
            self._iscritti = [i for i in self._iscritti if i is not iscritto]
            spento = None
            if not self._iscritti and self._osservatore is not None:
                # Gli sporchi restano: `observe()` li rilegge alla prossima richiesta.
                spento, self._osservatore = self._osservatore, None
        if spento is not None:
            spento.ferma()

    @property
    def iscritti(self) -> int:
        with self._lock:
            return len(self._iscritti)

    def stato_osservatore(self) -> list:
        osservatore = self._osservatore
        return osservatore.stato() if osservatore is not None else []

    def _invalida(self, chiavi: set, causa: str) -> None:
        with self._lock:
            for chiave in chiavi:
                if chiave == CONTORNO:
                    self._contorno_cache["_sporca"] = True
                else:
                    self._sporchi.setdefault(chiave, causa)
        self._lancia_sporchi()

    def _soglia_tempo(self, c, osservati: set) -> float:
        """Dopo quanto un collettore si rilegge anche senza alcun cambio delle sue fonti.

        Osservato: solo l'evento, salvo che la lettura invecchi da se' (`DIPENDONO_DAL_TEMPO`,
        che tengono `refresh_seconds` come tetto, o il passo del vecchio polling se e' 0).
        Non osservato (un collettore senza fonte dichiarata in `visual.invalidazione`): il suo
        `refresh_seconds`, o il passo del vecchio polling, perche' altrimenti non si
        rileggerebbe mai.
        """
        if c.key in osservati and c.key not in DIPENDONO_DAL_TEMPO:
            return float("inf")
        return c.refresh_seconds or RILETTURA_NON_OSSERVATI_S

    def _giro(self) -> None:
        """Chiamato dall'osservatore a ogni passo: scadenze per tempo, riletture rinviate,
        cornice dello stato."""
        osservatore = self._osservatore
        osservati = osservatore.osservati if osservatore is not None else set()
        with self._lock:
            for factory in _collectors():
                chiave = factory.key
                if chiave in self._pendenti or chiave in self._sporchi:
                    continue
                ultime = self._ultime.get(chiave)
                if ultime is None:
                    self._sporchi[chiave] = "prima lettura"
                elif ultime[0].age_seconds() >= self._soglia_tempo(factory, osservati):
                    self._sporchi[chiave] = "lettura scaduta per tempo"
        self._lancia_sporchi()
        adesso = time.monotonic()
        if adesso - self._contorno_a >= PASSO_CONTORNO_S:
            self._contorno_a = adesso
            contorno = self.contorno()
            firma = json.dumps(_senza_volatili(contorno), sort_keys=True, default=str)
            if firma != self._contorno_firma:
                # Anche il primo: lo stato iniziale puo' essere partito con la concorrenza
                # ancora «in lettura». Un `contorno` uguale a quello gia' visto costa poco.
                self._contorno_firma = firma
                self._pubblica("contorno", contorno)

    def _lancia_sporchi(self) -> None:
        """Rilegge i collettori sporchi che non hanno gia' una lettura in volo, rispettando
        l'intervallo minimo fra due riletture (`RILETTURA_MINIMA_S`)."""
        adesso = time.monotonic()
        # Scelta e avvio sotto lo stesso lock: lo chiamano l'osservatore e i lettori che
        # finiscono, e fra la scelta e l'avvio un altro thread lancerebbe la stessa lettura.
        with self._lock:
            for factory in _collectors():
                chiave = factory.key
                if chiave not in self._sporchi or chiave in self._pendenti:
                    continue
                if adesso - self._avviata_a.get(chiave, -1e9) < RILETTURA_MINIMA_S.get(chiave, 0.0):
                    continue                   # rinviata: la lancia un giro successivo
                self._leggi(self._istanza(factory))

    def contorno(self) -> dict:
        """Cio' che sta attorno ai riquadri: turno, scrittura, concorrenza, voce.

        Turno, scrittura e voce sono in memoria. Le capability leggono la config (~10 ms):
        si rileggono in linea quando la cache e' invalidata. La concorrenza no: legge il
        registro delle sessioni, e sotto carico ne sono stati misurati 1,3-3,9 s. Non sta nel
        percorso critico: finche' non c'e' un valore dichiara «lettura in corso», e il valore
        arriva come `contorno` appena pronto. Una cache scaduta (cambio della config o del
        registro, o `TETTO_CONTORNO_S`) continua a servire il valore vecchio, con la sua eta',
        mentre quello nuovo si calcola.
        """
        with self._lock:
            cache = self._contorno_cache
            scaduta = time.monotonic() - cache.get("_a", 0.0) > TETTO_CONTORNO_S or cache.get("_sporca")
            capability = None if scaduta else cache.get("capability")
            concorrenza = cache.get("concorrenza")
        if capability is None:
            capability = self.capability_attive()
            with self._lock:
                self._contorno_cache["capability"] = capability
        if scaduta or concorrenza is None:
            self._calcola_concorrenza()
        if concorrenza is None:
            concorrenza = {"altre_sessioni": None, "osservabile": False, "arbitra": False,
                           "in_lettura": True,
                           "ragione": "lettura del registro sessioni in corso: arriva appena pronta"}
        return {
            "turn": self.channel.snapshot(),
            "scrittura": {**self.submitter.stato(), "azioni": self.submitter.azioni(capability),
                          "comandi": self.submitter.azioni(capability, tutte=True)},
            "concorrenza": concorrenza,
            "voce": self.voce.stato().as_dict(),
            "observed_at": datetime.now(timezone.utc).isoformat(),
        }

    def _calcola_concorrenza(self) -> None:
        with self._lock:
            if self._concorrenza_in_volo is not None:
                return
            self._contorno_cache["_sporca"] = False
            self._contorno_cache["_a"] = time.monotonic()
            self._concorrenza_in_volo = self._pool.submit(self.concorrenza)
        self._concorrenza_in_volo.add_done_callback(self._concorrenza_pronta)

    def _concorrenza_pronta(self, lavoro) -> None:
        try:
            valore = lavoro.result()
        except Exception as problema:  # noqa: BLE001
            valore = {"altre_sessioni": None, "osservabile": False, "arbitra": False,
                      "ragione": f"{type(problema).__name__}: {problema}"}
        with self._lock:
            self._concorrenza_in_volo = None
            self._contorno_cache["concorrenza"] = valore
        # Il `_giro` successivo confronta la firma e pubblica il `contorno` se e' cambiato.

    def pannelli_senza_attesa(self) -> list:
        """I pannelli come all'ultima lettura di ogni fonte, SENZA attendere alcuna lettura: la
        semantica di `/api/stato-dati` (TSK-1250, decisione del coordinamento del 2026-11-27).

        Rispetto a `observe()`: stesso esito noto per fonte (`_noto`, il piu' recente fra guasto e
        lettura riuscita, TSK-1146), ma nessuna attesa della scadenza e nessuna rilettura di una
        fonte gia' nota (la rinfrescano `/api/state` e il canale; l'eta' resta vera, quindi una
        fonte vecchia si dice stantia). Cosa cambia per una fonte MAI letta: `observe()` avviava la
        lettura e la attendeva fino alla sua scadenza, e poteva rispondere col valore; qui la
        lettura si avvia e la risposta e' subito «in lettura», con `in_lettura_da_s` dall'avvio. Il
        valore arriva alla resa successiva.

        Rispetto a `istantanea()`: quella serve la cache prima di un guasto piu' recente (va bene
        per lo stato iniziale del canale, non per dire lo stato di una fonte)."""
        panels = []
        for factory in _collectors():
            c = self._istanza(factory)
            noto = self._noto(c.key)
            with self._lock:
                in_volo = c.key in self._pendenti
            if noto is None and not in_volo:
                self._leggi(c)
            letture = noto or [Reading.unavailable(
                c.key, c.source, "prima lettura in corso: il valore comparirà al prossimo aggiornamento")]
            pannello = self._pannello(c, letture)
            if noto is None:
                pannello.update(in_lettura=True, in_lettura_da_s=self._in_volo_da(c.key))
            panels.append(pannello)
        return panels

    def istantanea(self) -> dict:
        """Lo stato completo, nella forma di `/api/state`, SENZA attendere alcuna lettura.

        Ogni riquadro porta in piu' `in_lettura`: vero se una lettura e' in volo o non c'e'
        ancora nessun valore. Un riquadro mai letto dichiara «lettura in corso» con la sua
        ragione e arriva come messaggio a se' appena pronto.
        """
        panels = []
        for factory in _collectors():
            c = self._istanza(factory)
            with self._lock:
                letture = self._cache.get(c.key) or self._ultime.get(c.key)
                in_volo = c.key in self._pendenti or c.key in self._sporchi
            if letture is None:
                letture = [Reading.unavailable(
                    c.key, c.source, "lettura in corso: il valore arriva appena pronto")]
                in_volo = True
            pannello = self._pannello(c, letture)
            pannello["in_lettura"] = in_volo
            if in_volo and not pannello["observable"]:
                pannello["in_lettura_da_s"] = self._in_volo_da(c.key)
            panels.append(pannello)
        return {"identity": self.identity(), "panels": panels, **self.contorno()}

    def _pubblica(self, tipo: str, dati: dict) -> None:
        with self._lock:
            self._sequenza += 1
            messaggio = (tipo, self._sequenza, dati)
            for iscritto in list(self._iscritti):
                try:
                    iscritto.coda.put_nowait(messaggio)
                except queue.Full:
                    # Un client che non legge non deve far crescere la memoria senza limite:
                    # lo si chiude, e lui si riconnette ricevendo lo stato intero.
                    iscritto.traboccato = True

    def in_lettura(self) -> list:
        with self._lock:
            return sorted(set(self._pendenti) | set(self._sporchi))


class Iscritto:
    """Un client del canale: la sua coda e il segnale che non sta tenendo il passo."""

    def __init__(self, coda: "queue.Queue") -> None:
        self.coda = coda
        self.traboccato = False


#: Ogni quanto si rilegge per tempo un collettore senza `refresh_seconds` che non ha fonti
#: osservate o la cui lettura invecchia da se'. E' il passo del vecchio polling.
RILETTURA_NON_OSSERVATI_S = 5.0
#: Ogni quanto si confronta la cornice dello stato (turno, scrittura, voce): sono in memoria.
PASSO_CONTORNO_S = 0.25
#: Tetto della cache di capability e concorrenza, anche senza alcun cambio di file.
TETTO_CONTORNO_S = 10.0
#: Campi che cambiano a ogni lettura e da soli non fanno di un contorno un contorno nuovo.
_VOLATILI = {"observed_at", "da_secondi", "eta_osservazione_s", "age_minutes"}


def _senza_volatili(valore):
    if isinstance(valore, dict):
        return {k: _senza_volatili(v) for k, v in valore.items() if k not in _VOLATILI}
    if isinstance(valore, list):
        return [_senza_volatili(v) for v in valore]
    return valore
