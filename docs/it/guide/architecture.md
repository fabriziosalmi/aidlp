# Architettura

AI DLP Proxy è un gateway asincrono ad alte prestazioni progettato per filtrare il traffico in uscita verso provider LLM esterni senza bloccare l'event loop del proxy.

## Architettura di sistema

![Architettura di sistema AI DLP Proxy](/assets/aidlp-architecture.svg)

## Pipeline di redazione dual-pass

![Pipeline di redazione dual-pass su testo intatto](/assets/aidlp-redaction-pipeline.svg)

## Componenti principali

### 1. Proxy Core (`mitmproxy`)
La base è `mitmproxy`, che gestisce la terminazione TLS 1.2+, la verifica constant-time di `Proxy-Authorization` (rimuovendo l'header prima dell'inoltro), i probe locali `/_health` vincolati agli host locali e il filtro deny-list per i media binari (un body dichiarato binario viene saltato solo se non è UTF-8 valido).

### 2. Motore DLP e coda asincrona
Il motore usa una `asyncio.Queue` limitata (`maxsize=1000`) e un pool fisso di worker persistenti in background (default 4) supervisionati da un watchdog che ricicla i worker bloccati oltre il limite massimo:
- **Analisi statica**: `FlashText` estrae gli span in microsecondi da un trie sostituito atomicamente.
- **Analisi ML**: `Microsoft Presidio` con SpaCy (`en_core_web_sm`) viene eseguito dai worker senza bloccare l'event loop principale.

### 3. Attraversamento JSON AST-Safe
Per i payload `application/json`, il proxy deserializza il documento e applica l'estrazione ricorsivamente **solo ai valori stringa**, preservando chiavi, numeri e integrità strutturale del JSON (evitando errori `400 Bad Request` dalle API LLM).

### 4. Estrazione su testo intatto e fusione degli span
Entrambi i passaggi leggono la **stringa originale intatta**: l'estrazione statica non riscrive mai il testo prima che SpaCy lo analizzi, mantenendo intatta la finestra di contesto NLP. Gli span estratti da entrambi i passaggi vengono fusi in `O(N log N)` e sostituiti in un unico passaggio sinistra-destra.

### 5. Ricaricamento atomico dei segreti
Un task `_term_poller` interroga HashiCorp Vault (con circuit breaker `pybreaker` e timeout) o `terms.txt` (controllo `mtime`/`size`) ogni 60 secondi e applica uno **swap atomico del riferimento** senza lock sul percorso delle richieste.

### 6. Sicurezza Fail-Closed
In caso di errore del motore o timeout ML, il proxy risponde con un JSON `500` strutturato (`{"error": {"message": "DLP Policy Violation"}}`) invece di inoltrare dati non ispezionati.

## Perimetro di ispezione (solo outbound)

`aidlp` è un controllo DLP **egress (solo richieste in uscita)**. `DLPAddon.response()` è intenzionalmente una no-op: le risposte degli LLM non vengono ispezionate per preservare lo streaming SSE/chunked senza buffering in memoria.

Cosa viene ispezionato:

- I valori stringa dei body JSON, e gli altri body come testo. Un body dichiarato come media binario viene saltato solo se non è UTF-8 valido.
- I valori della query string.

Cosa **non** viene ispezionato e arriva all'upstream così com'è:

- Le risposte dell'upstream.
- Il path dell'URL: `/v1/<segreto>` viene inoltrato invariato.
- Gli header della richiesta, compresi quelli personalizzati.
- Le chiavi degli oggetti JSON: vengono redatti solo i valori stringa.
- I messaggi WebSocket: l'addon non implementa alcun hook WebSocket.
- I metadati contenuti in body binari veri (per esempio un chunk di testo di un PNG).
