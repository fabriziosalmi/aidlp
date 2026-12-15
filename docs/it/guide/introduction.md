# Cos'è AI DLP Proxy?

AI DLP Proxy (`aidlp`) è un gateway HTTP/HTTPS di Data Loss Prevention progettato per posizionarsi tra le tue applicazioni, agenti o postazioni di sviluppo e i provider LLM esterni (come OpenAI, Anthropic o endpoint di inferenza interni).

## Perché usarlo?

Sviluppatori e workflow automatizzati inviano spesso chiavi API, dati personali (PII) di clienti o identificativi interni nei prompt verso gli LLM. `aidlp` intercetta le richieste in uscita e redige le informazioni sensibili *prima* che lascino la tua rete, preservando la validità dei payload JSON e applicando una policy fail-closed in caso di errore.

## Funzionalità principali

- **Estrazione Dual-Pass su Testo Intatto**: esegue regole statiche FlashText e NLP Microsoft Presidio / SpaCy sulla stringa originale non modificata, fonde gli span sovrapposti in `O(N log N)` e sostituisce `[REDACTED]` in un unico passaggio.
- **Attraversamento JSON AST-Safe**: redige solo i valori stringa nei body `application/json` senza alterare chiavi o tipi dello schema, e ispeziona anche le query string.
- **Ispezione HTTPS (TLS 1.2+)**: basato su `mitmproxy` con TLS 1.2+ minimo e verifica dei certificati TLS upstream abilitata di default.
- **Autenticato e Loopback-First**: ascolta su `127.0.0.1` di default sia per il proxy sia per le metriche; rifiuta di avviarsi su interfacce instradabili senza `proxy.auth_token`.
- **Hot-Reload Atomico (Vault e File)**: un poller in background ogni 60 secondi aggiorna i termini tramite swap atomico del riferimento, con circuit breaker su HashiCorp Vault e scritture durevoli con backup `terms.txt.bak` per file locali.
- **Osservabilità Enterprise**: metriche Prometheus su `127.0.0.1:9090`, log JSON strutturati con `X-Request-ID` e probe `/_health` JSON sullo stato reale.

## Perimetro di ispezione (solo traffico in uscita)

`aidlp` ispeziona **esclusivamente le richieste in uscita** (body e query string inviate ai provider LLM). Le risposte restituite dall'LLM transitano senza buffering né ispezione: `aidlp` è un controllo DLP egress, non un filtro di contenuto sulle risposte. Non vengono ispezionati nemmeno il path dell'URL, gli header della richiesta, le chiavi JSON e i messaggi WebSocket; vedi [Architettura](./architecture.md#perimetro-di-ispezione-solo-outbound).
