<p align="center">
  <img src="docs/public/assets/aidlp-hero.svg" alt="AI DLP Proxy: Real-time Data Loss Prevention for outbound LLM traffic" width="100%">
</p>

<p align="center">
  <a href="https://github.com/fabriziosalmi/aidlp/actions/workflows/ci.yml"><img src="https://github.com/fabriziosalmi/aidlp/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://github.com/fabriziosalmi/aidlp/actions/workflows/docker-publish.yml"><img src="https://github.com/fabriziosalmi/aidlp/actions/workflows/docker-publish.yml/badge.svg" alt="Docker"></a>
  <a href="https://fabriziosalmi.github.io/aidlp/"><img src="https://img.shields.io/badge/docs-github%20pages-0d9488.svg" alt="Documentation"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-334155.svg" alt="MIT License"></a>
  <img src="https://img.shields.io/badge/python-3.12%2B-334155.svg" alt="Python 3.12+">
</p>

**AI DLP Proxy (`aidlp`)** is an HTTP/HTTPS Data Loss Prevention gateway built on `mitmproxy`, `FlashText`, and `Microsoft Presidio`. It intercepts outbound requests to LLM providers (such as OpenAI, Anthropic, or internal inference endpoints), redacts secrets and PII in real time without corrupting JSON schemas, and fails closed on engine errors.

