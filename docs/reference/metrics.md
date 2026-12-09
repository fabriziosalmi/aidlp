# Metrics Reference

AI DLP Proxy exposes Prometheus metrics at `http://127.0.0.1:9090/metrics` (configurable via `proxy.metrics_host` and `proxy.metrics_port`). The bundled `docker-compose.yml` pre-provisions both the Prometheus datasource and a 12-panel Grafana overview dashboard.

## Traffic Metrics

| Metric Name | Type | Labels | Description |
| :--- | :--- | :--- | :--- |
| `dlp_flows_seen_total` | Counter | None | Every request seen by the proxy, inspected or not. |
| `dlp_requests_total` | Counter | None | Requests that entered the DLP inspection pipeline. |
| `dlp_redacted_total` | Counter | None | Requests where at least one span was redacted. |
| `dlp_pii_detected_total` | Counter | `type` | Detected PII entities by Presidio type (e.g. `PERSON`, `EMAIL_ADDRESS`). |
| `dlp_active_connections` | Gauge | None | Requests currently in flight. |
| `dlp_latency_seconds` | Histogram | None | Time spent in DLP inspection (buckets from `5ms` to `10s`). |
| `dlp_token_usage_total` | Counter | `direction` | Estimated token usage (`characters / 4`), labelled `input` and `output`. |

## Term-Source & ML Pool Health

| Metric Name | Type | Labels | Description |
| :--- | :--- | :--- | :--- |
| `dlp_term_reload_failures_total` | Counter | `source` | Failed refreshes from `file` or `vault`. |
| `dlp_terms_last_reload_success_timestamp_seconds` | Gauge | None | Unix timestamp of the last successful load (alert on staleness age). |
| `dlp_term_poller_alive` | Gauge | None | `1` while the background poller is running, `0` if stopped. |
| `dlp_vault_breaker_state` | Gauge | None | Vault circuit breaker state (`0` closed, `1` half-open, `2` open). |
| `dlp_ml_workers_alive` | Gauge | None | Live ML worker tasks. |
| `dlp_ml_worker_restarts_total` | Counter | None | Workers respawned after exiting unexpectedly or exceeding the hard ceiling. |
| `dlp_ml_degraded_total` | Counter | None | Requests degraded to static-only redaction after an ML timeout (opt-in only). |

## Health Probe (`/_health`)

Local plain-HTTP `GET /_health` requests (`http://aidlp/_health`, `http://aidlp.local/_health`, or loopback) return JSON without requiring `Proxy-Authorization`: `200` when healthy, `503` when terms fail to load or go stale, the Vault circuit breaker is open, ML workers are dead, or the term poller stopped. Upstream `/_health` paths are forwarded normally.

## Recommended Alerts

- **Stale terms**: `(time() - dlp_terms_last_reload_success_timestamp_seconds) > 600`
- **Vault breaker open**: `dlp_vault_breaker_state == 2`
- **Dead ML pool**: `dlp_ml_workers_alive == 0`
- **High P95 latency**: `histogram_quantile(0.95, sum(rate(dlp_latency_seconds_bucket[5m])) by (le)) > 0.25`
