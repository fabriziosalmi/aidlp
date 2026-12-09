# Metriche Prometheus

AI DLP Proxy espone le metriche Prometheus su `http://127.0.0.1:9090/metrics` (configurabile via `proxy.metrics_host` e `proxy.metrics_port`). Lo stack `docker-compose.yml` include datasource Prometheus e una dashboard Grafana da 12 pannelli già configurata.

## Metriche di traffico

| Metrica | Tipo | Label | Descrizione |
| :--- | :--- | :--- | :--- |
| `dlp_flows_seen_total` | Counter | — | Ogni richiesta vista dal proxy, ispezionata o meno. |
| `dlp_requests_total` | Counter | — | Richieste entrate nella pipeline DLP. |
| `dlp_redacted_total` | Counter | — | Richieste con almeno uno span redatto. |
| `dlp_pii_detected_total` | Counter | `type` | Entità PII rilevate per tipo Presidio (`PERSON`, `EMAIL_ADDRESS`, ecc.). |
| `dlp_active_connections` | Gauge | — | Richieste attualmente in elaborazione. |
| `dlp_latency_seconds` | Histogram | — | Tempo speso nell'ispezione DLP (bucket da `5ms` a `10s`). |
| `dlp_token_usage_total` | Counter | `direction` | Stima token `input` e `output`. |

## Salute dei termini e del pool ML

| Metrica | Tipo | Label | Descrizione |
| :--- | :--- | :--- | :--- |
| `dlp_term_reload_failures_total` | Counter | `source` | Fallimenti nel ricaricamento da `file` o `vault`. |
| `dlp_terms_last_reload_success_timestamp_seconds` | Gauge | — | Timestamp Unix dell'ultimo caricamento riuscito (alert su età). |
| `dlp_term_poller_alive` | Gauge | — | `1` se il poller è attivo, `0` se interrotto. |
| `dlp_vault_breaker_state` | Gauge | — | Stato del circuit breaker Vault (`0` closed, `1` half-open, `2` open). |
| `dlp_ml_workers_alive` | Gauge | — | Worker ML attualmente attivi. |
| `dlp_ml_worker_restarts_total` | Counter | — | Worker riciclati dal watchdog dopo superamento del limite. |
| `dlp_ml_degraded_total` | Counter | — | Richieste degradate a solo-statico su timeout ML. |

## Endpoint `/_health`

Le richieste HTTP locali (`http://aidlp/_health`, `http://aidlp.local/_health` o loopback) restituiscono `200` se tutti i sottosistemi sono sani oppure `503` in caso di degrado (termini non caricati o scaduti, circuit breaker Vault aperto, worker ML o poller fermi), senza richiedere `Proxy-Authorization`.