Full documentation and interactive guides live at **[fabriziosalmi.github.io/aidlp](https://fabriziosalmi.github.io/aidlp/)**.

---

> [!IMPORTANT]
> **Security defaults since 2.0.0 and 3.0.0**
> - **Authenticated & loopback-first (3.0.0+):** `proxy.host` and `proxy.metrics_host` default to `127.0.0.1`. Binding a routable interface without `proxy.auth_token` causes startup to abort rather than run an open relay. With a token configured, callers send `Proxy-Authorization: Bearer <token>` (or `Basic base64(user:<token>)`), which is verified in constant time and stripped before forwarding. `/_health` remains unauthenticated for container probes.
> - **Upstream TLS verified by default (2.0.0+):** `proxy.ssl_bump` is deprecated and inert. Upstream server certificates are verified by default (TLS 1.2+ minimum). To reach a private CA or test endpoint without trusting its CA on the host, opt in explicitly with `proxy.upstream_insecure: true` or `--upstream-insecure`.
> - **Strict config & JSON health (4.0.0+):** Unknown keys inside config sections are rejected at startup (`extra="forbid"`), and `GET /_health` returns structured JSON (`200` healthy, `503` degraded).

---

## Architecture

`aidlp` terminates and inspects outbound HTTP/HTTPS traffic with `mitmproxy` (`src/proxy_core.py`) and delegates text analysis to `DLPEngine` (`src/dlp_engine.py`).

<p align="center">
  <img src="docs/public/assets/aidlp-architecture.svg" alt="AI DLP Proxy system architecture" width="100%">
</p>

### Pristine Dual-Pass Redaction

Replacing static keywords before running NLP corrupts the surrounding context that SpaCy needs to recognize entities, while naive string replacement on raw JSON can break object keys (such as `"model"`) and trigger `400 Bad Request` errors upstream.

Instead, `aidlp` processes every inspectable payload in four deterministic steps:

<p align="center">
  <img src="docs/public/assets/aidlp-redaction-pipeline.svg" alt="AI DLP Proxy pristine dual-pass redaction pipeline" width="100%">
</p>

1. **Deny-list binary filter & JSON AST walk:** A body declared as a binary media type (`image/*`, `audio/*`, `video/*`, `font/*`, PDF, archives) is skipped only when it is not valid UTF-8, so a text body sent under a binary `Content-Type` is still inspected; unknown or omitted content types are inspected. For `application/json`, `aidlp` traverses the parsed tree recursively and redacts string values only. Query strings are inspected as well.
2. **Pristine dual-pass extraction:** Both FlashText (static rules) and Microsoft Presidio / SpaCy (ML NER) read the exact unmodified string. Within a single request the two passes run sequentially (microseconds for FlashText, milliseconds for ML); across concurrent requests, ML inference runs inside a bounded `asyncio.Queue` worker pool (`ml_workers: 4`, `ml_queue_maxsize: 1000`) guarded by a watchdog that recycles stuck workers.
3. **O(N log N) span merge:** Extracted spans `(start, end, type)` from both passes are sorted and collapsed into disjoint ranges.
4. **Single-pass substitution:** Segments between spans are copied and joined once with `dlp.replacement_token` (default `[REDACTED]`). Any unhandled failure or ML timeout fails closed with HTTP `500` and `{"error": {"message": "DLP Policy Violation"}}`.

> [!NOTE]
> **Inspection boundary (outbound only):** `aidlp` is an egress DLP proxy. It inspects outbound HTTP/HTTPS request bodies and query strings before they leave your network; upstream LLM responses are **not** scanned (`DLPAddon.response()` is intentionally a no-op). If an upstream model echoes or generates sensitive data in its reply, it passes through unmodified. The URL path, request headers, JSON object keys, WebSocket messages and metadata inside genuine binary bodies are not inspected either.

---

## Core Capabilities

| Capability | Implementation | Default / Behavior |
| :--- | :--- | :--- |
| **Hybrid Detection** | FlashText trie + Presidio / SpaCy (`en_core_web_sm`) | Both read pristine input; `ml_threshold: 0.5` |
| **Bounded ML Pool** | `asyncio.Queue` + persistent worker tasks + watchdog | `ml_workers: 4`, `ml_queue_maxsize: 1000`, `ml_timeout: 30.0s` |
| **Atomic Hot-Reload** | Background poller swapping `KeywordProcessor` reference | `reload_interval: 60.0s`; HashiCorp Vault (`pybreaker` + `timeout: 10.0s`) or `terms.txt` (`mtime`/`size`) |
| **Durable Term Writes** | `aidlp add-term` snapshots `terms.txt.bak`, `fsync` + atomic rename | Rejects entries > 512 chars or containing control characters |
| **Fail-Closed Policy** | Structured JSON `500` on engine error or timeout | `degrade_to_static_on_ml_timeout: false` (opt-in only) |
| **Validated Config** | `pydantic-settings` with `AIDLP_` env prefix | Precedence: env vars > `config.yaml` > built-in defaults |
| **Observability** | Prometheus exporter + JSON stdout logs with `X-Request-ID` | Metrics on `127.0.0.1:9090`, health probe on `GET /_health` |

---

## Installation

### Docker Compose (Recommended)

`docker-compose.yml` publishes all ports to `127.0.0.1` only, includes a native stdlib `HEALTHCHECK` on `http://aidlp/_health`, pre-provisions a Prometheus datasource and a 12-panel Grafana overview dashboard, and refuses to start until both `AIDLP_PROXY_AUTH_TOKEN` and `GF_SECURITY_ADMIN_PASSWORD` are set in `.env`.

```bash
cp .env.example .env          # set AIDLP_PROXY_AUTH_TOKEN and GF_SECURITY_ADMIN_PASSWORD
docker compose up --build -d

curl -x http://127.0.0.1:8080 \
     --proxy-header "Proxy-Authorization: Bearer $AIDLP_PROXY_AUTH_TOKEN" \
     -H "Content-Type: application/json" \
     -d '{"prompt": "My password is super_secret_token and my name is John Doe"}' \
     http://httpbin.org/post
```

Sanitized output received by the upstream endpoint:

```json
{
  "data": "{\"prompt\": \"My password is [REDACTED] and my name is [REDACTED]\"}"
}
```

### Local Setup (Poetry)

```bash
git clone https://github.com/fabriziosalmi/aidlp.git
cd aidlp
poetry install
poetry run pip install --no-deps \
  https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl
poetry run aidlp start --port 8080
```

> [!NOTE]
> Installing the SpaCy model with `--no-deps` prevents `pip` from downgrading `spacy` or `typer` outside the constraints in `pyproject.toml`.

---

## Configuration

Settings load with strict precedence: **environment variables (`AIDLP_`) > `config.yaml` > built-in defaults**. When an environment variable overrides a key present in `config.yaml`, `aidlp` logs a startup warning naming the affected key.

### `config.yaml`

```yaml
proxy:
  port: 8080
  host: 127.0.0.1
  metrics_port: 9090
  metrics_host: 127.0.0.1
  # Required when binding a non-loopback host. Prefer AIDLP_PROXY__AUTH_TOKEN.
  # auth_token: null
  upstream_insecure: false

dlp:
  static_terms_file: "terms.txt"
  ml_enabled: true
  ml_threshold: 0.5
  ml_timeout: 30.0
  ml_workers: 4
  ml_queue_maxsize: 1000
  reload_interval: 60.0
  degrade_to_static_on_ml_timeout: false
  nlp_model: "en_core_web_sm"
  replacement_token: "[REDACTED]"
  secrets_provider:
    type: "file" # "file" or "vault"
    # vault:
    #   url: "http://localhost:8200"
    #   timeout: 10.0
    #   path: "aidlp/terms"
```

### Environment Variables

Use double underscores (`__`) for nested keys:

```bash
export AIDLP_PROXY__HOST="0.0.0.0"
export AIDLP_PROXY__AUTH_TOKEN="$(openssl rand -hex 32)"
export AIDLP_DLP__SECRETS_PROVIDER__TYPE="vault"
export AIDLP_DLP__SECRETS_PROVIDER__VAULT__URL="https://vault.internal:8200"
export AIDLP_DLP__SECRETS_PROVIDER__VAULT__TOKEN="hvs.your_token"
```

---

## CLI Reference

| Command | Description |
| :--- | :--- |
| `aidlp start [--port] [--host] [--upstream-insecure]` | Start `mitmdump` with the DLP addon and TLS 1.2+ minimums |
| `aidlp add-term <term>` | Atomically append a static term to `terms.txt` (creates `terms.txt.bak`) |
| `aidlp stats` | Fetch a summary of traffic, redactions, PII counts, and active connections |
| `aidlp version` / `--version` | Print the running contract version |

Distinct CLI exit codes: `3` (`mitmdump` not found), `4` (empty term), `5` (terms managed by Vault, cannot mutate local file).

---

## Observability

### Health Endpoint

`GET /_health` through the proxy returns JSON without requiring `Proxy-Authorization` (`200` when healthy, `503` when terms fail to load or go stale, the Vault circuit breaker is open, ML workers are dead, or the term poller stopped):

```json
{
  "status": "ok",
  "version": "4.0.9",
  "details": {
    "terms_loaded": true,
    "ml_workers_alive": 4
  }
}
```

### Prometheus Metrics

Exposed on `http://127.0.0.1:9090/metrics` by default (`proxy.metrics_host` and `proxy.metrics_port`):

| Group | Metric | Purpose |
| :--- | :--- | :--- |
| **Traffic** | `dlp_flows_seen_total` | Every request seen by the proxy, inspected or not |
| **Traffic** | `dlp_requests_total` | Requests that entered DLP inspection |
| **Traffic** | `dlp_redacted_total` | Requests where at least one span was redacted |
| **Traffic** | `dlp_pii_detected_total{type}` | Detected PII entities by Presidio type (e.g. `PERSON`) |
| **Traffic** | `dlp_active_connections` | Requests currently in flight |
| **Traffic** | `dlp_latency_seconds` | Histogram of DLP processing latency |
| **Traffic** | `dlp_token_usage_total{direction}` | Estimated token count in and out |
| **Terms** | `dlp_term_reload_failures_total{source}` | Failed refreshes from file or Vault |
| **Terms** | `dlp_terms_last_reload_success_timestamp_seconds` | Unix timestamp of the last successful load (alert on age) |
| **Terms** | `dlp_term_poller_alive` | `1` while the background poller is running, `0` if stopped |
| **Terms** | `dlp_vault_breaker_state` | Vault circuit breaker state (`0` closed, `1` half-open, `2` open) |
| **ML Pool** | `dlp_ml_workers_alive` | Live ML worker tasks |
| **ML Pool** | `dlp_ml_worker_restarts_total` | Workers recycled after exceeding the hard analysis ceiling |
| **ML Pool** | `dlp_ml_degraded_total` | Requests degraded to static-only redaction after ML timeout |

Structured JSON logs are emitted to stdout and carry the `X-Request-ID` correlation identifier through the DLP engine so ML failures name the request that triggered them.

---

## Documentation & Security

- **Documentation site:** [https://fabriziosalmi.github.io/aidlp/](https://fabriziosalmi.github.io/aidlp/)
- **Security policy:** [docs/SECURITY.md](docs/SECURITY.md)
- **Changelog:** [CHANGELOG.md](CHANGELOG.md)
- **Contributing:** [docs/CONTRIBUTING.md](docs/CONTRIBUTING.md)

## License

Licensed under the MIT License. See [LICENSE](LICENSE) for details.
