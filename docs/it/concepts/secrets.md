# Gestione dei segreti

Il proxy utilizza una lista di termini statici (nomi in codice, chiavi API, token interni) da redigere istantaneamente tramite FlashText. I termini possono essere gestiti da file locale o da HashiCorp Vault.

## Provider File (Default)

```yaml
dlp:
  static_terms_file: "terms.txt"
  reload_interval: 60.0
  secrets_provider:
    type: "file"
```

Inserisci un termine per riga in `terms.txt`. Il poller verifica `mtime` e dimensione ogni `reload_interval` secondi e ricostruisce il trie solo quando il file cambia. Per aggiungere termini da CLI in modo atomico (con backup automatico `terms.txt.bak`):

```bash
poetry run aidlp add-term "mio_segreto_interno"
```

## HashiCorp Vault (KV v2)

Per ambienti enterprise, `aidlp` legge dinamicamente i segreti da Vault con protezione tramite circuit breaker (`pybreaker`) e timeout HTTP configurabile (`vault.timeout`, default `10.0s`). In caso di indisponibilità di Vault, il proxy mantiene l'ultimo set valido conosciuto e segnala il degrado sia su Prometheus sia su `/_health`.

```yaml
dlp:
  secrets_provider:
    type: "vault"
    vault:
      url: "https://vault.internal:8200"
      path: "aidlp/terms"
      timeout: 10.0
```

Imposta il token tramite variabile d'ambiente `AIDLP_DLP__SECRETS_PROVIDER__VAULT__TOKEN` (oppure `VAULT_TOKEN`) evitando di scriverlo in `config.yaml`.
