# Deployment

Pattern consigliati per eseguire AI DLP Proxy in produzione.

## Docker Compose

L'immagine Docker utilizza un build **multi-stage** basato su `python:3.12-slim` (digest fissato), gira come utente non-root (`appuser`), include `dumb-init` e un `HEALTHCHECK` nativo su `http://aidlp/_health`.

```yaml
services:
  aidlp:
    build: .
    restart: unless-stopped
    ports:
      - "127.0.0.1:8080:8080"
      - "127.0.0.1:9090:9090"
    volumes:
      - ./config.yaml:/app/config.yaml:ro
      - ./terms.txt:/app/terms.txt
      # Persistenza della CA di mitmproxy (il container gira come appuser, NON root).
      - ./certs:/home/appuser/.mitmproxy
    environment:
      - AIDLP_DLP__SECRETS_PROVIDER__VAULT__TOKEN=${VAULT_TOKEN}
      - AIDLP_PROXY__HOST=0.0.0.0
      - AIDLP_PROXY__METRICS_HOST=0.0.0.0
      - AIDLP_PROXY__AUTH_TOKEN=${AIDLP_PROXY_AUTH_TOKEN:?imposta un segreto}
```

::: danger Il proxy non rilancia traffico anonimo su interfacce di rete
Dalla versione `3.0.0`, `proxy.host` e `proxy.metrics_host` ascoltano su `127.0.0.1` di default. Esporre su `0.0.0.0` senza `proxy.auth_token` fa fallire l'avvio del processo. I client autenticati inviano `Proxy-Authorization: Bearer <token>` (oppure `Basic base64(utente:<token>)`), che viene rimosso prima dell'inoltro upstream. I probe locali HTTP (`http://aidlp/_health`, `http://aidlp.local/_health` o loopback) restano accessibili senza credenziali per gli healthcheck del container.
:::

## Alta disponibilità e Kubernetes

Un singolo container inline fallisce **closed** a livello di rete se il processo si ferma. In produzione esegui più repliche dietro un load balancer condividendo la stessa directory CA (`/home/appuser/.mitmproxy`), così tutti i client si fidano della stessa CA su qualsiasi replica.

## Durevolezza di `terms.txt`

`aidlp add-term` crea sempre uno snapshot in `terms.txt.bak`, scrive su file temporaneo, esegue `fsync` e rinomina atomicamente. Per ripristinare lo stato precedente:

```bash
cp terms.txt.bak terms.txt
```

Il poller rilegge il file automaticamente entro `dlp.reload_interval` secondi (default `60`).

## Integrazione HashiCorp Vault

1. Abilita il motore KV v2:
   ```bash
   vault secrets enable -path=aidlp kv-v2
   ```
2. Scrivi i termini sensibili:
   ```bash
   vault kv put aidlp/terms term1="progetto_riservato" term2="api_key_123"
   ```
3. Configura `config.yaml`:
   ```yaml
   dlp:
     secrets_provider:
       type: "vault"
       vault:
         url: "https://vault.internal:8200"
         path: "aidlp/terms"
         timeout: 10.0
   ```
   Passa il token tramite variabile d'ambiente `AIDLP_DLP__SECRETS_PROVIDER__VAULT__TOKEN`.
