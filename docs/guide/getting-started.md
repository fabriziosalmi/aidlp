# Getting Started

## Prerequisites

- Python `>=3.12,<3.15` and [Poetry](https://python-poetry.org/) (for local runs)
- Docker with Compose v2 (recommended for containerized deployments)

## Docker Compose (Recommended)

`docker-compose.yml` publishes all ports to `127.0.0.1` only and refuses to start until both `AIDLP_PROXY_AUTH_TOKEN` and `GF_SECURITY_ADMIN_PASSWORD` are set.

1. **Configure secrets**:
   ```bash
   cp .env.example .env
   # Edit .env and set AIDLP_PROXY_AUTH_TOKEN and GF_SECURITY_ADMIN_PASSWORD
   ```

2. **Build and start the stack**:
   ```bash
   docker compose up --build -d
   ```

3. **Check proxy health** (no credentials required on local HTTP `/_health`):
   ```bash
   curl -s -x http://127.0.0.1:8080 http://aidlp/_health
   ```

4. **Send a test request through the proxy**:
   ```bash
   source .env
   curl -x http://127.0.0.1:8080 \
        --proxy-header "Proxy-Authorization: Bearer $AIDLP_PROXY_AUTH_TOKEN" \
        -H "Content-Type: application/json" \
        -d '{"prompt": "My password is super_secret_token and my name is John Doe"}' \
        http://httpbin.org/post
   ```

## Local Setup (Poetry)

1. **Clone the repository**:
   ```bash
   git clone https://github.com/fabriziosalmi/aidlp.git
   cd aidlp
   ```

2. **Install dependencies**:
   ```bash
   poetry install
   poetry run pip install --no-deps \
     https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl
   ```

   ::: tip Why `--no-deps`?
   The SpaCy model wheel declares `spacy<3.8`, so running `spacy download` without `--no-deps` downgrades `spacy` and `typer` outside the constraints in `pyproject.toml`.
   :::

3. **Start the proxy**:
   ```bash
   poetry run python src/cli.py start --port 8080
   ```

   The proxy listens on `127.0.0.1:8080` (traffic) and `127.0.0.1:9090` (Prometheus metrics) by default.
