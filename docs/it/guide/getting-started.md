# Avvio rapido

## Prerequisiti

- Python `>=3.12,<3.15` e [Poetry](https://python-poetry.org/) (per esecuzione locale)
- Docker con Compose v2 (consigliato per ambienti containerizzati)

## Docker Compose (Consigliato)

`docker-compose.yml` espone tutte le porte solo su `127.0.0.1`, include un `HEALTHCHECK` nativo e pre-configura Prometheus e Grafana (dashboard da 12 pannelli). Il compose rifiuta l'avvio finché `AIDLP_PROXY_AUTH_TOKEN` e `GF_SECURITY_ADMIN_PASSWORD` non sono impostati.

1. **Configura i segreti**:
   ```bash
   cp .env.example .env
   # Modifica .env impostando AIDLP_PROXY_AUTH_TOKEN e GF_SECURITY_ADMIN_PASSWORD
   ```

2. **Compila e avvia lo stack**:
   ```bash
   docker compose up --build -d
   ```

3. **Verifica lo stato del proxy** (nessuna credenziale richiesta sul probe locale HTTP `/_health`):
   ```bash
   curl -s -x http://127.0.0.1:8080 http://aidlp/_health
   ```

4. **Invia una richiesta di test attraverso il proxy**:
   ```bash
   source .env
   curl -x http://127.0.0.1:8080 \
        --proxy-header "Proxy-Authorization: Bearer $AIDLP_PROXY_AUTH_TOKEN" \
        -H "Content-Type: application/json" \
        -d '{"prompt": "My password is super_secret_token and my name is John Doe"}' \
        http://httpbin.org/post
   ```

## Installazione locale (Poetry)

1. **Clona il repository**:
   ```bash
   git clone https://github.com/fabriziosalmi/aidlp.git
   cd aidlp
   ```

2. **Installa le dipendenze**:
   ```bash
   poetry install
   poetry run pip install --no-deps \
     https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl
   ```

   ::: tip Perché `--no-deps`?
   Il wheel del modello SpaCy dichiara `spacy<3.8`: eseguire `spacy download` senza `--no-deps` farebbe il downgrade di `spacy` e `typer` fuori dai vincoli di `pyproject.toml`.
   :::

3. **Avvia il proxy**:
   ```bash
   poetry run aidlp start --port 8080
   ```

   Il proxy ascolta di default su `127.0.0.1:8080` (traffico) e `127.0.0.1:9090` (metriche Prometheus).
