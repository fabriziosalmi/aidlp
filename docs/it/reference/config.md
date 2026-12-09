# Riferimento configurazione

AI DLP Proxy si configura tramite `config.yaml` o variabili d'ambiente con prefisso `AIDLP_` (usando `__` per le chiavi annidate).

**Ordine di precedenza (dal più alto):** variabili d'ambiente (`AIDLP_`) > `config.yaml` > valori predefiniti. Le chiavi sconosciute all'interno delle sezioni vengono rifiutate all'avvio (`extra="forbid"`).

<ConfigGenerator />

## Sezione `proxy`

| Chiave | Tipo | Default | Descrizione |
| :--- | :--- | :--- | :--- |
| `port` | `int` | `8080` | Porta TCP del proxy HTTP/HTTPS. |
| `host` | `string` | `127.0.0.1` | Interfaccia di ascolto. Richiede `auth_token` se non-loopback. |
| `metrics_port` | `int` | `9090` | Porta del server metriche Prometheus. |
| `metrics_host` | `string` | `127.0.0.1` | Interfaccia delle metriche (separata da `host`). |
| `auth_token` | `string` | `null` | Segreto condiviso per `Proxy-Authorization` (`Bearer` o `Basic`). |
| `upstream_insecure` | `bool` | `false` | Disabilita verifica certificati TLS upstream. **Lascia `false`.** |

## Sezione `dlp`

| Chiave | Tipo | Default | Descrizione |
| :--- | :--- | :--- | :--- |
| `static_terms_file` | `string` | `terms.txt` | File termini statici (quando `secrets_provider.type` è `file`). |
| `ml_enabled` | `bool` | `true` | Abilita rilevamento PII tramite Microsoft Presidio / SpaCy. |
| `ml_threshold` | `float` | `0.5` | Soglia di confidenza `[0.0, 1.0]`. |
| `ml_timeout` | `float` | `30.0` | Timeout massimo in secondi per singola analisi ML. |
| `ml_workers` | `int` | `4` | Numero di worker ML nel pool asincrono (`1..64`). |
| `ml_queue_maxsize` | `int` | `1000` | Profondità massima della coda ML. |
| `reload_interval` | `float` | `60.0` | Frequenza di aggiornamento termini (file e Vault) in secondi. |
| `degrade_to_static_on_ml_timeout` | `bool` | `false` | Se `true`, su timeout ML inoltra con sola redazione statica (opt-in). |
| `nlp_model` | `string` | `en_core_web_sm` | Modello SpaCy (l'immagine Docker include solo `en_core_web_sm`). |
| `replacement_token` | `string` | `[REDACTED]` | Token sostitutivo applicato agli span rilevati. |
| `secrets_provider.type` | `string` | `file` | Sorgente termini: `file` oppure `vault`. |
| `secrets_provider.vault.url` | `string` | `http://localhost:8200` | URL del server HashiCorp Vault. |
| `secrets_provider.vault.path` | `string` | `aidlp/terms` | Percorso KV v2 dei termini. |
| `secrets_provider.vault.timeout` | `float` | `10.0` | Timeout HTTP verso Vault in secondi. |
