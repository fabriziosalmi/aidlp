# Motore di redazione

AI DLP Proxy utilizza un **motore di redazione dual-pass su testo intatto** progettato per preservare il contesto NLP, evitare la corruzione dei payload JSON e mantenere stabile l'event loop asincrono sotto carico.

## Come funziona

Entrambi gli estrattori leggono la **stringa originale intatta**, poi gli intervalli di caratteri vengono fusi e applicati in un solo passaggio:

### 1. Estrazione statica (FlashText)
- **Scopo**: rileva segreti noti (chiavi API, nomi di progetto riservati, token interni).
- **Sorgente**: `terms.txt` oppure HashiCorp Vault (ricaricamento atomico ogni 60s).
- **Prestazioni**: microsecondi, indipendente dal numero di termini.

### 2. Estrazione ML (Microsoft Presidio + SpaCy)
- **Scopo**: rileva PII contestuali (`PERSON`, `EMAIL_ADDRESS`, `PHONE_NUMBER`, `CREDIT_CARD`, ecc.).
- **Isolamento**: l'inferenza gira in un pool fisso di worker asincroni (`dlp.ml_workers: 4`, coda `asyncio.Queue` con `maxsize: 1000`) sorvegliato da un watchdog che ricicla eventuali worker bloccati.
- **Integrità del contesto**: leggendo la stringa originale non modificata, la finestra contestuale di SpaCy resta integra al 100%.

### 3. Fusione degli span e sostituzione
1. Gli span `(start, end, tipo)` prodotti dai due passaggi vengono ordinati e fusi in `O(N log N)`.
2. I segmenti tra gli span vengono copiati e uniti in un unico passaggio con `dlp.replacement_token` (default `[REDACTED]`).

![Pipeline di redazione dual-pass](/assets/aidlp-redaction-pipeline.svg)
